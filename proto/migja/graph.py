"""Graph store: nodes with stable IDs and versions, persistence, summary and patches."""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
from dataclasses import dataclass

from .diagnostics import Diagnostic
from .sexpr import ParseError, Sym, dump, parse_all

KINDS = ("table", "type", "state", "fn", "view", "route")
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*$")


@dataclass
class Node:
    kind: str
    name: str
    form: list
    ver: int = 1

    @property
    def id(self) -> str:
        return f"{self.kind}:{self.name}"

    @property
    def src(self) -> str:
        return dump(self.form)

    @property
    def hash(self) -> str:
        return hashlib.sha256(self.src.encode("utf-8")).hexdigest()[:12]


def node_from_form(form) -> tuple[Node | None, Diagnostic | None]:
    if not isinstance(form, list) or not form or not isinstance(form[0], Sym):
        return None, Diagnostic(
            "E_BAD_NODE", "?", "A top-level form must be a node like (fn NAME ...).", available=list(KINDS)
        )
    kind = form[0].name
    if kind not in KINDS:
        return None, Diagnostic("E_BAD_NODE", "?", f"Unknown node kind '{kind}'.", available=list(KINDS))
    if len(form) < 3:
        return None, Diagnostic("E_BAD_NODE", f"{kind}:?", f"Node '{kind}' needs a name and a body.")
    name = form[1]
    if kind == "route":
        if not isinstance(name, str) or not name.startswith("/"):
            return None, Diagnostic(
                "E_BAD_NODE", "route:?", "A route path must be a string starting with '/'.",
                repair_hint='Write it like (route "/sales" sales).',
            )
        return Node(kind, name, form), None
    if not isinstance(name, Sym) or not IDENT.match(name.name):
        return None, Diagnostic(
            "E_BAD_NAME", f"{kind}:?", f"'{dump(name)}' is not a valid {kind} name.",
            repair_hint="Use letters, digits and underscores, starting with a letter.",
        )
    return Node(kind, name.name, form), None


class Graph:
    def __init__(self, nodes: list[Node] | None = None):
        self.nodes: dict[str, Node] = {}
        for n in nodes or []:
            self.nodes[n.id] = n

    # ---- construction -------------------------------------------------
    @classmethod
    def from_source(cls, text: str) -> tuple["Graph", list[Diagnostic]]:
        try:
            forms = parse_all(text)
        except ParseError as e:
            return cls(), [Diagnostic(
                "E_SYNTAX", "?", str(e), repair_hint="Check that every '(' has a matching ')' and strings are closed."
            )]
        g, diags = cls(), []
        for f in forms:
            n, d = node_from_form(f)
            if d:
                diags.append(d)
                continue
            if n.id in g.nodes:
                diags.append(Diagnostic(
                    "E_DUPLICATE_NODE", n.id, f"Node '{n.id}' is defined twice.", repair_hint="Rename or remove one of them."
                ))
                continue
            g.nodes[n.id] = n
        return g, diags

    @classmethod
    def load(cls, path: pathlib.Path) -> "Graph":
        data = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
        nodes = []
        for entry in data["nodes"]:
            n, d = node_from_form(parse_all(entry["src"])[0])
            if d:
                raise ValueError(f"corrupt graph file {path}: {d.short()}")
            n.ver = entry["ver"]
            nodes.append(n)
        return cls(nodes)

    def save(self, path: pathlib.Path, deps: dict[str, list[str]] | None = None) -> None:
        deps = deps or {}
        data = {
            "migja": "0.1",
            "nodes": [
                {"id": n.id, "ver": n.ver, "hash": n.hash, "deps": deps.get(n.id, []), "src": n.src}
                for n in self.nodes.values()
            ],
        }
        tmp = pathlib.Path(str(path) + ".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        tmp.replace(path)  # atomic on the same volume

    def copy(self) -> "Graph":
        return Graph([Node(n.kind, n.name, n.form, n.ver) for n in self.nodes.values()])

    def to_source(self) -> str:
        return "\n\n".join(n.src for n in self.nodes.values()) + "\n"

    def of(self, kind: str) -> list[Node]:
        return [n for n in self.nodes.values() if n.kind == kind]

    # ---- queries -------------------------------------------------------
    def summary(self, deps: dict[str, list[str]] | None = None) -> str:
        deps = deps or {}
        lines = []
        for n in self.nodes.values():
            f = n.form
            if n.kind == "fn":
                sig = dump(f[:5])[:-1] + ")"
            elif n.kind == "view":
                uses = deps.get(n.id, [])
                sig = f"(view {n.name})" + (" -> " + " ".join(uses) if uses else "")
            else:
                sig = n.src
            lines.append(f"{sig} v{n.ver}")
        return "\n".join(lines)

    def show(self, ids: list[str]) -> tuple[str, list[Diagnostic]]:
        out, diags = [], []
        for i in ids:
            n = self.nodes.get(i)
            if n is None:
                diags.append(Diagnostic("E_NODE_NOT_FOUND", i, f"No node '{i}'.", available=sorted(self.nodes)))
            else:
                out.append(f"{n.src} ; v{n.ver}")
        return "\n".join(out), diags


# ---- patches ------------------------------------------------------------
def _ver(op: list) -> int | None:
    for part in op[2:]:
        if isinstance(part, list) and len(part) == 2 and part[0] == Sym("ver") and isinstance(part[1], int):
            return part[1]
    return None


def apply_patch(graph: Graph, text: str, check) -> tuple[Graph | None, list[Diagnostic], list[str]]:
    """Apply a patch atomically. `check(graph)` returns (diagnostics, deps).

    Returns (new_graph, [], changed_ids) on success or (None, diagnostics, []) on failure.
    """
    try:
        forms = parse_all(text)
    except ParseError as e:
        return None, [Diagnostic("E_SYNTAX", "patch", str(e), phase="patch")], []
    if len(forms) != 1 or not isinstance(forms[0], list) or not forms[0] or forms[0][0] != Sym("patch"):
        return None, [Diagnostic(
            "E_BAD_PATCH", "patch", "A patch must be a single (patch OP+) form.",
            repair_hint="Write (patch (put NODE) (put NODE (ver N)) (drop ID (ver N))).", phase="patch",
        )], []
    new, diags, changed = graph.copy(), [], []
    for i, op in enumerate(forms[0][1:]):
        path = f"op[{i}]"
        if not isinstance(op, list) or not op or op[0] not in (Sym("put"), Sym("drop")):
            diags.append(Diagnostic("E_BAD_PATCH", "patch", "Each operation must be (put ...) or (drop ...).", path, phase="patch"))
            continue
        ver = _ver(op)
        if op[0] == Sym("put"):
            if len(op) < 2:
                diags.append(Diagnostic("E_BAD_PATCH", "patch", "(put) needs a node.", path, phase="patch"))
                continue
            n, d = node_from_form(op[1])
            if d:
                d.path, d.phase = path, "patch"
                diags.append(d)
                continue
            old = new.nodes.get(n.id)
            if ver is None:
                if old is not None:
                    diags.append(Diagnostic(
                        "E_NODE_EXISTS", n.id, f"Node '{n.id}' already exists at v{old.ver}.", path,
                        repair_hint=f"To replace it write (put NODE (ver {old.ver})).", phase="patch",
                    ))
                    continue
                n.ver = 1
            else:
                if old is None:
                    diags.append(Diagnostic(
                        "E_NODE_NOT_FOUND", n.id, f"Node '{n.id}' does not exist.", path,
                        repair_hint="To add a new node write (put NODE) without (ver N).", phase="patch",
                    ))
                    continue
                if old.ver != ver:
                    diags.append(Diagnostic(
                        "E_STALE_VER", n.id, f"Patch targets v{ver} but '{n.id}' is at v{old.ver}.", path,
                        repair_hint=f"Re-query {n.id} and rewrite the change against v{old.ver}.", phase="patch",
                    ))
                    continue
                n.ver = old.ver + 1
            new.nodes[n.id] = n
            changed.append(n.id)
        else:
            target = op[1] if len(op) > 1 else None
            tid = target.name if isinstance(target, Sym) else target
            old = new.nodes.get(tid) if isinstance(tid, str) else None
            if old is None:
                diags.append(Diagnostic(
                    "E_NODE_NOT_FOUND", str(tid), f"Node '{tid}' does not exist.", path,
                    available=sorted(new.nodes), phase="patch",
                ))
                continue
            if ver != old.ver:
                diags.append(Diagnostic(
                    "E_STALE_VER", old.id, f"Drop needs (ver {old.ver}).", path,
                    repair_hint=f"Write (drop {old.id} (ver {old.ver})).", phase="patch",
                ))
                continue
            del new.nodes[old.id]
            changed.append(old.id)
    if diags:
        return None, diags, []
    check_diags, _ = check(new)
    if check_diags:
        for d in check_diags:
            d.phase = "patch"
        return None, check_diags, []
    return new, [], changed
