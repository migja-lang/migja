"""Shared pieces of the stack-agnostic verifier: start an app, drive it with Playwright,
read its SQLite file. Only selectors that the contract (benchmark/apps/CONTRACT.md) or
the task request fix are used: visible texts, placeholders, table header cells, links.
"""

from __future__ import annotations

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
import time
import traceback
import urllib.request

from playwright.sync_api import Page, expect

ROOT = pathlib.Path(__file__).parents[2]
PYTHON = str(ROOT / ".venv" / "Scripts" / "python.exe") if os.name == "nt" else sys.executable
MSG_TIMEOUT = 3000


def today() -> str:
    return dt.date.today().isoformat()


def days_ago(n: int) -> str:
    return (dt.date.today() - dt.timedelta(days=n)).isoformat()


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
        self.appdir, self.work = pathlib.Path(appdir), pathlib.Path(work)
        self.manifest = json.loads((self.appdir / "bench.json").read_text(encoding="utf-8"))
        self.port = free_port()
        self.db = self.work / "app.db"
        self.ctx = {"python": PYTHON, "port": self.port, "db": self.db, "root": ROOT, "appdir": self.appdir, "work": self.work}
        self.proc = None
        self.log = open(self.work / "app.log", "w", encoding="utf-8")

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
                raise RuntimeError(f"build step failed: {' '.join(cmd)}\n{self.log_tail()}")

    def start(self):
        cmd = resolve([subst(c, self.ctx) for c in self.manifest["start"]])
        self.proc = subprocess.Popen(cmd, cwd=self.appdir, env=self.env(), stdout=self.log, stderr=subprocess.STDOUT)
        deadline = time.time() + 60
        while time.time() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"app exited with code {self.proc.returncode}\n{self.log_tail()}")
            try:
                with urllib.request.urlopen(self.url("/"), timeout=2) as r:
                    if r.status == 200:
                        return
            except Exception:
                time.sleep(0.5)
        raise RuntimeError("app did not answer GET / within 60 s")

    def log_tail(self, n=1500) -> str:
        self.log.flush()
        try:
            return (self.work / "app.log").read_text(encoding="utf-8", errors="replace")[-n:]
        except OSError:
            return ""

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
        con = sqlite3.connect(self.db, timeout=10)
        try:
            cur = con.execute(query, args)
            con.commit()
            return cur.fetchall()
        finally:
            con.close()

    def columns(self, table: str) -> list[str]:
        return [r[1] for r in self.sql(f"PRAGMA table_info({table})")]


# ---- UI helpers -----------------------------------------------------------
def message(page: Page, text: str):
    expect(page.get_by_text(text, exact=False).first).to_be_visible(timeout=MSG_TIMEOUT)


def no_message(page: Page, text: str, wait_ms: int = 800):
    page.wait_for_timeout(wait_ms)
    loc = page.get_by_text(text, exact=False)
    assert not any(loc.nth(i).is_visible() for i in range(loc.count())), f"unexpected message {text!r}"


def _norm(s: str) -> str:
    return s.strip().lower()


def find_table(page: Page, header: list[str]):
    """The first table whose header cells include every name in `header` (case-insensitive).
    Returns (table locator, column indexes)."""
    want = [_norm(h) for h in header]
    for t in page.locator("table").all():
        heads = [_norm(h) for h in t.locator("th").all_inner_texts()]
        if all(w in heads for w in want):
            return t, [heads.index(w) for w in want]
    return None, None


def table_rows(page: Page, header: list[str], timeout: float = 2.0) -> list[list[str]]:
    # Pages that fetch their data after load (e.g. React) may render the table a moment later.
    t, idx = find_table(page, header)
    deadline = time.time() + timeout
    while t is None and time.time() < deadline:
        page.wait_for_timeout(100)
        t, idx = find_table(page, header)
    if t is None:
        heads = [[h.strip() for h in tb.locator("th").all_inner_texts()] for tb in page.locator("table").all()]
        raise AssertionError(f"no table with columns {header}; tables on page: {heads}")
    rows = []
    for tr in t.locator("tbody tr").all():
        cells = [c.strip() for c in tr.locator("td").all_inner_texts()]
        if len(cells) > max(idx):
            rows.append([cells[i] for i in idx])
    return rows


def wait_rows(page: Page, header: list[str], n: int, timeout: float = 3.0) -> list[list[str]]:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            rows = table_rows(page, header)
            if len(rows) == n:
                return rows
        except AssertionError:
            pass
        page.wait_for_timeout(100)
    return table_rows(page, header)


def row_with(page: Page, header: list[str], first_cell: str):
    """The <tr> locator of the row whose first requested column equals `first_cell`."""
    t, idx = find_table(page, header)
    if t is None:
        raise AssertionError(f"no table with columns {header}")
    for tr in t.locator("tbody tr").all():
        cells = [c.strip() for c in tr.locator("td").all_inner_texts()]
        if len(cells) > idx[0] and cells[idx[0]] == first_cell:
            return tr
    raise AssertionError(f"no row {first_cell!r} in table {header}")


def num(text: str) -> float:
    m = re.search(r"-?\d+(?:\.\d+)?", text.replace(",", ""))
    if not m:
        raise AssertionError(f"no number in {text!r}")
    return float(m.group(0))


def text_number(page: Page, label: str) -> float:
    """The number right after `label` in the first visible element containing it, e.g. 'Total:'."""
    deadline = time.time() + 3
    last = ""
    while time.time() < deadline:
        loc = page.get_by_text(label, exact=False)
        for i in range(loc.count()):
            el = loc.nth(i)
            if el.is_visible():
                last = el.inner_text()
                after = last.split(label, 1)[1] if label in last else last
                try:
                    return num(after)
                except AssertionError:
                    pass
        page.wait_for_timeout(100)
    raise AssertionError(f"no number after {label!r} (last text {last!r})")


_TOTAL = re.compile(r"(?<![a-z])total\s*:?\s*\$?\s*(-?[\d.,]+)", re.I)


def total_number(page: Page, timeout: float = 3.0, expect_value: float | None = None) -> float:
    """The number after the word 'Total' on the page, ignoring 'Subtotal'. If expect_value is given,
    polls until that value shows up (the page may re-render asynchronously)."""
    deadline = time.time() + timeout
    found = None
    while time.time() < deadline:
        m = _TOTAL.findall(page.inner_text("body"))
        if m:
            found = float(m[-1].replace(",", "").rstrip("."))
            if expect_value is None or close(found, expect_value):
                return found
        page.wait_for_timeout(100)
    if found is None:
        raise AssertionError("no 'Total' number on the page")
    return found


def button(page: Page, name: str):
    return page.get_by_role("button", name=name, exact=False).first


def click(page: Page, name: str):
    button(page, name).click()


def fill(page: Page, placeholder: str, value):
    page.get_by_placeholder(placeholder, exact=True).fill(str(value))


def select_by_values(page: Page, numeric: bool, timeout: float = 2.0):
    """The <select> whose non-empty option values are all numeric (product pickers) or not.
    Waits briefly, since options may be filled in after the page loads."""
    deadline = time.time() + timeout
    while True:
        for s in page.locator("select").all():
            vals = [v for v in s.locator("option").evaluate_all("os => os.map(o => o.value)") if v != ""]
            if vals and all(v.isdigit() for v in vals) == numeric:
                return s
        if time.time() > deadline:
            raise AssertionError("no matching <select> on the page")
        page.wait_for_timeout(100)


def product_select(page: Page):
    return select_by_values(page, numeric=True)


def choose_option(select, label: str):
    select.select_option(label=label)


def assert_eq(actual, expected, what=""):
    assert actual == expected, f"{what}: expected {expected!r}, got {actual!r}"


def close(a: float, b: float, tol=0.01) -> bool:
    return abs(a - b) <= tol


# ---- seeding (through the contract's database tables) --------------------
def seed_products(app: AppProcess, rows):
    for name, price, stock in rows:
        app.sql("INSERT INTO products (name, price, stock) VALUES (?, ?, ?)", (name, float(price), int(stock)))
    return dict(app.sql("SELECT name, id FROM products"))


def seed_sale(app: AppProcess, day: str, lines):
    """lines: [(product_id, qty, unit_price)]"""
    total = sum(q * p for _, q, p in lines)
    app.sql("INSERT INTO sales (day, total) VALUES (?, ?)", (day, float(total)))
    sid = app.sql("SELECT MAX(id) FROM sales")[0][0]
    for pid, q, p in lines:
        app.sql("INSERT INTO sale_items (sale, product, qty, price) VALUES (?, ?, ?, ?)", (sid, pid, q, float(p)))
    return sid


# ---- base app actions -------------------------------------------------------
def add_product(page: Page, app: AppProcess, name: str, price, stock):
    page.goto(app.url("/"))
    fill(page, "new_name", name)
    fill(page, "new_price", price)
    fill(page, "new_stock", stock)
    page.get_by_role("button", name="Add", exact=True).click()


def add_to_cart(page: Page, product_id: int | None, qty: int):
    product_select(page).select_option(value=str(product_id) if product_id is not None else "")
    fill(page, "pick_qty", qty)
    page.get_by_role("button", name="Add to cart", exact=True).click()


def sell(page: Page, app: AppProcess, lines, checkout=True):
    """lines: [(product_id, qty)]; adds them to the cart and optionally checks out."""
    page.goto(app.url("/sales"))
    for i, (pid, q) in enumerate(lines, 1):
        add_to_cart(page, pid, q)
        wait_rows(page, ["name", "qty"], i)
    if checkout:
        page.get_by_role("button", name="Checkout", exact=True).click()
        message(page, "Sale saved")


# ---- base checks (the contract's acceptance test) -----------------------------
def base_checks(page: Page, app: AppProcess):
    def c_navigation():
        for path, heading in (("/", "Inventory"), ("/sales", "New sale"), ("/report", "Sales")):
            page.goto(app.url(path))
            expect(page.locator("h1").first).to_have_text(heading)
            for link in ("Inventory", "Sales", "Report"):
                expect(page.get_by_role("link", name=link, exact=True).first).to_be_visible()
        assert table_rows(page, ["day", "total"]) == []

    def c_schema():
        cols = {t: app.columns(t) for t in ("products", "sales", "sale_items")}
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
        # the low-stock table is the one without a price column
        for t in page.locator("table").all():
            heads = [_norm(h) for h in t.locator("th").all_inner_texts()]
            if "name" in heads and "stock" in heads and "price" not in heads:
                names = sorted(c.strip() for c in t.locator(f"tbody tr td:nth-child({heads.index('name') + 1})").all_inner_texts())
                assert names == ["Bombilla", "Mate"], names
                break
        else:
            raise AssertionError("no low-stock table (columns name, stock without price)")
        db = app.sql("SELECT name, price, stock FROM products ORDER BY name")
        assert db == [("Bombilla", 1500.0, 4), ("Mate", 8000.0, 3), ("Yerba", 2500.0, 12)], db

    def c_duplicate_name():
        add_product(page, app, "Yerba", 1, 1)
        page.wait_for_timeout(800)
        n = app.sql("SELECT COUNT(*) FROM products WHERE name = 'Yerba'")[0][0]
        assert n == 1, n

    ids = {}

    def c_cart_rules():
        ids.update(app.sql("SELECT name, id FROM products"))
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
        assert app.sql("SELECT COUNT(*) FROM sales")[0][0] == 0, "an empty checkout created a sale"

    def c_checkout():
        page.goto(app.url("/sales"))
        add_to_cart(page, ids["Yerba"], 2)
        wait_rows(page, ["name", "qty", "price"], 1)
        add_to_cart(page, ids["Bombilla"], 1)
        cart = wait_rows(page, ["name", "qty", "price"], 2)
        assert [(r[0], num(r[1]), num(r[2])) for r in cart] == [("Yerba", 2, 2500), ("Bombilla", 1, 1500)], cart
        assert total_number(page, expect_value=6500) == 6500
        page.get_by_role("button", name="Checkout", exact=True).click()
        message(page, "Sale saved")
        assert wait_rows(page, ["name", "qty", "price"], 0) == []
        assert app.sql("SELECT day, total FROM sales") == [(today(), 6500.0)]
        items = app.sql("SELECT p.name, i.qty, i.price FROM sale_items i JOIN products p ON p.id = i.product ORDER BY p.name")
        assert items == [("Bombilla", 1, 1500.0), ("Yerba", 2, 2500.0)], items
        stock = dict(app.sql("SELECT name, stock FROM products"))
        assert stock == {"Yerba": 10, "Mate": 3, "Bombilla": 3}, stock

    def c_report():
        page.goto(app.url("/report"))
        rows = table_rows(page, ["day", "total"])
        assert [(r[0], num(r[1])) for r in rows] == [(today(), 6500)], rows

    return [c_navigation, c_schema, c_add_products, c_duplicate_name, c_cart_rules, c_checkout, c_report]


def run_checks(page: Page, checks, prefix=""):
    results = []
    for check in checks:
        start = time.time()
        name = prefix + check.__name__.removeprefix("c_").removeprefix("t_")
        try:
            check()
            res = {"check": name, "ok": True}
        except Exception as e:
            msg = str(e).splitlines()[0][:300] if str(e) else ""
            res = {"check": name, "ok": False, "error": f"{type(e).__name__}: {msg}",
                   "where": traceback.extract_tb(e.__traceback__)[-1].lineno}
        res["s"] = round(time.time() - start, 2)
        results.append(res)
        print(json.dumps(res, ensure_ascii=False), flush=True)
    return results
