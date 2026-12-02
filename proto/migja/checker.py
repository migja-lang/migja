"""Static checker: types, capabilities, database schema and UI bindings.

Types are plain values:
  "int" "float" "str" "bool" "date" "nil" "any"
  ("list", T) ("opt", T) ("rec", NAME) ("anon", ((field, T), ...)) ("result", T, E)
"""

from __future__ import annotations

import difflib
from dataclasses import dataclass, field

from .diagnostics import Diagnostic
from .graph import IDENT, Graph
from .sexpr import Sym, dump

PRIMS = {"int", "float", "str", "bool", "date", "nil"}
COL_TYPES = {"int", "float", "str", "bool", "date"}
CAPS = {"db", "state", "ui", "http"}
STYLES = {"title", "section", "bold", "small"}
BUTTON_STYLES = {"danger"}
ARITH = {"+", "-", "*", "/", "%"}
COMPARE = {"<", "<=", ">", ">="}
EQUALITY = {"=", "!="}
LOGIC = {"and", "or", "not"}
AGGS = {"count", "sum", "avg", "min", "max"}
BUILTINS = {"len", "first", "push", "str", "round", "today", "now", "contains"}
SPECIAL = {
    "let", "set", "do", "if", "match", "fn", "map", "filter", "acc", "rec", "list", "ok", "err", "try",
    "query", "insert", "update", "delete", "go", "msg", "fetch",
}
UI_FORMS = ["col", "row", "text", "button", "input", "number", "check", "select", "grid", "each", "when", "link", "show"]
ANY = "any"


def fmt(t) -> str:
    if isinstance(t, str):
        return t
    if t[0] in ("list", "opt"):
        return f"({t[0]} {fmt(t[1])})"
    if t[0] == "rec":
        return t[1]
    if t[0] == "anon":
        return "(rec " + " ".join(f"({k} {fmt(v)})" for k, v in t[1]) + ")"
    if t[0] == "result":
        return f"(result {fmt(t[1])} {fmt(t[2])})"
    return str(t)


@dataclass
class Ctx:
    node_id: str
    caps: set
    env: dict = field(default_factory=dict)
    columns: dict | None = None
    in_view: bool = False
    agg: bool = False
    state_reads: bool = True
    table: str | None = None

    def child(self, **kw) -> "Ctx":
        c = Ctx(self.node_id, self.caps, dict(self.env), self.columns, self.in_view, self.agg, self.state_reads, self.table)
        for k, v in kw.items():
            setattr(c, k, v)
        return c


class Checker:
    def __init__(self, graph: Graph):
        self.g = graph
        self.diags: list[Diagnostic] = []
        self.deps: dict[str, list[str]] = {}
        self.tables: dict[str, dict] = {}
        self.pks: dict[str, str] = {}
        self.required: dict[str, set] = {}
        self.types: dict[str, dict] = {}
        self.states: dict[str, object] = {}
        self.fns: dict[str, tuple] = {}
        self.views = {n.name for n in graph.of("view")}
        self.routes: dict[str, str] = {}

    # ---- reporting ------------------------------------------------------
    def err(self, code, node_id, msg, path="", available=None, hint="", fix=None):
        self.diags.append(Diagnostic(code, node_id, msg, path, sorted(available) if available else [], hint, fix=fix))

    @staticmethod
    def best(name, options):
        """The single clearly-best close match, or None when there is none or it is a near tie."""
        m = difflib.get_close_matches(name, list(options), n=2)
        if not m:
            return None
        if len(m) == 2:
            r = [difflib.SequenceMatcher(None, name, c).ratio() for c in m]
            if r[0] - r[1] < 0.1:
                return None
        return m[0]

    def rename_fix(self, path, wrong, options, full=None, prefix=""):
        """A rename repair plan when there is one close candidate. `full` is the whole symbol at
        `path` when only part of it (a field after a dot) is wrong."""
        b = self.best(wrong, options)
        if not b:
            return None
        return {"kind": "rename", "path": path, "from": full or wrong, "to": (prefix + b) if full else b}

    def dep(self, node_id, target):
        lst = self.deps.setdefault(node_id, [])
        if target not in lst and target != node_id:
            lst.append(target)

    @staticmethod
    def suggest(name, options) -> str:
        m = difflib.get_close_matches(name, list(options), n=1)
        return f"Did you mean '{m[0]}'?" if m else ""

    # ---- types ------------------------------------------------------------
    def parse_type(self, form, node_id, path):
        if isinstance(form, Sym):
            n = form.name
            if n in PRIMS:
                return n
            if n in self.types or n in self.tables:
                self.dep(node_id, f"{'type' if n in self.types else 'table'}:{n}")
                return ("rec", n)
            self.err("E_BAD_TYPE", node_id, f"Unknown type '{n}'.", path,
                     PRIMS | set(self.types) | set(self.tables), self.suggest(n, set(self.types) | set(self.tables)))
            return ANY
        if isinstance(form, list) and len(form) == 2 and form[0] in (Sym("list"), Sym("opt")):
            return (form[0].name, self.parse_type(form[1], node_id, path + "[1]"))
        self.err("E_BAD_TYPE", node_id, f"'{dump(form)}' is not a type.", path,
                 hint="Use int, float, str, bool, date, nil, (list T), (opt T) or a type/table name.")
        return ANY

    def fields_of(self, t):
        if isinstance(t, tuple):
            if t[0] == "rec":
                return self.types.get(t[1]) or self.tables.get(t[1]) or {}
            if t[0] == "anon":
                return dict(t[1])
        return None

    def compatible(self, expected, actual) -> bool:
        if expected == ANY or actual == ANY or expected == actual:
            return True
        if expected == "float" and actual == "int":
            return True
        if isinstance(expected, tuple) and isinstance(actual, tuple):
            if expected[0] == actual[0] and expected[0] in ("list", "opt"):
                return self.compatible(expected[1], actual[1])
            if expected[0] == actual[0] == "result":
                return self.compatible(expected[1], actual[1]) and self.compatible(expected[2], actual[2])
            fe, fa = self.fields_of(expected), self.fields_of(actual)
            if fe is not None and fa is not None:
                if expected[0] == actual[0] == "rec":
                    return expected[1] == actual[1]
                return set(fe) == set(fa) and all(self.compatible(fe[k], fa[k]) for k in fe)
        return False

    def unify(self, a, b):
        if a == ANY:
            return b
        if b == ANY:
            return a
        if self.compatible(a, b):
            return a
        if self.compatible(b, a):
            return b
        return None

    # ---- entry point ----------------------------------------------------------
    def run(self):
        self.declare()
        for n in self.g.nodes.values():
            try:
                if n.kind == "state":
                    self.check_state(n)
                elif n.kind == "fn":
                    self.check_fn(n)
                elif n.kind == "view":
                    self.check_ui(n.form[2], Ctx(n.id, set(), in_view=True), "[2]")
                    if len(n.form) != 3:
                        self.err("E_BAD_FORM", n.id, "A view has exactly one UI body: (view NAME UI).", "")
                elif n.kind == "route":
                    self.check_route(n)
            except RecursionError:
                self.err("E_BAD_FORM", n.id, "Node is nested too deeply.")
        self.check_view_cycles()
        return self.diags, self.deps

    # ---- declarations ------------------------------------------------------
    def declare(self):
        namespaces: dict[str, str] = {}

        def claim(name, node_id, space):
            key = (space, name)
            if key in namespaces:
                self.err("E_DUPLICATE_NAME", node_id, f"Name '{name}' is already used by {namespaces[key]}.",
                         hint="Rename one of them.")
            namespaces[key] = node_id

        for n in self.g.of("table"):
            claim(n.name, n.id, "type")
            cols, pk, required = {}, None, set()
            for i, col in enumerate(n.form[2:]):
                path = f"[{i + 2}]"
                if not (isinstance(col, list) and len(col) >= 2 and isinstance(col[0], Sym) and isinstance(col[1], Sym)):
                    self.err("E_BAD_FORM", n.id, f"Column must be (NAME TYPE MOD*), got {dump(col)}.", path)
                    continue
                cname, ctype = col[0].name, col[1].name
                if not IDENT.match(cname):
                    self.err("E_BAD_NAME", n.id, f"'{cname}' is not a valid column name.", path)
                if ctype not in COL_TYPES:
                    self.err("E_BAD_TYPE", n.id, f"Column '{cname}' has type '{ctype}', not a column type.", path, COL_TYPES)
                cols[cname] = ctype
                is_pk = has_default = is_auto = False
                for m in col[2:]:
                    if m == Sym("pk"):
                        is_pk = True
                        if pk:
                            self.err("E_BAD_FORM", n.id, f"Table has two primary keys: '{pk}' and '{cname}'.", path)
                        pk = cname
                    elif m == Sym("auto"):
                        is_auto = True
                    elif m == Sym("unique"):
                        pass
                    elif isinstance(m, list) and len(m) == 2 and m[0] == Sym("default"):
                        has_default = True
                        lit = m[1]
                        lt = ("bool" if isinstance(lit, bool) else "int" if isinstance(lit, int) else
                              "float" if isinstance(lit, float) else "str" if isinstance(lit, str) else None)
                        ok = lt == ctype or (ctype == "float" and lt == "int") or (ctype == "date" and lt == "str")
                        if not ok:
                            self.err("E_TYPE_MISMATCH", n.id, f"Default {dump(lit)} does not fit column '{cname}' of type {ctype}.", path)
                    elif isinstance(m, list) and len(m) == 2 and m[0] == Sym("ref") and isinstance(m[1], Sym):
                        if m[1].name not in {t.name for t in self.g.of("table")}:
                            self.err("E_DB_TABLE_NOT_FOUND", n.id, f"Column '{cname}' references unknown table '{m[1].name}'.",
                                     path, {t.name for t in self.g.of("table")})
                        else:
                            self.dep(n.id, f"table:{m[1].name}")
                    else:
                        self.err("E_BAD_FORM", n.id, f"Unknown column modifier '{dump(m)}'.", path,
                                 ["pk", "auto", "unique", "(default LIT)", "(ref TABLE)"])
                if not (is_auto or has_default):
                    required.add(cname)
            if pk is None:
                self.err("E_DB_NO_PK", n.id, f"Table '{n.name}' has no primary key.",
                         hint="Add a column like (id int pk auto).")
            self.tables[n.name], self.pks[n.name], self.required[n.name] = cols, pk, required

        for n in self.g.of("type"):
            claim(n.name, n.id, "type")
            self.types[n.name] = {}
        for n in self.g.of("type"):
            for i, f in enumerate(n.form[2:]):
                if isinstance(f, list) and len(f) == 2 and isinstance(f[0], Sym):
                    self.types[n.name][f[0].name] = self.parse_type(f[1], n.id, f"[{i + 2}][1]")
                else:
                    self.err("E_BAD_FORM", n.id, f"Field must be (NAME TYPE), got {dump(f)}.", f"[{i + 2}]")

        for n in self.g.of("state"):
            claim(n.name, n.id, "value")
            if len(n.form) != 4:
                self.err("E_BAD_FORM", n.id, "State must be (state NAME TYPE EXPR).")
                self.states[n.name] = ANY
                continue
            self.states[n.name] = self.parse_type(n.form[2], n.id, "[2]")

        for n in self.g.of("fn"):
            claim(n.name, n.id, "value")
            f = n.form
            if len(f) < 6 or not isinstance(f[2], list):
                self.err("E_BAD_FORM", n.id, "Function must be (fn NAME (PARAM*) TYPE EFFECT BODY+).")
                self.fns[n.name] = ([], ANY, set())
                continue
            params = []
            for i, p in enumerate(f[2]):
                if isinstance(p, list) and len(p) == 2 and isinstance(p[0], Sym):
                    params.append((p[0].name, self.parse_type(p[1], n.id, f"[2][{i}][1]")))
                else:
                    self.err("E_BAD_FORM", n.id, f"Parameter must be (NAME TYPE), got {dump(p)}.", f"[2][{i}]")
            ret = self.parse_type(f[3], n.id, "[3]")
            caps = self.parse_effect(f[4], n.id)
            self.fns[n.name] = (params, ret, caps)

        for n in self.g.of("view"):
            claim(n.name, n.id, "view")

    def parse_effect(self, form, node_id):
        if form == Sym("pure"):
            return set()
        if isinstance(form, list) and form and form[0] == Sym("uses"):
            caps = set()
            for c in form[1:]:
                if isinstance(c, Sym) and c.name in CAPS:
                    caps.add(c.name)
                else:
                    self.err("E_BAD_FORM", node_id, f"Unknown capability '{dump(c)}'.", "[4]", CAPS)
            return caps
        self.err("E_BAD_FORM", node_id, f"Effect must be 'pure' or (uses CAP+), got {dump(form)}.", "[4]",
                 hint="Example: (uses db state ui).")
        return set()

    # ---- nodes ------------------------------------------------------------
    def check_state(self, n):
        if len(n.form) != 4:
            return
        ctx = Ctx(n.id, set(), state_reads=False)
        t = self.expr(n.form[3], ctx, "[3]")
        if not self.compatible(self.states[n.name], t):
            self.err("E_TYPE_MISMATCH", n.id, f"Initial value has type {fmt(t)}, expected {fmt(self.states[n.name])}.", "[3]")

    def check_fn(self, n):
        params, ret, caps = self.fns[n.name]
        if len(n.form) < 6:
            return
        ctx = Ctx(n.id, caps, env=dict(params))
        t = self.seq(n.form[5:], ctx, 5)
        if ret != "nil" and not self.compatible(ret, t):
            self.err("E_TYPE_MISMATCH", n.id, f"Function returns {fmt(t)} but declares {fmt(ret)}.", f"[{len(n.form) - 1}]",
                     hint=f"Change the declared type to {fmt(t)} or the last expression.")

    def check_route(self, n):
        if len(n.form) != 3 or not isinstance(n.form[2], Sym):
            self.err("E_BAD_FORM", n.id, "Route must be (route PATH VIEW).")
            return
        if n.name in self.routes:
            self.err("E_DUPLICATE_ROUTE", n.id, f"Path '{n.name}' already has a route.")
        v = n.form[2].name
        self.routes[n.name] = v
        if v not in self.views:
            self.err("E_UNKNOWN_VIEW", n.id, f"Route points to unknown view '{v}'.", "[2]", self.views, self.suggest(v, self.views))
        else:
            self.dep(n.id, f"view:{v}")

    def check_view_cycles(self):
        graph = {v: [d[5:] for d in self.deps.get(f"view:{v}", []) if d.startswith("view:")] for v in self.views}
        seen, stack = set(), set()

        def visit(v):
            if v in stack:
                return v
            if v in seen:
                return None
            seen.add(v)
            stack.add(v)
            for w in graph.get(v, []):
                r = visit(w)
                if r:
                    return r
            stack.discard(v)
            return None

        for v in sorted(self.views):
            r = visit(v)
            if r:
                self.err("E_VIEW_CYCLE", f"view:{r}", f"View '{r}' includes itself through (show ...).")
                return

    # ---- expressions ---------------------------------------------------------
    def seq(self, exprs, ctx, start, prefix=""):
        t = "nil"
        ctx = ctx.child()
        for i, e in enumerate(exprs):
            path = f"{prefix}[{start + i}]"
            if isinstance(e, list) and e and e[0] == Sym("let"):
                if len(e) != 3 or not isinstance(e[1], Sym):
                    self.err("E_BAD_FORM", ctx.node_id, "let must be (let NAME EXPR).", path)
                    continue
                ctx.env[e[1].name] = self.expr(e[2], ctx, path + "[2]")
                t = "nil"
            else:
                t = self.expr(e, ctx, path)
        return t

    def resolve(self, name, ctx, path):
        if ctx.columns is not None and name in ctx.columns:
            return ctx.columns[name]
        if name in ctx.env:
            return ctx.env[name]
        if name in self.states:
            if not ctx.state_reads:
                self.err("E_BAD_FORM", ctx.node_id, f"State '{name}' cannot be read here.", path,
                         hint="Initial values of state must be literals or pure expressions.")
            elif not ctx.in_view and "state" not in ctx.caps:
                self.err("E_CAPABILITY_DENIED", ctx.node_id, f"Reading state '{name}' needs [state].", path,
                         hint="Add state to (uses ...) or pass the value as a parameter.",
                         fix={"kind": "add_capability", "cap": "state"} if ctx.node_id.startswith("fn:") else None)
            self.dep(ctx.node_id, f"state:{name}")
            return self.states[name]
        full = whole if (whole := getattr(ctx, "_sym", None)) and whole != name else None
        rest = full[len(name):] if full else ""
        if ctx.columns is not None and ctx.table:
            hint = self.suggest(name, ctx.columns) or self.suggest(name, set(ctx.env) | set(self.states))
            fix = self.rename_fix(path, name, ctx.columns)
            if fix and full:
                fix.update({"from": full, "to": fix["to"] + rest})
            self.err("E_DB_COL_NOT_FOUND", ctx.node_id, f"Column '{name}' does not exist in table '{ctx.table}'.", path,
                     ctx.columns, f"{hint} Or add the column with a patch on table:{ctx.table}.".strip(), fix=fix)
            return ANY
        visible = set(ctx.env) | set(self.states) | set(ctx.columns or {})
        fix = self.rename_fix(path, name, visible)
        if fix and full:
            fix.update({"from": full, "to": fix["to"] + rest})
        self.err("E_UNKNOWN_NAME", ctx.node_id, f"Name '{name}' is not defined.", path, visible, self.suggest(name, visible), fix=fix)
        return ANY

    def expr(self, e, ctx: Ctx, path: str):
        if isinstance(e, bool):
            return "bool"
        if isinstance(e, int):
            return "int"
        if isinstance(e, float):
            return "float"
        if isinstance(e, str):
            return "str"
        if isinstance(e, Sym):
            n = e.name
            if n == "nil":
                return ("opt", ANY)
            parts = n.split(".")
            ctx._sym = n
            try:
                t = self.resolve(parts[0], ctx, path)
            finally:
                ctx._sym = None
            for k, fld in enumerate(parts[1:], 1):
                fields = self.fields_of(t)
                if fields is None:
                    if t != ANY:
                        self.err("E_TYPE_MISMATCH", ctx.node_id, f"'{n}': {fmt(t)} has no fields.", path)
                    return ANY
                if fld not in fields:
                    prefix = ".".join(parts[:k]) + "."
                    fix = self.rename_fix(path, fld, fields, full=n, prefix=prefix)
                    if fix and k + 1 < len(parts):
                        fix["to"] += "." + ".".join(parts[k + 1:])
                    self.err("E_UNKNOWN_FIELD", ctx.node_id, f"{fmt(t)} has no field '{fld}'.", path, fields,
                             self.suggest(fld, fields), fix=fix)
                    return ANY
                t = fields[fld]
            return t
        if not isinstance(e, list) or not e:
            self.err("E_BAD_FORM", ctx.node_id, "Empty form ().", path)
            return ANY
        head = e[0]
        if not isinstance(head, Sym):
            self.err("E_BAD_FORM", ctx.node_id, f"A form must start with a name, got {dump(head)}.", path)
            return ANY
        h, args = head.name, e[1:]
        if h in SPECIAL:
            return getattr(self, "f_" + h)(e, ctx, path)
        if h in ARITH | COMPARE | EQUALITY | LOGIC:
            return self.op(h, args, ctx, path)
        if h in AGGS:
            if not ctx.agg:
                self.err("E_BAD_FORM", ctx.node_id, f"'{h}' is only allowed inside (fields ...) of a query.", path)
            ts = [self.expr(a, ctx, f"{path}[{i + 1}]") for i, a in enumerate(args)]
            if h == "count":
                return "int"
            if len(ts) != 1:
                self.err("E_ARITY_MISMATCH", ctx.node_id, f"'{h}' takes 1 argument, got {len(ts)}.", path)
                return ANY
            return "float" if h == "avg" else ts[0]
        if h in BUILTINS:
            return self.builtin(h, args, ctx, path)
        if h in self.fns:
            return self.call(h, args, ctx, path)
        names = set(self.fns) | BUILTINS | SPECIAL
        self.err("E_UNKNOWN_FN", ctx.node_id, f"'{h}' is not a function or form.", path, names, self.suggest(h, names),
                 fix=self.rename_fix(path + "[0]", h, names))
        for i, a in enumerate(args):
            self.expr(a, ctx, f"{path}[{i + 1}]")
        return ANY

    def need(self, cap, ctx, path, what):
        if cap == "db_read" and (ctx.in_view or "db" in ctx.caps):
            return
        if cap in ctx.caps:
            return
        cap_name = "db" if cap == "db_read" else cap
        where = "a view" if ctx.in_view else ctx.node_id
        hint = (f"Move this into a fn with (uses {cap_name}) and call it from (on ...)." if ctx.in_view
                else f"Add {cap_name} to the (uses ...) of {ctx.node_id}.")
        fix = None if ctx.in_view or not ctx.node_id.startswith("fn:") else {"kind": "add_capability", "cap": cap_name}
        self.err("E_CAPABILITY_DENIED", ctx.node_id, f"{what} needs [{cap_name}], which {where} does not declare.", path,
                 hint=hint, fix=fix)

    def arity(self, e, n, ctx, path, shape):
        if len(e) - 1 != n:
            self.err("E_ARITY_MISMATCH", ctx.node_id, f"Expected {shape}.", path)
            return False
        return True

    def call(self, name, args, ctx, path):
        params, ret, caps = self.fns[name]
        self.dep(ctx.node_id, f"fn:{name}")
        if len(args) != len(params):
            sig = " ".join(f"({p} {fmt(t)})" for p, t in params)
            self.err("E_ARITY_MISMATCH", ctx.node_id,
                     f"'{name}' takes {len(params)} argument{'s' if len(params) != 1 else ''} {sig}, got {len(args)}.".replace("  ", " "), path)
        for i, a in enumerate(args):
            t = self.expr(a, ctx, f"{path}[{i + 1}]")
            if i < len(params) and not self.compatible(params[i][1], t):
                self.err("E_TYPE_MISMATCH", ctx.node_id,
                         f"Argument '{params[i][0]}' of '{name}' expects {fmt(params[i][1])}, got {fmt(t)}.", f"{path}[{i + 1}]")
        if ctx.in_view:
            if caps:
                self.err("E_CAPABILITY_DENIED", ctx.node_id, f"A view can only call pure functions; '{name}' uses {sorted(caps)}.",
                         path, hint=f"Call it from a button: (button LABEL (on ({name} ...))).")
        else:
            missing = caps - ctx.caps
            if missing:
                self.err("E_CAPABILITY_DENIED", ctx.node_id, f"Calling '{name}' needs {sorted(missing)}, which {ctx.node_id} lacks.",
                         path, hint=f"Add {' '.join(sorted(missing))} to the (uses ...) of {ctx.node_id}.",
                         fix={"kind": "add_capability", "cap": " ".join(sorted(missing))} if ctx.node_id.startswith("fn:") else None)
        return ret

    def op(self, h, args, ctx, path):
        ts = [self.expr(a, ctx, f"{path}[{i + 1}]") for i, a in enumerate(args)]
        if h == "not":
            if len(ts) != 1:
                self.err("E_ARITY_MISMATCH", ctx.node_id, "not takes 1 argument.", path)
            elif not self.compatible("bool", ts[0]):
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"not expects bool, got {fmt(ts[0])}.", path)
            return "bool"
        if h == "-" and len(ts) == 1:
            ts = ["int"] + ts
        if len(ts) < 2:
            self.err("E_ARITY_MISMATCH", ctx.node_id, f"'{h}' takes at least 2 arguments.", path)
            return ANY
        if h in ("and", "or"):
            for i, t in enumerate(ts):
                if not self.compatible("bool", t):
                    self.err("E_TYPE_MISMATCH", ctx.node_id, f"'{h}' expects bool, got {fmt(t)}.", f"{path}[{i + 1}]")
            return "bool"
        if h in EQUALITY:
            if len(ts) == 2 and self.unify(ts[0], ts[1]) is None:
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"Cannot compare {fmt(ts[0])} with {fmt(ts[1])}.", path)
            return "bool"
        if h in COMPARE:
            for i, t in enumerate(ts):
                if t not in ("int", "float", "str", "date", ANY):
                    self.err("E_TYPE_MISMATCH", ctx.node_id, f"'{h}' needs numbers, strings or dates, got {fmt(t)}.", f"{path}[{i + 1}]")
            kinds = {"num" if t in ("int", "float") else t for t in ts if t != ANY}
            if len(kinds) > 1:
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"'{h}' compares different types: {', '.join(fmt(t) for t in ts)}.", path)
            return "bool"
        for i, t in enumerate(ts):
            if t not in ("int", "float", ANY):
                hint = "Use (str a b) to join strings." if t == "str" and h == "+" else ""
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"'{h}' needs numbers, got {fmt(t)}.", f"{path}[{i + 1}]", hint=hint)
        if h == "/" or "float" in ts:
            return "float"
        return ANY if ANY in ts else "int"

    def builtin(self, h, args, ctx, path):
        ts = [self.expr(a, ctx, f"{path}[{i + 1}]") for i, a in enumerate(args)]
        if h == "str":
            return "str"
        if h in ("today", "now"):
            if ts:
                self.err("E_ARITY_MISMATCH", ctx.node_id, f"'{h}' takes no arguments.", path)
            return "date" if h == "today" else "str"
        if h == "contains":
            if len(ts) != 2:
                self.err("E_ARITY_MISMATCH", ctx.node_id, f"contains takes 2 arguments (TEXT PART), got {len(ts)}.", path)
                return "bool"
            for i, t in enumerate(ts):
                if not self.compatible("str", t):
                    self.err("E_TYPE_MISMATCH", ctx.node_id, f"contains expects str, got {fmt(t)}.", f"{path}[{i + 1}]")
            return "bool"
        if h == "round" and len(ts) == 2:
            if ts[0] not in ("int", "float", ANY):
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"round expects a number, got {fmt(ts[0])}.", path + "[1]")
            if not self.compatible("int", ts[1]):
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"round digits must be int, got {fmt(ts[1])}.", path + "[2]")
            return "float"
        expected = {"len": 1, "first": 1, "push": 2, "round": 1}[h]
        if len(ts) != expected:
            self.err("E_ARITY_MISMATCH", ctx.node_id, f"'{h}' takes {expected} argument(s), got {len(ts)}.", path)
            return ANY
        if h == "len":
            if not (ts[0] in ("str", ANY) or (isinstance(ts[0], tuple) and ts[0][0] == "list")):
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"len expects a list or str, got {fmt(ts[0])}.", path)
            return "int"
        if h == "round":
            if ts[0] not in ("int", "float", ANY):
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"round expects a number, got {fmt(ts[0])}.", path)
            return "int"
        lst = ts[0]
        if not (lst == ANY or (isinstance(lst, tuple) and lst[0] == "list")):
            self.err("E_TYPE_MISMATCH", ctx.node_id, f"'{h}' expects a list, got {fmt(lst)}.", f"{path}[1]")
            return ANY
        elem = ANY if lst == ANY else lst[1]
        if h == "first":
            return ("opt", elem)
        if not self.compatible(elem, ts[1]):
            self.err("E_TYPE_MISMATCH", ctx.node_id, f"push: list holds {fmt(elem)}, got {fmt(ts[1])}.", f"{path}[2]")
        return ("list", elem if elem != ANY else ts[1])

    # ---- special forms ---------------------------------------------------------
    def f_let(self, e, ctx, path):
        self.err("E_BAD_FORM", ctx.node_id, "let is only allowed directly in a fn body or a (do ...).", path,
                 hint="Wrap the expressions in (do (let x ...) ...).")
        return ANY

    def f_set(self, e, ctx, path):
        if not self.arity(e, 2, ctx, path, "(set STATE EXPR)"):
            return "nil"
        target = e[1].name if isinstance(e[1], Sym) else None
        t = self.expr(e[2], ctx, path + "[2]")
        if target not in self.states:
            self.err("E_NOT_STATE", ctx.node_id, f"'{dump(e[1])}' is not a state node.", path + "[1]", self.states,
                     self.suggest(str(target), self.states))
            return "nil"
        if ctx.in_view or "state" not in ctx.caps:
            self.need("state", ctx, path, f"(set {target} ...)")
        self.dep(ctx.node_id, f"state:{target}")
        if not self.compatible(self.states[target], t):
            self.err("E_TYPE_MISMATCH", ctx.node_id, f"State '{target}' holds {fmt(self.states[target])}, got {fmt(t)}.", path + "[2]")
        return "nil"

    def f_do(self, e, ctx, path):
        if len(e) < 2:
            self.err("E_BAD_FORM", ctx.node_id, "(do) needs at least one expression.", path)
            return "nil"
        return self.seq(e[1:], ctx, 1, path)

    def f_if(self, e, ctx, path):
        if not self.arity(e, 3, ctx, path, "(if COND THEN ELSE)"):
            return ANY
        c = self.expr(e[1], ctx, path + "[1]")
        if not self.compatible("bool", c):
            self.err("E_TYPE_MISMATCH", ctx.node_id, f"if condition must be bool, got {fmt(c)}.", path + "[1]")
        a, b = self.expr(e[2], ctx, path + "[2]"), self.expr(e[3], ctx, path + "[3]")
        u = self.unify(a, b)
        if u is None:
            if "nil" in (a, b):
                return "nil"
            self.err("E_TYPE_MISMATCH", ctx.node_id, f"if branches have different types: {fmt(a)} and {fmt(b)}.", path)
            return ANY
        return u

    def f_match(self, e, ctx, path):
        if len(e) < 3:
            self.err("E_BAD_FORM", ctx.node_id, "match needs a value and at least one (PATTERN EXPR) clause.", path)
            return ANY
        st = self.expr(e[1], ctx, path + "[1]")
        result = ANY
        for i, clause in enumerate(e[2:]):
            cp = f"{path}[{i + 2}]"
            if not (isinstance(clause, list) and len(clause) == 2):
                self.err("E_BAD_FORM", ctx.node_id, "Each match clause is (PATTERN EXPR).", cp)
                continue
            pat, body = clause
            sub = ctx.child()
            if isinstance(pat, list) and len(pat) == 2 and isinstance(pat[0], Sym) and pat[0].name in ("some", "ok", "err") \
                    and isinstance(pat[1], Sym):
                kind = pat[0].name
                if kind == "some":
                    inner = st[1] if isinstance(st, tuple) and st[0] == "opt" else ANY
                    if st != ANY and not (isinstance(st, tuple) and st[0] == "opt"):
                        self.err("E_TYPE_MISMATCH", ctx.node_id, f"(some x) matches an opt value, got {fmt(st)}.", cp)
                else:
                    is_res = isinstance(st, tuple) and st[0] == "result"
                    inner = (st[1] if kind == "ok" else st[2]) if is_res else ANY
                sub.env[pat[1].name] = inner
            elif pat in (Sym("_"), Sym("nil")) or isinstance(pat, (int, float, str, bool)):
                pass
            else:
                self.err("E_BAD_FORM", ctx.node_id, f"Unknown pattern {dump(pat)}.", cp, ["_", "nil", "(some x)", "(ok x)", "(err x)", "LITERAL"])
            t = self.expr(body, sub, cp + "[1]")
            u = self.unify(result, t)
            if u is None:
                if "nil" in (result, t):
                    result = "nil"
                    continue
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"match clauses have different types: {fmt(result)} and {fmt(t)}.", cp)
            else:
                result = u
        return result

    def lam(self, f, param_types, ctx, path):
        if not (isinstance(f, list) and len(f) == 3 and f[0] == Sym("fn") and isinstance(f[1], list)):
            self.err("E_BAD_FORM", ctx.node_id, f"Expected a function (fn (ARG*) EXPR) taking {len(param_types)} argument(s).", path)
            return ANY
        if len(f[1]) != len(param_types):
            self.err("E_ARITY_MISMATCH", ctx.node_id, f"Function must take {len(param_types)} argument(s), takes {len(f[1])}.", path + "[1]")
        sub = ctx.child()
        for p, t in zip(f[1], param_types):
            if isinstance(p, Sym):
                sub.env[p.name] = t
        return self.expr(f[2], sub, path + "[2]")

    def f_fn(self, e, ctx, path):
        self.err("E_BAD_FORM", ctx.node_id, "Anonymous functions are only allowed as the last argument of map, filter, acc or each.", path)
        return ANY

    def list_elem(self, t, ctx, path, form):
        if t == ANY:
            return ANY
        if isinstance(t, tuple) and t[0] == "list":
            return t[1]
        self.err("E_TYPE_MISMATCH", ctx.node_id, f"{form} expects a list, got {fmt(t)}.", path)
        return ANY

    def f_map(self, e, ctx, path):
        if not self.arity(e, 2, ctx, path, "(map LIST (fn (x) EXPR))"):
            return ANY
        elem = self.list_elem(self.expr(e[1], ctx, path + "[1]"), ctx, path + "[1]", "map")
        return ("list", self.lam(e[2], [elem], ctx, path + "[2]"))

    def f_filter(self, e, ctx, path):
        if not self.arity(e, 2, ctx, path, "(filter LIST (fn (x) BOOL))"):
            return ANY
        lt = self.expr(e[1], ctx, path + "[1]")
        elem = self.list_elem(lt, ctx, path + "[1]", "filter")
        b = self.lam(e[2], [elem], ctx, path + "[2]")
        if not self.compatible("bool", b):
            self.err("E_TYPE_MISMATCH", ctx.node_id, f"filter function must return bool, got {fmt(b)}.", path + "[2]")
        return ("list", elem)

    def f_acc(self, e, ctx, path):
        if not self.arity(e, 3, ctx, path, "(acc LIST INIT (fn (acc x) EXPR))"):
            return ANY
        elem = self.list_elem(self.expr(e[1], ctx, path + "[1]"), ctx, path + "[1]", "acc")
        init = self.expr(e[2], ctx, path + "[2]")
        body = self.lam(e[3], [init, elem], ctx, path + "[3]")
        if not self.compatible(init, body):
            self.err("E_TYPE_MISMATCH", ctx.node_id, f"acc starts with {fmt(init)} but the function returns {fmt(body)}.", path + "[3]",
                     hint="Make the initial value the same type, e.g. 0.0 instead of 0 for a float total.")
        return init

    def rec_fields(self, e, ctx, path):
        out = []
        for i, f in enumerate(e[1:]):
            if isinstance(f, list) and len(f) == 2 and isinstance(f[0], Sym):
                out.append((f[0].name, self.expr(f[1], ctx, f"{path}[{i + 1}][1]")))
            else:
                self.err("E_BAD_FORM", ctx.node_id, f"Record field must be (NAME EXPR), got {dump(f)}.", f"{path}[{i + 1}]")
        return out

    def f_rec(self, e, ctx, path):
        return ("anon", tuple(sorted(self.rec_fields(e, ctx, path))))

    def f_list(self, e, ctx, path):
        t = ANY
        for i, x in enumerate(e[1:]):
            xt = self.expr(x, ctx, f"{path}[{i + 1}]")
            u = self.unify(t, xt)
            if u is None:
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"List items have different types: {fmt(t)} and {fmt(xt)}.", f"{path}[{i + 1}]")
            else:
                t = u
        return ("list", t)

    def f_ok(self, e, ctx, path):
        return ("result", self.expr(e[1], ctx, path + "[1]"), ANY) if self.arity(e, 1, ctx, path, "(ok EXPR)") else ANY

    def f_err(self, e, ctx, path):
        return ("result", ANY, self.expr(e[1], ctx, path + "[1]")) if self.arity(e, 1, ctx, path, "(err EXPR)") else ANY

    def f_try(self, e, ctx, path):
        if not self.arity(e, 1, ctx, path, "(try EXPR)"):
            return ANY
        t = self.expr(e[1], ctx, path + "[1]")
        if isinstance(t, tuple) and t[0] == "result":
            return t[1]
        if t != ANY:
            self.err("E_TYPE_MISMATCH", ctx.node_id, f"try expects a result from (ok ...) or (err ...), got {fmt(t)}.", path)
        return ANY

    # ---- effects ---------------------------------------------------------------
    def table(self, form, ctx, path):
        name = form.name if isinstance(form, Sym) else None
        if name not in self.tables:
            self.err("E_DB_TABLE_NOT_FOUND", ctx.node_id, f"Table '{dump(form)}' does not exist.", path, self.tables,
                     self.suggest(str(name), self.tables))
            return None
        self.dep(ctx.node_id, f"table:{name}")
        return name

    def col_ctx(self, table, ctx, agg=False):
        cols = {c: t for c, t in self.tables[table].items()}
        return ctx.child(columns=cols, agg=agg, table=table)

    def check_col(self, table, form, ctx, path):
        name = form.name if isinstance(form, Sym) else None
        if name not in self.tables[table]:
            fix = self.rename_fix(path, name, self.tables[table]) if name else None
            self.err("E_DB_COL_NOT_FOUND", ctx.node_id, f"Column '{dump(form)}' does not exist in table '{table}'.", path,
                     self.tables[table], f"{self.suggest(str(name), self.tables[table])} Or add the column with a patch on table:{table}.".strip(),
                     fix=fix)
            return False
        return True

    def where(self, clause, table, ctx, path):
        if len(clause) != 2:
            self.err("E_BAD_FORM", ctx.node_id, "(where EXPR) takes one condition.", path)
            return
        t = self.expr(clause[1], self.col_ctx(table, ctx), path + "[1]")
        if not self.compatible("bool", t):
            self.err("E_TYPE_MISMATCH", ctx.node_id, f"where needs a bool condition, got {fmt(t)}.", path + "[1]")

    def f_query(self, e, ctx, path):
        self.need("db_read", ctx, path, "query")
        if len(e) < 2:
            self.err("E_BAD_FORM", ctx.node_id, "(query TABLE CLAUSE*) needs a table.", path)
            return ANY
        table = self.table(e[1], ctx, path + "[1]")
        if table is None:
            return ("list", ANY)
        result = ("rec", table)
        output_cols = dict(self.tables[table])
        # The runtime applies clauses as where -> group/fields -> order -> limit, whatever the
        # written order, so check them in that order too. Only where may repeat.
        rank = {"where": 0, "group": 1, "fields": 2, "order": 3, "limit": 4}
        seen: set = set()
        indexed = list(enumerate(e[2:]))
        indexed.sort(key=lambda ic: rank.get(ic[1][0].name, 5) if isinstance(ic[1], list) and ic[1] and isinstance(ic[1][0], Sym) else 5)
        for i, clause in indexed:
            cp = f"{path}[{i + 2}]"
            if not (isinstance(clause, list) and clause and isinstance(clause[0], Sym)):
                self.err("E_BAD_FORM", ctx.node_id, f"Unknown query clause {dump(clause)}.", cp, ["where", "order", "limit", "group", "fields"])
                continue
            k = clause[0].name
            if k in seen and k != "where":
                self.err("E_BAD_FORM", ctx.node_id, f"A query can have only one ({k} ...) clause.", cp)
                continue
            seen.add(k)
            if k == "where":
                self.where(clause, table, ctx, cp)
            elif k == "order":
                if len(clause) not in (2, 3) or (len(clause) == 3 and clause[2] != Sym("desc")):
                    self.err("E_BAD_FORM", ctx.node_id, "(order NAME) or (order NAME desc).", cp)
                elif not (isinstance(clause[1], Sym) and clause[1].name in output_cols):
                    self.err("E_DB_COL_NOT_FOUND", ctx.node_id, f"Cannot order by '{dump(clause[1])}'.", cp + "[1]", output_cols)
            elif k == "limit":
                if len(clause) != 2 or not self.compatible("int", self.expr(clause[1], ctx, cp + "[1]")):
                    self.err("E_TYPE_MISMATCH", ctx.node_id, "(limit N) needs an int.", cp)
            elif k == "group":
                for j, c in enumerate(clause[1:]):
                    self.check_col(table, c, ctx, f"{cp}[{j + 1}]")
            elif k == "fields":
                sub = self.col_ctx(table, ctx, agg=True)
                fields = self.rec_fields(clause, sub, cp)
                result = ("anon", tuple(sorted(fields)))
                output_cols = dict(fields)
            else:
                self.err("E_BAD_FORM", ctx.node_id, f"Unknown query clause '{k}'.", cp, ["where", "order", "limit", "group", "fields"])
        return ("list", result)

    def write_rec(self, form, table, ctx, path, value_ctx, check_required):
        if not (isinstance(form, list) and form and form[0] == Sym("rec")):
            self.err("E_BAD_FORM", ctx.node_id, "Expected (rec (COLUMN EXPR)+) with the values to write.", path)
            return
        given = set()
        for i, f in enumerate(form[1:]):
            fp = f"{path}[{i + 1}]"
            if not (isinstance(f, list) and len(f) == 2 and isinstance(f[0], Sym)):
                self.err("E_BAD_FORM", ctx.node_id, f"Record field must be (NAME EXPR), got {dump(f)}.", fp)
                continue
            if not self.check_col(table, f[0], ctx, fp + "[0]"):
                self.expr(f[1], value_ctx, fp + "[1]")
                continue
            given.add(f[0].name)
            t = self.expr(f[1], value_ctx, fp + "[1]")
            ct = self.tables[table][f[0].name]
            if not self.compatible(ct, t):
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"Column '{table}.{f[0].name}' is {ct}, got {fmt(t)}.", fp + "[1]")
        if check_required:
            missing = self.required[table] - given
            if missing:
                self.err("E_DB_MISSING_COL", ctx.node_id, f"Insert into '{table}' is missing required column(s): {', '.join(sorted(missing))}.",
                         path, hint="Give them a value or add (default LIT) to the column.")

    def f_insert(self, e, ctx, path):
        self.need("db", ctx, path, "insert")
        if not self.arity(e, 2, ctx, path, "(insert TABLE (rec ...))"):
            return "int"
        table = self.table(e[1], ctx, path + "[1]")
        if table:
            self.write_rec(e[2], table, ctx, path + "[2]", ctx, check_required=True)
        return "int"

    def f_update(self, e, ctx, path):
        self.need("db", ctx, path, "update")
        if not self.arity(e, 3, ctx, path, "(update TABLE (where EXPR) (rec ...))"):
            return "int"
        table = self.table(e[1], ctx, path + "[1]")
        if table:
            if isinstance(e[2], list) and e[2] and e[2][0] == Sym("where"):
                self.where(e[2], table, ctx, path + "[2]")
            else:
                self.err("E_BAD_FORM", ctx.node_id, "update needs (where EXPR) as its second argument.", path + "[2]",
                         hint="To change every row write (where true).")
            self.write_rec(e[3], table, ctx, path + "[3]", self.col_ctx(table, ctx), check_required=False)
        return "int"

    def f_delete(self, e, ctx, path):
        self.need("db", ctx, path, "delete")
        if not self.arity(e, 2, ctx, path, "(delete TABLE (where EXPR))"):
            return "int"
        table = self.table(e[1], ctx, path + "[1]")
        if table:
            if isinstance(e[2], list) and e[2] and e[2][0] == Sym("where"):
                self.where(e[2], table, ctx, path + "[2]")
            else:
                self.err("E_BAD_FORM", ctx.node_id, "delete needs (where EXPR).", path + "[2]")
        return "int"

    def f_go(self, e, ctx, path):
        self.need("ui", ctx, path, "go")
        if self.arity(e, 1, ctx, path, "(go PATH)"):
            self.expr(e[1], ctx, path + "[1]")
            if isinstance(e[1], str):
                paths = {n.name for n in self.g.of("route")}
                if e[1] not in paths:
                    self.err("E_UNKNOWN_ROUTE", ctx.node_id, f"No route for '{e[1]}'.", path + "[1]", paths, self.suggest(e[1], paths))
        return "nil"

    def f_msg(self, e, ctx, path):
        self.need("ui", ctx, path, "msg")
        if self.arity(e, 1, ctx, path, "(msg EXPR)"):
            self.expr(e[1], ctx, path + "[1]")
        return "nil"

    def f_fetch(self, e, ctx, path):
        self.need("http", ctx, path, "fetch")
        if self.arity(e, 1, ctx, path, "(fetch URL)"):
            t = self.expr(e[1], ctx, path + "[1]")
            if not self.compatible("str", t):
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"fetch expects a str URL, got {fmt(t)}.", path + "[1]")
        return "str"

    # ---- UI ------------------------------------------------------------------------
    def state_ref(self, form, ctx, path, allowed, widget):
        name = form.name if isinstance(form, Sym) else None
        if name not in self.states:
            self.err("E_NOT_STATE", ctx.node_id, f"{widget} must bind a state node, got '{dump(form)}'.", path, self.states,
                     self.suggest(str(name), self.states))
            return None
        self.dep(ctx.node_id, f"state:{name}")
        t = self.states[name]
        if allowed and t not in allowed and t != ANY:
            self.err("E_TYPE_MISMATCH", ctx.node_id, f"{widget} needs a {' or '.join(sorted(allowed))} state; '{name}' is {fmt(t)}.", path)
        return t

    def handler_call(self, call, ctx, path):
        """An event handler: a call to a fn node whose arguments are evaluated in the view."""
        if not (isinstance(call, list) and call and isinstance(call[0], Sym) and call[0].name in self.fns):
            head = dump(call[0]) if isinstance(call, list) and call else dump(call)
            if head == "fn":
                hint = "Inline functions are not allowed here: add a fn node with (uses ...) and call it, e.g. (on (clear_cart))."
            else:
                hint = (self.suggest(head, self.fns) or
                        f"Add the node in the same patch: (put (fn {head} () nil (uses ...) BODY)).")
            self.err("E_UNKNOWN_FN", ctx.node_id, f"An event handler must call a fn node, got '{head}'.", path, self.fns, hint)
            return
        name = call[0].name
        params = self.fns[name][0]
        self.dep(ctx.node_id, f"fn:{name}")
        if len(call) - 1 != len(params):
            self.err("E_ARITY_MISMATCH", ctx.node_id, f"'{name}' takes {len(params)} arguments, got {len(call) - 1}.", path)
        for i, arg in enumerate(call[1:]):
            t = self.expr(arg, ctx, f"{path}[{i + 1}]")
            if i < len(params) and not self.compatible(params[i][1], t):
                self.err("E_TYPE_MISMATCH", ctx.node_id, f"Argument '{params[i][0]}' of '{name}' expects {fmt(params[i][1])}, got {fmt(t)}.",
                         f"{path}[{i + 1}]")

    def check_ui(self, u, ctx, path):
        if not (isinstance(u, list) and u and isinstance(u[0], Sym)):
            self.err("E_UNKNOWN_UI", ctx.node_id, f"Expected a UI form, got {dump(u)}.", path, UI_FORMS)
            return
        h, a = u[0].name, u[1:]
        if h in ("col", "row"):
            if not a:
                self.err("E_BAD_FORM", ctx.node_id, f"({h}) needs at least one child.", path)
            for i, c in enumerate(a):
                self.check_ui(c, ctx, f"{path}[{i + 1}]")
        elif h == "text":
            if len(a) not in (1, 2):
                self.err("E_BAD_FORM", ctx.node_id, "(text EXPR STYLE?).", path)
                return
            self.expr(a[0], ctx, path + "[1]")
            if len(a) == 2 and not (isinstance(a[1], Sym) and a[1].name in STYLES):
                self.err("E_BAD_FORM", ctx.node_id, f"Unknown text style '{dump(a[1])}'.", path + "[2]", STYLES)
        elif h == "button":
            if len(a) not in (2, 3) or not (isinstance(a[1], list) and len(a[1]) == 2 and a[1][0] == Sym("on")):
                self.err("E_BAD_FORM", ctx.node_id, "(button LABEL (on (FN ARG*)) STYLE?).", path)
                return
            if len(a) == 3 and not (isinstance(a[2], Sym) and a[2].name in BUTTON_STYLES):
                self.err("E_BAD_FORM", ctx.node_id, f"Unknown button style '{dump(a[2])}'.", path + "[3]", BUTTON_STYLES)
            self.expr(a[0], ctx, path + "[1]")
            self.handler_call(a[1][1], ctx, path + "[2][1]")
        elif h in ("input", "number", "check"):
            if len(a) != 1 or not isinstance(a[0], Sym):
                self.err("E_BAD_FORM", ctx.node_id, f"({h} STATE) takes the name of a state node, got {dump(u)}.", path,
                         hint=f"Declare the state with (put (state NAME TYPE INITIAL)) and write ({h} NAME); labels go in a (text ...).")
                return
            allowed = {"input": {"str"}, "number": {"int", "float"}, "check": {"bool"}}[h]
            self.state_ref(a[0], ctx, path + "[1]", allowed, h)
        elif h == "select":
            if len(a) != 2:
                self.err("E_BAD_FORM", ctx.node_id, "(select STATE OPTIONS).", path)
                return
            st = self.state_ref(a[0], ctx, path + "[1]", None, "select")
            ot = self.expr(a[1], ctx, path + "[2]")
            elem = self.list_elem(ot, ctx, path + "[2]", "select")
            fields = self.fields_of(elem)
            if fields is not None:
                missing = {"value", "label"} - set(fields)
                if missing:
                    self.err("E_UNKNOWN_FIELD", ctx.node_id, f"select options need fields value and label; missing {', '.join(sorted(missing))}.",
                             path + "[2]", fields, "In a query use (fields (value id) (label name)).")
                elif st is not None and not self.compatible(st, fields["value"]):
                    self.err("E_TYPE_MISMATCH", ctx.node_id, f"select state is {fmt(st)} but option values are {fmt(fields['value'])}.", path)
        elif h == "grid":
            if len(a) < 2 or not (isinstance(a[1], list) and a[1] and a[1][0] == Sym("cols")):
                self.err("E_BAD_FORM", ctx.node_id, "(grid ROWS (cols NAME+) (action LABEL (fn (r) CALL))*).", path)
                return
            elem = self.list_elem(self.expr(a[0], ctx, path + "[1]"), ctx, path + "[1]", "grid")
            fields = self.fields_of(elem)
            for i, c in enumerate(a[1][1:]):
                name = c.name if isinstance(c, Sym) else dump(c)
                if fields is not None and name not in fields:
                    self.err("E_UNKNOWN_FIELD", ctx.node_id, f"grid rows have no field '{name}'.", f"{path}[2][{i + 1}]", fields,
                             self.suggest(name, fields), fix=self.rename_fix(f"{path}[2][{i + 1}]", name, fields))
            for j, act in enumerate(a[2:]):
                ap = f"{path}[{j + 3}]"
                f = act[2] if isinstance(act, list) and len(act) == 3 else None
                if not (isinstance(act, list) and len(act) == 3 and act[0] == Sym("action") and isinstance(f, list)
                        and len(f) == 3 and f[0] == Sym("fn") and isinstance(f[1], list) and len(f[1]) == 1
                        and isinstance(f[1][0], Sym)):
                    self.err("E_BAD_FORM", ctx.node_id, "A grid action is (action LABEL (fn (row) (FN ARG*))).", ap,
                             hint='Example: (action "Remove" (fn (r) (remove_line r.product))).')
                    continue
                sub = ctx.child()
                sub.env[f[1][0].name] = elem
                self.expr(act[1], sub, ap + "[1]")
                self.handler_call(f[2], sub, ap + "[2][2]")
        elif h == "each":
            if len(a) != 2:
                self.err("E_BAD_FORM", ctx.node_id, "(each LIST (fn (x) UI)).", path)
                return
            elem = self.list_elem(self.expr(a[0], ctx, path + "[1]"), ctx, path + "[1]", "each")
            f = a[1]
            if not (isinstance(f, list) and len(f) == 3 and f[0] == Sym("fn") and isinstance(f[1], list) and len(f[1]) == 1
                    and isinstance(f[1][0], Sym)):
                self.err("E_BAD_FORM", ctx.node_id, "each needs (fn (x) UI) with one argument.", path + "[2]")
                return
            sub = ctx.child()
            sub.env[f[1][0].name] = elem
            self.check_ui(f[2], sub, path + "[2][2]")
        elif h == "when":
            if len(a) != 2:
                self.err("E_BAD_FORM", ctx.node_id, "(when COND UI).", path)
                return
            if not self.compatible("bool", self.expr(a[0], ctx, path + "[1]")):
                self.err("E_TYPE_MISMATCH", ctx.node_id, "when needs a bool condition.", path + "[1]")
            self.check_ui(a[1], ctx, path + "[2]")
        elif h == "link":
            if len(a) != 2 or not isinstance(a[1], str):
                self.err("E_BAD_FORM", ctx.node_id, '(link LABEL "/path").', path)
                return
            self.expr(a[0], ctx, path + "[1]")
            paths = {n.name for n in self.g.of("route")}
            if a[1] not in paths:
                self.err("E_UNKNOWN_ROUTE", ctx.node_id, f"No route for '{a[1]}'.", path + "[2]", paths, self.suggest(a[1], paths))
        elif h == "show":
            if len(a) != 1 or not isinstance(a[0], Sym):
                self.err("E_BAD_FORM", ctx.node_id, "(show VIEW).", path)
                return
            v = a[0].name
            if v not in self.views:
                self.err("E_UNKNOWN_VIEW", ctx.node_id, f"View '{v}' does not exist.", path + "[1]", self.views, self.suggest(v, self.views))
            else:
                self.dep(ctx.node_id, f"view:{v}")
        else:
            self.err("E_UNKNOWN_UI", ctx.node_id, f"'{h}' is not a UI form.", path, UI_FORMS, self.suggest(h, UI_FORMS))


def check(graph: Graph):
    """Return (diagnostics, deps) for the whole graph."""
    return Checker(graph).run()
