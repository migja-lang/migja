"""Migja prototype CLI.

  python -m migja import APP.migja [--out app.migja.json]   build a graph from source and check it
  python -m migja check  app.migja.json [--json]
  python -m migja summary app.migja.json
  python -m migja nodes  app.migja.json ID [ID ...]
  python -m migja patch  app.migja.json PATCH_FILE|- [--json]
  python -m migja export app.migja.json
  python -m migja run    app.migja.json [--port 8765]

Run from the `proto/` directory, or put it on PYTHONPATH.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

from .checker import check
from .diagnostics import write_log
from .graph import Graph, apply_patch


def log_path_for(graph_path: pathlib.Path) -> pathlib.Path:
    return graph_path.parent / "logs" / "migja-diagnostics.jsonl"


def report(diags, as_json: bool, log: pathlib.Path) -> int:
    write_log(diags, log)
    if as_json:
        print(json.dumps({"ok": not diags, "diagnostics": [d.to_dict() for d in diags]}, ensure_ascii=False, indent=1))
    elif diags:
        for d in diags:
            print(d.short())
    else:
        print("ok")
    return 1 if diags else 0


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except AttributeError:
            pass
    ap = argparse.ArgumentParser(prog="migja")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("import")
    p.add_argument("src")
    p.add_argument("--out")
    p.add_argument("--json", action="store_true")
    for name in ("check", "summary", "export"):
        p = sub.add_parser(name)
        p.add_argument("graph")
        p.add_argument("--json", action="store_true")
    p = sub.add_parser("nodes")
    p.add_argument("graph")
    p.add_argument("ids", nargs="+")
    p = sub.add_parser("patch")
    p.add_argument("graph")
    p.add_argument("patch")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("run")
    p.add_argument("graph")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--db")
    args = ap.parse_args(argv)

    if args.cmd == "import":
        src = pathlib.Path(args.src)
        out = pathlib.Path(args.out) if args.out else src.with_suffix(".migja.json")
        g, diags = Graph.from_source(src.read_text(encoding="utf-8"))
        if not diags:
            diags, deps = check(g)
        if diags:
            return report(diags, args.json, log_path_for(out))
        g.save(out, deps)
        print(f"ok: {len(g.nodes)} nodes -> {out}")
        return 0

    graph_path = pathlib.Path(args.graph)
    log = log_path_for(graph_path)
    g = Graph.load(graph_path)

    if args.cmd == "check":
        diags, _ = check(g)
        return report(diags, args.json, log)
    if args.cmd == "summary":
        _, deps = check(g)
        print(g.summary(deps))
        return 0
    if args.cmd == "export":
        print(g.to_source(), end="")
        return 0
    if args.cmd == "nodes":
        text, diags = g.show(args.ids)
        if text:
            print(text)
        return report(diags, False, log) if diags else 0
    if args.cmd == "patch":
        text = sys.stdin.read() if args.patch == "-" else pathlib.Path(args.patch).read_text(encoding="utf-8")
        new, diags, changed = apply_patch(g, text, check)
        if diags:
            return report(diags, args.json, log)
        _, deps = check(new)
        new.save(graph_path, deps)
        vers = {i: new.nodes[i].ver for i in changed if i in new.nodes}
        if args.json:
            print(json.dumps({"ok": True, "changed": changed, "versions": vers}))
        else:
            print("ok: " + ", ".join(f"{i} v{v}" if v else f"{i} dropped" for i, v in
                                     ((i, vers.get(i)) for i in changed)))
        return 0
    if args.cmd == "run":
        from .server import serve
        db = pathlib.Path(args.db) if args.db else graph_path.with_suffix("").with_suffix(".db")
        print(f"Migja app on http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
        try:
            serve(graph_path, db, log, args.port)
        except KeyboardInterrupt:
            pass
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
