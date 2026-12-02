"""Make a runnable copy of a reference app with edits applied (seeded bugs, reference
solutions, or later a model's changes).

An edit file is a JSON list of operations on files relative to the app directory:
  {"file": "server.py", "old": "...", "new": "..."}   replace text that occurs exactly once
  {"file": "src/Suppliers.jsx", "content": "..."}     create or overwrite a file
  {"file": "static/old.js", "delete": true}            delete a file
"""

from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess

ROOT = pathlib.Path(__file__).parents[2]
BASES = {
    "migja": ROOT / "benchmark" / "apps" / "migja-hand",
    "vanilla": ROOT / "benchmark" / "apps" / "vanilla",
    "react": ROOT / "benchmark" / "apps" / "react",
    "fasthtml": ROOT / "benchmark" / "apps" / "fasthtml",
}
TASKS_DIR = pathlib.Path(__file__).parent
SKIP = {"node_modules", "dist", "__pycache__", ".vite", ".sesskey"}


class EditError(ValueError):
    pass


def apply_edits(appdir: pathlib.Path, edits: list[dict]) -> None:
    for i, e in enumerate(edits):
        rel = e.get("file")
        if not rel or ".." in pathlib.PurePath(rel).parts or pathlib.PurePath(rel).is_absolute():
            raise EditError(f"edit {i}: bad file path {rel!r}")
        path = appdir / rel
        if e.get("delete"):
            if not path.exists():
                raise EditError(f"edit {i}: {rel} does not exist")
            path.unlink()
        elif "content" in e:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(e["content"], encoding="utf-8", newline="\n")
        else:
            if not path.exists():
                raise EditError(f"edit {i}: {rel} does not exist")
            text = path.read_text(encoding="utf-8")
            n = text.count(e["old"])
            if n != 1:
                raise EditError(f"edit {i}: 'old' text occurs {n} times in {rel}, expected exactly 1")
            path.write_text(text.replace(e["old"], e["new"]), encoding="utf-8", newline="\n")


def load_edits(path: pathlib.Path | None) -> list[dict]:
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8")) if path else []


def seed_file(stack: str, task_id: str) -> pathlib.Path:
    return TASKS_DIR / "seeds" / stack / f"{task_id}.json"


def solution_file(stack: str, task_id: str) -> pathlib.Path:
    return TASKS_DIR / "solutions" / stack / f"{task_id}.json"


def materialize(stack: str, dest: pathlib.Path, edit_lists: list[list[dict]]) -> pathlib.Path:
    """Copy the stack's reference app to dest and apply each edit list in order."""
    base = BASES[stack]
    shutil.copytree(base, dest, ignore=lambda d, names: [n for n in names if n in SKIP])
    if stack == "react" and (base / "node_modules").is_dir():
        # Reuse the base install through a directory junction (no admin rights needed).
        subprocess.run(["cmd", "/c", "mklink", "/J", str(dest / "node_modules"), str(base / "node_modules")],
                       capture_output=True, check=True)
    for edits in edit_lists:
        apply_edits(dest, edits)
    return dest


def remove(dest: pathlib.Path) -> None:
    nm = dest / "node_modules"
    if nm.exists() and os.path.isjunction(nm):
        os.rmdir(nm)  # remove the junction itself, never the base install behind it
    shutil.rmtree(dest, ignore_errors=True)
