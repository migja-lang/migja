"""Count the Qwen3 tokens of each reference app's source (what a model has to write or read).

Counts every hand-written source file in the app folder; skips bench.json, .gitignore,
package-lock.json, node_modules, build output and caches.

Usage:
  .venv\\Scripts\\python benchmark\\measure_app_tokens.py
"""

from __future__ import annotations

import pathlib

from transformers import AutoTokenizer

ROOT = pathlib.Path(__file__).parents[1]
APPS = {
    "migja-hand": [ROOT / "benchmark" / "apps" / "migja-hand" / "app.migja"],
    "migja-claude": None,
    "vanilla": None,
    "react": None,
}
SKIP_DIRS = {"node_modules", "dist", "build", "__pycache__", ".vite"}
SKIP_FILES = {"bench.json", ".gitignore", "package-lock.json"}


def files(app: str) -> list[pathlib.Path]:
    if APPS[app] is not None:
        return APPS[app]
    base = ROOT / "benchmark" / "apps" / app
    return sorted(p for p in base.rglob("*") if p.is_file() and p.name not in SKIP_FILES
                  and not (set(p.relative_to(base).parts) & SKIP_DIRS))


def main() -> None:
    tok = AutoTokenizer.from_pretrained("unsloth/Qwen3-8B-unsloth-bnb-4bit")
    lines = ["| App | Files | Tokens |", "| :--- | :--- | ---: |"]
    for app in APPS:
        fs = files(app)
        per = [(f, len(tok.encode(f.read_text(encoding="utf-8"), add_special_tokens=False))) for f in fs]
        detail = ", ".join(f"`{f.name}` {n}" for f, n in per)
        lines.append(f"| {app} | {detail} | {sum(n for _, n in per)} |")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
