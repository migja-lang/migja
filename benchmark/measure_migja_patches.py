"""Size of each Migja reference solution as a REAL Migja patch, in Qwen3 tokens.

The reference solutions are stored as text edits (old/new) on app.migja. A model using the
Migja protocol does not write text diffs: it writes (patch (put NODE) ...) with every changed
or added node in full, and (drop ID) for removed ones. This script applies each solution,
diffs the node graphs, and measures the patch the model would actually have to write.

Usage:
  .venv\\Scripts\\python benchmark\\measure_migja_patches.py
"""

from __future__ import annotations

import json
import pathlib
import statistics
import sys

from transformers import AutoTokenizer

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "proto"))
sys.path.insert(0, str(ROOT / "benchmark" / "tasks"))
from apply import EditError, apply_edits  # noqa: E402
from migja.graph import Graph  # noqa: E402

BASE = ROOT / "benchmark" / "apps" / "migja-hand" / "app.migja"
SOL = ROOT / "benchmark" / "tasks" / "solutions"
SEEDS = ROOT / "benchmark" / "tasks" / "seeds" / "migja"


def apply_text(text: str, edits: list[dict]) -> str:
    tmp = pathlib.Path(ROOT / "benchmark" / "runs" / "_patchmeasure")
    tmp.mkdir(parents=True, exist_ok=True)
    (tmp / "app.migja").write_text(text, encoding="utf-8")
    apply_edits(tmp, edits)
    return (tmp / "app.migja").read_text(encoding="utf-8")


def real_patch(before: str, after: str) -> str:
    g0, _ = Graph.from_source(before)
    g1, _ = Graph.from_source(after)
    ops = [f"(put {n.src})" for i, n in g1.nodes.items() if i not in g0.nodes or g0.nodes[i].src != n.src]
    ops += [f"(drop {i})" for i in g0.nodes if i not in g1.nodes]
    return "(patch " + " ".join(ops) + ")"


def edit_tokens(n, path: pathlib.Path) -> int:
    return sum(n(e.get("old", "")) + n(e.get("new", "")) + n(e.get("content", "")) for e in json.loads(path.read_text(encoding="utf-8")))


def main() -> None:
    tok = AutoTokenizer.from_pretrained("unsloth/Qwen3-8B-unsloth-bnb-4bit")
    n = lambda s: len(tok.encode(s, add_special_tokens=False)) if s else 0  # noqa: E731
    base = BASE.read_text(encoding="utf-8")
    rows = {}
    for f in sorted((SOL / "migja").glob("*.json")):
        tid = f.stem
        start = base
        if tid.startswith("R"):
            start = apply_text(base, json.loads((SEEDS / f"{tid}.json").read_text(encoding="utf-8")))
        end = apply_text(start, json.loads(f.read_text(encoding="utf-8")))
        patch = real_patch(start, end)
        rows[tid] = {
            "migja_textdiff": edit_tokens(n, f),
            "migja_patch": n(patch),
            "vanilla": edit_tokens(n, SOL / "vanilla" / f"{tid}.json"),
            "react": edit_tokens(n, SOL / "react" / f"{tid}.json"),
        }
    print("| Task | Migja text diff (old+new) | **Migja real patch** | HTML/JS (old+new) | React (old+new) |")
    print("| :--- | ---: | ---: | ---: | ---: |")
    for tid, r in rows.items():
        print(f"| {tid} | {r['migja_textdiff']} | **{r['migja_patch']}** | {r['vanilla']} | {r['react']} |")
    for kind, prefix in (("create", "C"), ("evolve", "E"), ("repair", "R"), ("user", "U"), ("all", "")):
        sel = [r for t, r in rows.items() if t.startswith(prefix)]
        tot = {k: sum(r[k] for r in sel) for k in sel[0]}
        med = {k: statistics.median(r[k] for r in sel) for k in sel[0]}
        print(f"| **{kind} total** | {tot['migja_textdiff']} | **{tot['migja_patch']}** | {tot['vanilla']} | {tot['react']} |")
        print(f"| {kind} median | {med['migja_textdiff']:.0f} | {med['migja_patch']:.0f} | {med['vanilla']:.0f} | {med['react']:.0f} |")
    t = {k: sum(r[k] for r in rows.values()) for k in next(iter(rows.values()))}
    print(f"\nreal patch vs HTML/JS: {t['vanilla'] / t['migja_patch']:.2f}x ; vs React: {t['react'] / t['migja_patch']:.2f}x")


if __name__ == "__main__":
    main()
