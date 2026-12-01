"""Stack-agnostic acceptance verifier for the reference app (see benchmark/apps/CONTRACT.md).

Starts the app from its bench.json, drives it with Playwright (Chromium, headless) and
checks the SQLite file directly. Prints one JSON line per check and a summary.

Usage:
  .venv\\Scripts\\python benchmark\\verify\\verify_app.py benchmark\\apps\\vanilla [--keep]
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import re
import shutil
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.request

from playwright.sync_api import Page, expect, sync_playwright

ROOT = pathlib.Path(__file__).parents[2]
PYTHON = str(ROOT / ".venv" / "Scripts" / "python.exe") if os.name == "nt" else sys.executable
MSG_TIMEOUT = 3000


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def subst(value: str, ctx: dict) -> str:
    for k, v in ctx.items():
        value = value.replace("{" + k + "}", str(v))
    return value


def resolve(cmd: list[str]) -> list[str]:
    exe = shutil.which(cmd[0]) or cmd[0]
    return [exe] + cmd[1:]


class AppProcess:
    def __init__(self, appdir: pathlib.Path, work: pathlib.Path):
        self.appdir, self.work = appdir, work
        self.manifest = json.loads((appdir / "bench.json").read_text(encoding="utf-8"))
        self.port = free_port()
        self.db = work / "app.db"
        self.ctx = {"python": PYTHON, "port": self.port, "db": self.db, "root": ROOT, "appdir": appdir, "work": work}
        self.proc = None
        self.log = open(work / "app.log", "w", encoding="utf-8")

    def env(self):
        env = dict(os.environ)
        env.update({k: subst(v, self.ctx) for k, v in self.manifest.get("env", {}).items()})
        env.setdefault("PYTHONUTF8", "1")
        return env

    def build(self):
        for cmd in self.manifest.get("build", []):
            cmd = resolve([subst(c, self.ctx) for c in cmd])
            r = subprocess.run(cmd, cwd=self.appdir, env=self.env(), stdout=self.log, stderr=subprocess.STDOUT, timeout=900)
            if r.returncode != 0:
                raise RuntimeError(f"build step failed: {' '.join(cmd)} (see {self.work / 'app.log'})")

    def start(self):
        cmd = resolve([subst(c, self.ctx) for c in self.manifest["start"]])
        self.proc = subprocess.Popen(cmd, cwd=self.appdir, env=self.env(), stdout=self.log, stderr=subprocess.STDOUT)
        deadline = time.time() + 60
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"app exited with code {self.proc.returncode} (see {self.work / 'app.log'})")
            try:
                with urllib.request.urlopen(self.url("/"), timeout=2) as r:
                    if r.status == 200:
                        return
            except Exception:
                time.sleep(0.5)
        raise RuntimeError("app did not answer GET / within 60 s")

    def url(self, path: str) -> str:
        return f"http://127.0.0.1:{self.port}{path}"

    def stop(self):
        if self.proc and self.proc.poll() is None:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.proc.pid)], capture_output=True)
            else:
                self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.log.close()

    def sql(self, query: str, args=()):
        con = sqlite3.connect(self.db)
        try:
            return con.execute(query, args).fetchall()
        finally:
            con.close()


# ---- UI helpers (only contract-level selectors) ---------------------------
def message(page: Page, text: str):
    expect(page.get_by_text(text, exact=False).first).to_be_visible(timeout=MSG_TIMEOUT)


def table_rows(page: Page, header: list[str]) -> list[list[str]]:
    """Rows of the first table whose header cells are exactly `header`."""
    for t in page.locator("table").all():
        heads = [h.strip() for h in t.locator("th").all_inner_texts()]
        if heads == header:
            rows = []
            for tr in t.locator("tbody tr").all():
                cells = [c.strip() for c in tr.locator("td").all_inner_texts()]
                if len(cells) == len(header):
                    rows.append(cells)
            return rows
    raise AssertionError(f"no table with header {header}")


def wait_rows(page: Page, header: list[str], n: int, timeout: float = 3.0) -> list[list[str]]:
    """Poll until the table with `header` has exactly n rows (apps may re-render asynchronously)."""
    deadline = time.time() + timeout
    rows: list = []
    while time.time() < deadline:
        try:
            rows = table_rows(page, header)
            if len(rows) == n:
                return rows
        except AssertionError:
            pass
        page.wait_for_timeout(100)
    return table_rows(page, header)


def num(text: str) -> float:
    m = re.search(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
    if not m:
        raise AssertionError(f"no number in {text!r}")
    return float(m.group(0))


def add_product(page: Page, app: AppProcess, name: str, price: float, stock: int):
    page.goto(app.url("/"))
    page.get_by_placeholder("new_name", exact=True).fill(name)
    page.get_by_placeholder("new_price", exact=True).fill(str(price))
    page.get_by_placeholder("new_stock", exact=True).fill(str(stock))
    page.get_by_role("button", name="Add", exact=True).click()


def add_to_cart(page: Page, product_id: int | None, qty: int):
    sel = page.locator("select").first
    sel.select_option(value=str(product_id) if product_id is not None else "")
    page.get_by_placeholder("pick_qty", exact=True).fill(str(qty))
    page.get_by_role("button", name="Add to cart", exact=True).click()


# ---- checks -------------------------------------------------------------------
def checks(page: Page, app: AppProcess):
    def c_navigation():
        for path, heading in (("/", "Inventory"), ("/sales", "New sale"), ("/report", "Sales")):
            page.goto(app.url(path))
            expect(page.locator("h1").first).to_have_text(heading)
            for link in ("Inventory", "Sales", "Report"):
                expect(page.get_by_role("link", name=link, exact=True).first).to_be_visible()
        assert table_rows(page, ["day", "total"]) == []

    def c_schema():
        cols = {t: [r[1] for r in app.sql(f"PRAGMA table_info({t})")] for t in ("products", "sales", "sale_items")}
        assert set(cols["products"]) >= {"id", "name", "price", "stock"}, cols
        assert set(cols["sales"]) >= {"id", "day", "total"}, cols
        assert set(cols["sale_items"]) >= {"id", "sale", "product", "qty", "price"}, cols

    def c_add_products():
        for name, price, stock in (("Yerba", 2500, 12), ("Mate", 8000, 3), ("Bombilla", 1500, 4)):
            add_product(page, app, name, price, stock)
            message(page, "Product added")
        expect(page.get_by_placeholder("new_name", exact=True)).to_have_value("")
        page.goto(app.url("/"))
        rows = table_rows(page, ["name", "price", "stock"])
        assert [r[0] for r in rows] == ["Bombilla", "Mate", "Yerba"], rows
        assert [num(r[1]) for r in rows] == [1500, 8000, 2500] and [num(r[2]) for r in rows] == [4, 3, 12], rows
        low = sorted(r[0] for r in table_rows(page, ["name", "stock"]))
        assert low == ["Bombilla", "Mate"], low
        db = app.sql("SELECT name, price, stock FROM products ORDER BY name")
        assert db == [("Bombilla", 1500.0, 4), ("Mate", 8000.0, 3), ("Yerba", 2500.0, 12)], db

    def c_duplicate_name():
        add_product(page, app, "Yerba", 1, 1)
        page.wait_for_timeout(800)
        n = app.sql("SELECT COUNT(*) FROM products WHERE name = 'Yerba'")[0][0]
        assert n == 1, n

    ids = {}

    def c_cart_rules():
        nonlocal ids
        ids = dict(app.sql("SELECT name, id FROM products"))
        page.goto(app.url("/sales"))
        expect(page.get_by_placeholder("pick_qty", exact=True)).to_have_value("1")
        add_to_cart(page, None, 1)
        message(page, "Pick a product")
        page.goto(app.url("/sales"))
        add_to_cart(page, ids["Mate"], 5)
        message(page, "Not enough stock")
        page.wait_for_timeout(300)
        assert table_rows(page, ["name", "qty", "price"]) == []
        page.get_by_role("button", name="Checkout", exact=True).click()
        message(page, "Cart is empty")

    def c_checkout():
        page.goto(app.url("/sales"))
        add_to_cart(page, ids["Yerba"], 2)
        wait_rows(page, ["name", "qty", "price"], 1)
        add_to_cart(page, ids["Bombilla"], 1)
        cart = wait_rows(page, ["name", "qty", "price"], 2)
        expect(page.get_by_text("Total:", exact=False).first).to_be_visible()
        assert [(r[0], num(r[1]), num(r[2])) for r in cart] == [("Yerba", 2, 2500), ("Bombilla", 1, 1500)], cart
        total_text = page.get_by_text("Total:", exact=False).first.inner_text()
        assert num(total_text.split("Total:")[1]) == 6500, total_text
        page.get_by_role("button", name="Checkout", exact=True).click()
        message(page, "Sale saved")
        assert wait_rows(page, ["name", "qty", "price"], 0) == []
        today = dt.date.today().isoformat()
        assert app.sql("SELECT day, total FROM sales") == [(today, 6500.0)]
        items = app.sql("SELECT p.name, i.qty, i.price FROM sale_items i JOIN products p ON p.id = i.product ORDER BY p.name")
        assert items == [("Bombilla", 1, 1500.0), ("Yerba", 2, 2500.0)], items
        stock = dict(app.sql("SELECT name, stock FROM products"))
        assert stock == {"Yerba": 10, "Mate": 3, "Bombilla": 3}, stock

    def c_report():
        page.goto(app.url("/report"))
        rows = table_rows(page, ["day", "total"])
        assert [(r[0], num(r[1])) for r in rows] == [(dt.date.today().isoformat(), 6500)], rows

    return [c_navigation, c_schema, c_add_products, c_duplicate_name, c_cart_rules, c_checkout, c_report]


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
            for check in checks(page, app):
                start = time.time()
                try:
                    check()
                    res = {"check": check.__name__[2:], "ok": True}
                except Exception as e:
                    res = {"check": check.__name__[2:], "ok": False,
                           "error": f"{type(e).__name__}: {str(e).splitlines()[0][:300] if str(e) else ''}",
                           "where": traceback.extract_tb(e.__traceback__)[-1].lineno}
                res["s"] = round(time.time() - start, 2)
                results.append(res)
                print(json.dumps(res), flush=True)
            browser.close()
    except Exception as e:
        results.append({"check": "startup", "ok": False, "error": str(e)})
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
