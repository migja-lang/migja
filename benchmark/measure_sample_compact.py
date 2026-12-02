"""Compact-Python sample: Qwen3 tokens per task for Migja (real node patches), FastHTML,
React and HTML/JS (search/replace blocks, old + new), plus the size of each base app.

Usage:
  .venv\\Scripts\\python benchmark\\measure_sample_compact.py
"""

from __future__ import annotations

import json
import pathlib
import sys

from transformers import AutoTokenizer

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "benchmark"))
from measure_migja_patches import BASE, SEEDS, SOL, apply_text, real_patch  # noqa: E402

TASKS = ["C01", "C06", "E01", "E07", "R01", "U02"]


def main() -> None:
    tok = AutoTokenizer.from_pretrained("unsloth/Qwen3-8B-unsloth-bnb-4bit")
    n = lambda s: len(tok.encode(s, add_special_tokens=False)) if s else 0  # noqa: E731

    def edits(stack, tid):
        es = json.loads((SOL / stack / f"{tid}.json").read_text(encoding="utf-8"))
        return sum(n(e.get("old", "")) + n(e.get("new", "")) + n(e.get("content", "")) for e in es)

    base = BASE.read_text(encoding="utf-8")
    rows = []
    for tid in TASKS:
        start = apply_text(base, json.loads((SEEDS / f"{tid}.json").read_text(encoding="utf-8"))) if tid.startswith("R") else base
        end = apply_text(start, json.loads((SOL / "migja" / f"{tid}.json").read_text(encoding="utf-8")))
        rows.append((tid, n(real_patch(start, end)), edits("fasthtml", tid), edits("react", tid), edits("vanilla", tid)))
    print("| Task | Migja (real patch) | FastHTML | React | HTML/JS |")
    print("| :--- | ---: | ---: | ---: | ---: |")
    for r in rows:
        print("| " + " | ".join(str(x) for x in r) + " |")
    tot = [sum(r[i] for r in rows) for i in range(1, 5)]
    print(f"| **Total** | **{tot[0]}** | **{tot[1]}** | **{tot[2]}** | **{tot[3]}** |")
    print(f"\nFastHTML / Migja = {tot[1] / tot[0]:.2f}x ; React / Migja = {tot[2] / tot[0]:.2f}x ; HTML/JS / Migja = {tot[3] / tot[0]:.2f}x")
    apps = {
        "Migja": [BASE],
        "FastHTML": [ROOT / "benchmark/apps/fasthtml/app.py"],
        "React": [ROOT / "benchmark/apps/react" / p for p in ("server.py", "src/App.jsx", "src/main.jsx", "index.html", "vite.config.js", "package.json")],
        "HTML/JS": [ROOT / "benchmark/apps/vanilla/server.py", ROOT / "benchmark/apps/vanilla/static/app.js"],
    }
    print("\nBase app size: " + ", ".join(f"{k} {sum(n(p.read_text(encoding='utf-8')) for p in v)}" for k, v in apps.items()))


if __name__ == "__main__":
    main()
