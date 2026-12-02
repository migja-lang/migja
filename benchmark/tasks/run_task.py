"""Run evaluation tasks against a stack.

  run_task.py --stack vanilla --task C01                  # reference app (+ seed for repair tasks)
  run_task.py --stack vanilla --task C01 --solution       # + the reference solution
  run_task.py --stack vanilla --task C01 --edits my.json  # + any edit file (e.g. a model's output)
  run_task.py --stack react --all [--solution]            # every task; prints a summary table

A task passes when its base checks (minus the ones it changes on purpose) and its own checks
all pass. Base checks and task checks each run on a fresh database.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "verify"))
from playwright.sync_api import sync_playwright  # noqa: E402

from apply import EditError, load_edits, materialize, remove, seed_file, solution_file  # noqa: E402
from lib import AppProcess, base_checks, run_checks  # noqa: E402
from tasks import TASKS  # noqa: E402


def run_phase(appdir, checks_fn, skip, browser):
    work = pathlib.Path(tempfile.mkdtemp(prefix="migja-task-"))
    app = AppProcess(appdir, work)
    try:
        app.build()
        app.start()
        page = browser.new_page()
        checks = [c for c in checks_fn(page, app) if c.__name__.removeprefix("c_") not in skip]
        res = run_checks(page, checks)
        page.close()
        return res
    except Exception as e:
        return [{"check": "startup", "ok": False, "error": str(e)[:1500]}]
    finally:
        app.stop()
        shutil.rmtree(work, ignore_errors=True)


def run_one(stack, tid, with_solution, edits_path, browser, keep=False, unseeded=False):
    task = TASKS[tid]
    edit_lists = []
    seed = seed_file(stack, tid)
    if task.kind == "repair" and not unseeded:
        if not seed.exists():
            return {"task": tid, "stack": stack, "status": "no-seed", "passed": False, "results": []}
        edit_lists.append(load_edits(seed))
    if with_solution:
        sol = solution_file(stack, tid)
        if not sol.exists():
            return {"task": tid, "stack": stack, "status": "no-solution", "passed": False, "results": []}
        edit_lists.append(load_edits(sol))
    if edits_path:
        edit_lists.append(load_edits(edits_path))
    dest = pathlib.Path(tempfile.mkdtemp(prefix=f"migja-{stack}-{tid}-")) / "app"
    t0 = time.time()
    try:
        try:
            materialize(stack, dest, edit_lists)
        except EditError as e:
            return {"task": tid, "stack": stack, "status": "bad-edits", "passed": False, "error": str(e), "results": []}
        print(f"# {tid} on {stack}: base checks", flush=True)
        base = run_phase(dest, base_checks, task.skip_base, browser)
        print(f"# {tid} on {stack}: task checks", flush=True)
        own = run_phase(dest, task.checks, set(), browser) if task.checks else []
    finally:
        if not keep:
            remove(dest.parent)
    results = [dict(r, phase="base") for r in base] + [dict(r, phase="task") for r in own]
    passed = all(r["ok"] for r in results)
    return {"task": tid, "stack": stack, "status": "pass" if passed else "fail", "passed": passed,
            "seconds": round(time.time() - t0, 1), "results": results}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stack", required=True, choices=["migja", "vanilla", "react", "fasthtml"])
    ap.add_argument("--task", action="append")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--solution", action="store_true", help="apply the reference solution")
    ap.add_argument("--edits", help="extra edit file to apply")
    ap.add_argument("--json", help="write all results to this file")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--unseeded", action="store_true", help="run repair tasks on the reference app without the bug")
    args = ap.parse_args()
    ids = list(TASKS) if args.all else (args.task or [])
    if not ids:
        ap.error("give --task ID or --all")
    out = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for tid in ids:
            r = run_one(args.stack, tid, args.solution, args.edits, browser, args.keep, args.unseeded)
            failed = [f"{x['phase']}:{x['check']}" for x in r["results"] if not x["ok"]]
            print(json.dumps({"task": tid, "status": r["status"], "failed": failed, "error": r.get("error", "")},
                             ensure_ascii=False), flush=True)
            out.append(r)
        browser.close()
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"stack": args.stack, "solution": args.solution,
                      "pass": sum(r["passed"] for r in out), "total": len(out)}))
    return 0 if all(r["passed"] for r in out) else 1


if __name__ == "__main__":
    sys.exit(main())
