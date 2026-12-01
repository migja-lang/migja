"""FastAPI backend for the Inventory + Sales reference app.

Serves the built React frontend (dist/) and a small JSON API backed by SQLite
(standard-library sqlite3 only). Binds to 127.0.0.1 only.
"""

import datetime
import os
import sqlite3
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

DB_PATH = os.environ.get("DB_PATH", "app.db")
PORT = int(os.environ.get("PORT", "8000"))
DIST = Path(__file__).parent / "dist"

app = FastAPI()


def get_con():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    con = get_con()
    con.executescript(
        """
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE,
            price REAL,
            stock INTEGER DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT,
            total REAL
        );
        CREATE TABLE IF NOT EXISTS sale_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale INTEGER,
            product INTEGER,
            qty INTEGER,
            price REAL
        );
        """
    )
    con.commit()
    con.close()


@app.get("/api/products")
def list_products():
    con = get_con()
    rows = con.execute(
        "SELECT id, name, price, stock FROM products ORDER BY name"
    ).fetchall()
    con.close()
    return [dict(r) for r in rows]


@app.post("/api/products")
async def add_product(req: Request):
    data = await req.json()
    name = data["name"]
    price = float(data["price"])
    stock = int(data["stock"])
    con = get_con()
    cur = con.execute(
        "INSERT OR IGNORE INTO products (name, price, stock) VALUES (?, ?, ?)",
        (name, price, stock),
    )
    con.commit()
    added = cur.rowcount > 0
    con.close()
    return {"added": added}


@app.get("/api/sales")
def list_sales():
    con = get_con()
    rows = con.execute("SELECT day, total FROM sales ORDER BY day DESC").fetchall()
    con.close()
    return [dict(r) for r in rows]


@app.post("/api/checkout")
async def checkout(req: Request):
    data = await req.json()
    items = data.get("items", [])
    con = get_con()
    try:
        total = sum(it["qty"] * it["price"] for it in items)
        day = datetime.date.today().isoformat()
        cur = con.execute(
            "INSERT INTO sales (day, total) VALUES (?, ?)", (day, total)
        )
        sale_id = cur.lastrowid
        for it in items:
            con.execute(
                "INSERT INTO sale_items (sale, product, qty, price) VALUES (?, ?, ?, ?)",
                (sale_id, it["product"], it["qty"], it["price"]),
            )
            con.execute(
                "UPDATE products SET stock = stock - ? WHERE id = ?",
                (it["qty"], it["product"]),
            )
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()
    return {"ok": True}


# Serve built frontend assets.
if (DIST / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")


@app.get("/")
@app.get("/sales")
@app.get("/report")
def spa():
    return FileResponse(DIST / "index.html")


init_db()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=PORT)
