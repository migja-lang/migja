"""Stack-agnostic acceptance verifier for the reference app (see benchmark/apps/CONTRACT.md).

Usage:
  .venv\\Scripts\\python benchmark\\verify\\verify_app.py benchmark\\apps\\vanilla [--keep] [--json OUT]
"""

from __future__ import annotations

import argparse
import json
import pathlib
import shutil
import sys
import tempfile
import time

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from playwright.sync_api import sync_playwright  # noqa: E402

from lib import AppProcess, base_checks, run_checks  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("appdir")
    ap.add_argument("--keep", action="store_true", help="keep the temporary work directory")
    ap.add_argument("--json", help="write the summary to this file")
    args = ap.parse_args()
    appdir = pathlib.Path(args.appdir).resolve()
    work = pathlib.Path(tempfile.mkdtemp(prefix="migja-verify-"))
    app = AppProcess(appdir, work)
    results, t0 = [], time.time()
    try:
        app.build()
        app.start()
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page()
            results = run_checks(page, base_checks(page, app))
            browser.close()
    except Exception as e:
        results.append({"check": "startup", "ok": False, "error": str(e)[:1500]})
        print(json.dumps(results[-1]), flush=True)
    finally:
        app.stop()
        if not args.keep:
            shutil.rmtree(work, ignore_errors=True)
    passed = sum(r["ok"] for r in results)
    summary = {"app": appdir.name, "passed": passed, "total": len(results), "seconds": round(time.time() - t0, 1),
               "results": results}
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}))
    if args.json:
        pathlib.Path(args.json).write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
