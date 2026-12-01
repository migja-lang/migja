"""Size of each reference solution in Qwen3 tokens, per stack.

An edit's size is what a model would have to write: the `new` text of a replace (plus the
`old` anchor it has to quote to locate the change), or the full `content` of a new file.
Reported both ways: written (new + content) and written including anchors.

Usage:
  .venv\\Scripts\\python benchmark\\measure_edit_tokens.py
"""

from __future__ import annotations

import json
import pathlib
import statistics

from transformers import AutoTokenizer

ROOT = pathlib.Path(__file__).parents[1]
SOL = ROOT / "benchmark" / "tasks" / "solutions"
STACKS = ["migja", "vanilla", "react"]


def main() -> None:
    tok = AutoTokenizer.from_pretrained("unsloth/Qwen3-8B-unsloth-bnb-4bit")
    n = lambda s: len(tok.encode(s, add_special_tokens=False)) if s else 0  # noqa: E731
    sizes: dict[str, dict[str, tuple[int, int]]] = {}
    for stack in STACKS:
        d = SOL / stack
        if not d.is_dir():
            continue
        sizes[stack] = {}
        for f in sorted(d.glob("*.json")):
            written = anchors = 0
            for e in json.loads(f.read_text(encoding="utf-8")):
                written += n(e.get("new", "")) + n(e.get("content", ""))
                anchors += n(e.get("old", ""))
            sizes[stack][f.stem] = (written, written + anchors)
    ids = sorted(set().union(*[set(v) for v in sizes.values()]))
    stacks = [s for s in STACKS if s in sizes]
    print("| Task | " + " | ".join(f"{s} written / +anchors" for s in stacks) + " |")
    print("| :--- |" + " ---: |" * len(stacks))
    for i in ids:
        print(f"| {i} | " + " | ".join(f"{sizes[s][i][0]} / {sizes[s][i][1]}" if i in sizes[s] else "-" for s in stacks) + " |")
    for kind, prefix in (("create", "C"), ("evolve", "E"), ("repair", "R"), ("user", "U"), ("all", "")):
        cells = []
        for s in stacks:
            vals = [v for k, v in sizes[s].items() if k.startswith(prefix)]
            if vals:
                cells.append(f"{statistics.median(v[0] for v in vals):.0f} / {statistics.median(v[1] for v in vals):.0f}")
            else:
                cells.append("-")
        print(f"| **median {kind}** | " + " | ".join(cells) + " |")


if __name__ == "__main__":
    main()
