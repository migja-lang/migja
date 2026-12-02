"""Reference interpreter: runs fn nodes and view expressions against SQLite and state.

It assumes the graph already passed the checker, so it only guards against runtime
failures (division by zero, database constraints, missing values).
"""

from __future__ import annotations

import datetime as dt
import pathlib
import sqlite3

from .graph import Graph
from .sexpr import Sym

SQL_TYPES = {"int": "INTEGER", "float": "REAL", "str": "TEXT", "bool": "INTEGER", "date": "TEXT"}


class MigjaRuntimeError(Exception):
    def __init__(self, code: str, node_id: str, message: str):
        super().__init__(message)
        self.code, self.node_id, self.message = code, node_id, message


class Some:
    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value

    def __eq__(self, other):
        return isinstance(other, Some) and other.value == self.value


class Ok:
    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value


class Err:
    __slots__ = ("value",)

    def __init__(self, value):
        self.value = value


class _Propagate(Exception):
    def __init__(self, err: Err):
        self.err = err


class Lambda:
    def __init__(self, params, body, env):
        self.params, self.body, self.env = params, body, env


class _Lit:
    """A pre-computed value spliced into an expression (used for nested aggregates)."""

    __slots__ = ("v",)

    def __init__(self, v):
        self.v = v


def q(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def sql_literal(v) -> str:
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float)):
        return repr(v)
    return "'" + str(v).replace("'", "''") + "'"


def show_value(v) -> str:
    if v is None:
        return "nil"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:.2f}".rstrip("0").rstrip(".")
    if isinstance(v, Some):
        return show_value(v.value)
    if isinstance(v, list):
        return "[" + ", ".join(show_value(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join(f"{k}: {show_value(x)}" for k, x in v.items()) + "}"
    return str(v)


class Runtime:
    def __init__(self, graph: Graph, db_path: str | pathlib.Path = ":memory:"):
        self.g = graph
        self.db = sqlite3.connect(str(db_path), check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.tables = {}
        for n in graph.of("table"):
            self.tables[n.name] = {c[0].name: (c[1].name, c[2:]) for c in n.form[2:]}
        self.fns = {n.name: n for n in graph.of("fn")}
        self.state: dict = {}
        self.msgs: list[str] = []
        self.nav: str | None = None
        self.node_id = "?"
        self.migrate()
        for n in graph.of("state"):
            self.node_id = n.id
            self.state[n.name] = self.eval(n.form[3], {})

    # ---- database ------------------------------------------------------------
    def migrate(self):
        for name, cols in self.tables.items():
            defs = []
            for c, (t, mods) in cols.items():
                d = f"{q(c)} {SQL_TYPES[t]}"
                if Sym("pk") in mods:
                    d += " PRIMARY KEY" + (" AUTOINCREMENT" if Sym("auto") in mods and t == "int" else "")
                if Sym("unique") in mods:
                    d += " UNIQUE"
                for m in mods:
                    if isinstance(m, list) and m[0] == Sym("default"):
                        d += f" DEFAULT {sql_literal(m[1])}"
                    if isinstance(m, list) and m[0] == Sym("ref"):
                        ref = m[1].name
                        pk = next((k for k, (_, ms) in self.tables.get(ref, {}).items() if Sym("pk") in ms), "id")
                        d += f" REFERENCES {q(ref)}({q(pk)})"
                defs.append(d)
            self.db.execute(f"CREATE TABLE IF NOT EXISTS {q(name)} ({', '.join(defs)})")
            existing = {r["name"] for r in self.db.execute(f"PRAGMA table_info({q(name)})")}
            for c, (t, mods) in cols.items():
                if c not in existing:
                    default = next((f" DEFAULT {sql_literal(m[1])}" for m in mods
                                    if isinstance(m, list) and m[0] == Sym("default")), "")
                    self.db.execute(f"ALTER TABLE {q(name)} ADD COLUMN {q(c)} {SQL_TYPES[t]}{default}")

    def rows(self, table):
        cols = self.tables[table]
        out = []
        for r in self.db.execute(f"SELECT * FROM {q(table)}"):
            row = {}
            for c, (t, _) in cols.items():
                v = r[c] if c in r.keys() else None
                row[c] = bool(v) if t == "bool" and v is not None else v
            out.append(row)
        return out

    def pk(self, table):
        return next(c for c, (_, mods) in self.tables[table].items() if Sym("pk") in mods)

    # ---- calls -------------------------------------------------------------------
    def call_fn(self, name, args):
        node = self.fns[name]
        params = [p[0].name for p in node.form[2]]
        saved = self.node_id
        self.node_id = node.id
        try:
            return self.seq(node.form[5:], dict(zip(params, args)))
        except _Propagate as p:
            return p.err
        finally:
            self.node_id = saved

    def run_handler(self, name, args):
        """Run an event handler inside a transaction. Returns (ok, error)."""
        self.db.execute("BEGIN")
        snapshot = dict(self.state)
        try:
            self.call_fn(name, args)
            self.db.execute("COMMIT")
            return True, None
        except Exception as e:
            self.db.execute("ROLLBACK")
            self.state = snapshot
            if isinstance(e, MigjaRuntimeError):
                return False, e
            if isinstance(e, sqlite3.IntegrityError):
                return False, MigjaRuntimeError("E_DB_CONSTRAINT", self.node_id, f"Database rejected the write: {e}.")
            return False, MigjaRuntimeError("E_RUNTIME", self.node_id, f"{type(e).__name__}: {e}")

    def apply_lambda(self, f, args):
        if isinstance(f, Lambda):
            env = dict(f.env)
            env.update(zip(f.params, args))
            return self.eval(f.body, env)
        raise MigjaRuntimeError("E_RUNTIME", self.node_id, "Expected a function.")

    # ---- evaluation ------------------------------------------------------------
    def seq(self, exprs, env):
        env = dict(env)
        v = None
        for e in exprs:
            if isinstance(e, list) and e and e[0] == Sym("let"):
                env[e[1].name] = self.eval(e[2], env)
                v = None
            else:
                v = self.eval(e, env)
        return v

    def lookup(self, name, env):
        if name in env:
            return env[name]
        if name in self.state:
            return self.state[name]
        raise MigjaRuntimeError("E_RUNTIME", self.node_id, f"Name '{name}' has no value.")

    def eval(self, e, env):
        if isinstance(e, (bool, int, float, str)):
            return e
        if isinstance(e, _Lit):
            return e.v
        if isinstance(e, Sym):
            if e.name == "nil":
                return None
            parts = e.name.split(".")
            v = self.lookup(parts[0], env)
            for p in parts[1:]:
                if not isinstance(v, dict):
                    raise MigjaRuntimeError("E_RUNTIME", self.node_id, f"'{e.name}': value has no field '{p}'.")
                v = v.get(p)
            return v
        h, a = e[0].name, e[1:]
        if h in ("+", "-", "*", "/", "%", "<", "<=", ">", ">=", "=", "!=", "and", "or", "not"):
            return self.op(h, a, env)
        m = getattr(self, "e_" + h, None)
        if m is not None:
            return m(a, env)
        if h in self.fns:
            return self.call_fn(h, [self.eval(x, env) for x in a])
        raise MigjaRuntimeError("E_RUNTIME", self.node_id, f"Unknown form '{h}'.")

    def op(self, h, a, env):
        if h == "and":
            return all(self.eval(x, env) for x in a)
        if h == "or":
            return any(self.eval(x, env) for x in a)
        vals = [self.eval(x, env) for x in a]
        if h == "not":
            return not vals[0]
        if h == "-" and len(vals) == 1:
            return -vals[0]
        if None in vals and h not in ("=", "!="):
            raise MigjaRuntimeError("E_RUNTIME", self.node_id, f"'{h}' got a missing value (nil).")
        try:
            if h == "+":
                return sum(vals[1:], vals[0])
            if h == "*":
                r = vals[0]
                for v in vals[1:]:
                    r *= v
                return r
            if h == "-":
                r = vals[0]
                for v in vals[1:]:
                    r -= v
                return r
            if h == "/":
                r = float(vals[0])
                for v in vals[1:]:
                    r /= v
                return r
            if h == "%":
                return vals[0] % vals[1]
        except ZeroDivisionError:
            raise MigjaRuntimeError("E_RUNTIME", self.node_id, "Division by zero.") from None
        x, y = vals[0], vals[1]
        return {"<": x < y, "<=": x <= y, ">": x > y, ">=": x >= y, "=": x == y, "!=": x != y}[h]

    # ---- special forms --------------------------------------------------------------
    def e_set(self, a, env):
        self.state[a[0].name] = self.eval(a[1], env)

    def e_do(self, a, env):
        return self.seq(a, env)

    def e_if(self, a, env):
        return self.eval(a[1], env) if self.eval(a[0], env) else self.eval(a[2], env)

    def e_match(self, a, env):
        v = self.eval(a[0], env)
        for pat, body in a[1:]:
            sub = dict(env)
            if pat == Sym("_"):
                return self.eval(body, sub)
            if pat == Sym("nil"):
                if v is None:
                    return self.eval(body, sub)
                continue
            if isinstance(pat, list):
                kind, var = pat[0].name, pat[1].name
                cls = {"some": Some, "ok": Ok, "err": Err}[kind]
                if isinstance(v, cls):
                    sub[var] = v.value
                    return self.eval(body, sub)
                continue
            if v == pat:
                return self.eval(body, sub)
        raise MigjaRuntimeError("E_RUNTIME", self.node_id, "No match clause fits the value.")

    def e_fn(self, a, env):
        return Lambda([p.name for p in a[0]], a[1], dict(env))

    def e_map(self, a, env):
        f = self.eval(a[1], env)
        return [self.apply_lambda(f, [x]) for x in self.eval(a[0], env)]

    def e_filter(self, a, env):
        f = self.eval(a[1], env)
        return [x for x in self.eval(a[0], env) if self.apply_lambda(f, [x])]

    def e_acc(self, a, env):
        acc, f = self.eval(a[1], env), self.eval(a[2], env)
        for x in self.eval(a[0], env):
            acc = self.apply_lambda(f, [acc, x])
        return acc

    def e_rec(self, a, env):
        return {f[0].name: self.eval(f[1], env) for f in a}

    def e_list(self, a, env):
        return [self.eval(x, env) for x in a]

    def e_ok(self, a, env):
        return Ok(self.eval(a[0], env))

    def e_err(self, a, env):
        return Err(self.eval(a[0], env))

    def e_try(self, a, env):
        v = self.eval(a[0], env)
        if isinstance(v, Err):
            raise _Propagate(v)
        return v.value if isinstance(v, Ok) else v

    # ---- builtins ----------------------------------------------------------------
    def e_len(self, a, env):
        return len(self.eval(a[0], env))

    def e_first(self, a, env):
        lst = self.eval(a[0], env)
        return Some(lst[0]) if lst else None

    def e_push(self, a, env):
        return list(self.eval(a[0], env)) + [self.eval(a[1], env)]

    def e_str(self, a, env):
        return "".join(show_value(self.eval(x, env)) if not isinstance(x, str) else x for x in a)

    def e_round(self, a, env):
        if len(a) == 2:
            return round(float(self.eval(a[0], env)), self.eval(a[1], env))
        return int(round(self.eval(a[0], env)))

    def e_contains(self, a, env):
        text, part = self.eval(a[0], env), self.eval(a[1], env)
        return str(part or "").casefold() in str(text or "").casefold()

    def e_today(self, a, env):
        return dt.date.today().isoformat()

    def e_now(self, a, env):
        return dt.datetime.now().isoformat(timespec="seconds")

    def e_msg(self, a, env):
        self.msgs.append(show_value(self.eval(a[0], env)))

    def e_go(self, a, env):
        self.nav = self.eval(a[0], env)

    def e_fetch(self, a, env):
        import urllib.request
        url = str(self.eval(a[0], env))
        if not url.lower().startswith(("http://", "https://")):
            raise MigjaRuntimeError("E_RUNTIME", self.node_id, f"fetch only allows http(s) URLs, got '{url[:60]}'.")
        with urllib.request.urlopen(url, timeout=10) as r:
            return r.read().decode("utf-8", "replace")

    # ---- database forms --------------------------------------------------------------
    def e_query(self, a, env):
        table = a[0].name
        rows = self.rows(table)
        clauses = {c[0].name: c for c in a[1:]}
        for c in a[1:]:  # several (where ...) clauses all apply (AND)
            if c[0].name == "where":
                rows = [r for r in rows if self.eval(c[1], {**env, **r})]
        if "group" in clauses or "fields" in clauses:
            keys = [c.name for c in clauses["group"][1:]] if "group" in clauses else None
            if keys is not None:
                groups: dict = {}
                for r in rows:
                    groups.setdefault(tuple(r[k] for k in keys), []).append(r)
                buckets = list(groups.values())
            else:
                has_agg = any(self._has_agg(f[1]) for f in clauses["fields"][1:])
                buckets = [rows] if has_agg else [[r] for r in rows]
            out = []
            for b in buckets:
                if "fields" in clauses:
                    out.append({f[0].name: self.eval_agg(f[1], env, b) for f in clauses["fields"][1:]})
                else:
                    out.append(dict(b[0]))
            rows = out
        if "order" in clauses:
            c = clauses["order"]
            key = c[1].name
            rows.sort(key=lambda r: (r.get(key) is None, r.get(key)), reverse=len(c) == 3)
        if "limit" in clauses:
            rows = rows[: self.eval(clauses["limit"][1], env)]
        return rows

    @staticmethod
    def _has_agg(e):
        if isinstance(e, list) and e:
            if isinstance(e[0], Sym) and e[0].name in ("count", "sum", "avg", "min", "max"):
                return True
            return any(Runtime._has_agg(x) for x in e[1:])
        return False

    def eval_agg(self, e, env, rows):
        if isinstance(e, list) and e and isinstance(e[0], Sym) and e[0].name in ("count", "sum", "avg", "min", "max"):
            h = e[0].name
            if h == "count":
                return len(rows)
            vals = [self.eval(e[1], {**env, **r}) for r in rows]
            vals = [v for v in vals if v is not None]
            if h == "sum":
                return sum(vals) if vals else 0
            if not vals:
                return None
            return {"avg": lambda: sum(vals) / len(vals), "min": lambda: min(vals), "max": lambda: max(vals)}[h]()
        if isinstance(e, list) and e and isinstance(e[0], Sym) and self._has_agg(e):
            # e.g. (round (sum total)): evaluate aggregate arguments first
            args = [self.eval_agg(x, env, rows) for x in e[1:]]
            return self.eval([e[0]] + [_Lit(v) for v in args], env)
        return self.eval(e, {**env, **(rows[0] if rows else {})})

    def e_insert(self, a, env):
        table, rec = a[0].name, a[1]
        vals = {f[0].name: self.eval(f[1], env) for f in rec[1:]}
        cols = list(vals)
        sql = f"INSERT INTO {q(table)} ({', '.join(map(q, cols))}) VALUES ({', '.join('?' for _ in cols)})"
        cur = self.db.execute(sql, [vals[c] for c in cols])
        return cur.lastrowid

    def e_update(self, a, env):
        table, where, rec = a[0].name, a[1][1], a[2]
        pk = self.pk(table)
        n = 0
        for r in self.rows(table):
            scope = {**env, **r}
            if self.eval(where, scope):
                vals = {f[0].name: self.eval(f[1], scope) for f in rec[1:]}
                sets = ", ".join(f"{q(c)} = ?" for c in vals)
                self.db.execute(f"UPDATE {q(table)} SET {sets} WHERE {q(pk)} = ?", [*vals.values(), r[pk]])
                n += 1
        return n

    def e_delete(self, a, env):
        table, where = a[0].name, a[1][1]
        pk = self.pk(table)
        n = 0
        for r in self.rows(table):
            if self.eval(where, {**env, **r}):
                self.db.execute(f"DELETE FROM {q(table)} WHERE {q(pk)} = ?", [r[pk]])
                n += 1
        return n


