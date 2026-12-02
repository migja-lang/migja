"""Inventory + Sales reference app: FastAPI + SQLite (stdlib) + vanilla HTML/JS.

Serves three server-rendered HTML screens and a small JSON API. All state lives
in the SQLite file named by DB_PATH; the schema is created on first start.
Pages are rendered with their data already in the HTML so the UI is correct at
load time; app.js only drives the interactive actions (add, cart, checkout).
Binds to 127.0.0.1 only. Run: python server.py  (reads PORT, DB_PATH from env).
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import pathlib
import sqlite3

from fastapi import FastAPI
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel

DB_PATH = os.environ.get("DB_PATH", "app.db")
STATIC = pathlib.Path(__file__).parent / "static"

app = FastAPI()


def connect() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init_db() -> None:
    with connect() as con:
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                name  TEXT UNIQUE,
                price REAL,
                stock INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS sales (
                id    INTEGER PRIMARY KEY AUTOINCREMENT,
                day   TEXT,
                total REAL
            );
            CREATE TABLE IF NOT EXISTS sale_items (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                sale    INTEGER REFERENCES sales(id),
                product INTEGER REFERENCES products(id),
                qty     INTEGER,
                price   REAL
            );
            """
        )


init_db()


def fmt(x: float) -> str:
    """Render a number without a trailing .0, with no separators or currency."""
    f = float(x)
    return str(int(f)) if f == int(f) else str(f)


NAV = (
    '<nav><a href="/">Inventory</a> <a href="/sales">Sales</a> '
    '<a href="/report">Report</a></nav>'
)


def shell(title: str, body: str) -> HTMLResponse:
    doc = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{title}</title></head><body>"
        f"{body}"
        '<script src="/app.js"></script></body></html>'
    )
    return HTMLResponse(doc)


# ---- Pages (server-rendered) ---------------------------------------------
@app.get("/")
def page_inventory():
    with connect() as con:
        products = con.execute(
            "SELECT name, price, stock FROM products ORDER BY name"
        ).fetchall()
    prod_rows = "".join(
        f"<tr><td>{html.escape(n)}</td><td>{fmt(p)}</td><td>{s}</td></tr>"
        for n, p, s in products
    )
    low_rows = "".join(
        f"<tr><td>{html.escape(n)}</td><td>{s}</td></tr>"
        for n, p, s in products
        if s < 5
    )
    body = f"""
      <h1>Inventory</h1>{NAV}
      <div id="msg"></div>
      <table id="products"><thead><tr><th>name</th><th>price</th><th>stock</th></tr></thead>
        <tbody>{prod_rows}</tbody></table>
      <h2>Low stock</h2>
      <table id="low"><thead><tr><th>name</th><th>stock</th></tr></thead>
        <tbody>{low_rows}</tbody></table>
      <div>
        <input placeholder="new_name" type="text">
        <input placeholder="new_price" type="number">
        <input placeholder="new_stock" type="number">
        <button onclick="addProduct()">Add</button>
      </div>
    """
    return shell("Inventory", body)


@app.get("/sales")
def page_sales():
    with connect() as con:
        products = con.execute(
            "SELECT id, name, price, stock FROM products ORDER BY name"
        ).fetchall()
    options = '<option value=""></option>' + "".join(
        f'<option value="{pid}">{html.escape(n)}</option>' for pid, n, p, s in products
    )
    data = {str(pid): {"name": n, "price": p, "stock": s} for pid, n, p, s in products}
    body = f"""
      <h1>New sale</h1>{NAV}
      <div id="msg"></div>
      <div>
        <select id="product">{options}</select>
        <input placeholder="pick_qty" type="number" value="1">
        <button onclick="addToCart()">Add to cart</button>
      </div>
      <table id="cart"><thead><tr><th>name</th><th>qty</th><th>price</th></tr></thead>
        <tbody></tbody></table>
      <div id="total">Total: 0</div>
      <button onclick="checkout()">Checkout</button>
      <script>window.PRODUCTS = {json.dumps(data)};</script>
    """
    return shell("New sale", body)


@app.get("/report")
def page_report():
    with connect() as con:
        sales = con.execute(
            "SELECT day, total FROM sales ORDER BY day DESC, id DESC"
        ).fetchall()
    rows = "".join(
        f"<tr><td>{html.escape(d)}</td><td>{fmt(t)}</td></tr>" for d, t in sales
    )
    body = f"""
      <h1>Sales</h1>{NAV}
      <table id="report"><thead><tr><th>day</th><th>total</th></tr></thead>
        <tbody>{rows}</tbody></table>
    """
    return shell("Sales", body)


@app.get("/app.js")
def app_js():
    return FileResponse(STATIC / "app.js", media_type="application/javascript")


# ---- API -----------------------------------------------------------------
class NewProduct(BaseModel):
    name: str
    price: float
    stock: int


class CartLine(BaseModel):
    product: int
    qty: int


class NewSale(BaseModel):
    items: list[CartLine]


@app.get("/api/products")
def list_products():
    with connect() as con:
        rows = con.execute(
            "SELECT id, name, price, stock FROM products ORDER BY name"
        ).fetchall()
    return [{"id": r[0], "name": r[1], "price": r[2], "stock": r[3]} for r in rows]


@app.post("/api/products")
def add_product(p: NewProduct):
    name = p.name.strip()
    if not name:
        return JSONResponse({"ok": False, "error": "empty name"}, status_code=400)
    with connect() as con:
        cur = con.execute(
            "INSERT OR IGNORE INTO products (name, price, stock) VALUES (?, ?, ?)",
            (name, float(p.price), int(p.stock)),
        )
        con.commit()
        if cur.rowcount == 0:
            return JSONResponse({"ok": False, "error": "duplicate"}, status_code=409)
    return {"ok": True}


@app.post("/api/sales")
def create_sale(sale: NewSale):
    if not sale.items:
        return JSONResponse({"ok": False, "error": "empty cart"}, status_code=400)
    con = connect()
    try:
        con.execute("BEGIN")
        total = 0.0
        resolved = []
        for line in sale.items:
            row = con.execute(
                "SELECT price, stock FROM products WHERE id = ?", (line.product,)
            ).fetchone()
            if row is None:
                con.rollback()
                return JSONResponse({"ok": False, "error": "unknown product"}, status_code=400)
            price, stock = row[0], row[1]
            if line.qty > stock:
                con.rollback()
                return JSONResponse({"ok": False, "error": "not enough stock"}, status_code=400)
            total += line.qty * price
            resolved.append((line.product, line.qty, price))
        day = dt.date.today().isoformat()
        cur = con.execute("INSERT INTO sales (day, total) VALUES (?, ?)", (day, total))
        sale_id = cur.lastrowid
        for product, qty, price in resolved:
            con.execute(
                "INSERT INTO sale_items (sale, product, qty, price) VALUES (?, ?, ?, ?)",
                (sale_id, product, qty, price),
            )
            con.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?", (qty, product)
            )
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
    return {"ok": True, "total": total}


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", "8000"))
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning")
