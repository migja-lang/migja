import datetime
import os
import sqlite3

from fasthtml.common import *

DB = os.environ.get("DB_PATH", "app.db")
app, rt = fast_app(pico=False, title="Inventory")


def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys = ON")
    return c


with db() as c:
    c.executescript("""
    CREATE TABLE IF NOT EXISTS products (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE, price REAL, stock INTEGER DEFAULT 0);
    CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT, total REAL);
    CREATE TABLE IF NOT EXISTS sale_items (id INTEGER PRIMARY KEY AUTOINCREMENT, sale INTEGER REFERENCES sales(id),
        product INTEGER REFERENCES products(id), qty INTEGER, price REAL);
    """)


def num(x):
    return f"{x:.2f}".rstrip("0").rstrip(".") if isinstance(x, float) else x


def grid(rows, cols):
    return Table(Thead(Tr(*[Th(c) for c in cols])), Tbody(*[Tr(*[Td(num(r[c])) for c in cols]) for r in rows]))


def page(*body, msg=None):
    nav = Nav(A("Inventory", href="/"), " ", A("Sales", href="/sales"), " ", A("Report", href="/report"))
    return Div(nav, *body, P(msg) if msg else "", id="app")


def swap(**kw):
    # One request at a time: the cart lives in the session cookie, so overlapping requests
    # would overwrite each other's cookie.
    return dict(hx_target="#app", hx_swap="outerHTML", hx_sync="body:queue all", **kw)


def inventory(msg=None):
    with db() as c:
        products = c.execute("SELECT * FROM products ORDER BY name").fetchall()
        low = c.execute("SELECT * FROM products WHERE stock < 5 ORDER BY name").fetchall()
    return page(
        H1("Inventory"), grid(products, ["name", "price", "stock"]),
        H2("Low stock"), grid(low, ["name", "stock"]),
        Form(Input(name="name", placeholder="new_name"),
             Input(name="price", type="number", step="any", placeholder="new_price"),
             Input(name="stock", type="number", placeholder="new_stock"),
             Button("Add"), **swap(hx_post="/add")),
        msg=msg)


def sales(session, msg=None):
    cart = session.get("cart", [])
    with db() as c:
        products = c.execute("SELECT id, name FROM products ORDER BY name").fetchall()
    total = sum(l["qty"] * l["price"] for l in cart)
    return page(
        H1("New sale"),
        Form(Select(Option("", value=""), *[Option(p["name"], value=p["id"]) for p in products], name="product"),
             Input(name="qty", type="number", value="1", placeholder="pick_qty"),
             Button("Add to cart", **swap(hx_post="/cart/add")),
             grid(cart, ["name", "qty", "price"]),
             P(f"Total: {num(float(total))}"),
             Button("Checkout", **swap(hx_post="/checkout"))),
        msg=msg)


@rt("/")
def get():
    return inventory()


@rt("/add")
def post(name: str, price: float, stock: int):
    try:
        with db() as c:
            c.execute("INSERT INTO products (name, price, stock) VALUES (?, ?, ?)", (name, price, stock))
    except sqlite3.IntegrityError:
        return inventory("Name already exists")
    return inventory("Product added")


@rt("/sales")
def get(session):
    return sales(session)


@rt("/cart/add")
def post(session, product: str = "", qty: int = 1):
    with db() as c:
        p = c.execute("SELECT * FROM products WHERE id = ?", (product,)).fetchone() if product else None
    if p is None:
        return sales(session, "Pick a product")
    if qty > p["stock"]:
        return sales(session, "Not enough stock")
    session["cart"] = session.get("cart", []) + [dict(product=p["id"], name=p["name"], qty=qty, price=p["price"])]
    return sales(session)


@rt("/checkout")
def post(session):
    cart = session.get("cart", [])
    if not cart:
        return sales(session, "Cart is empty")
    with db() as c:
        total = sum(l["qty"] * l["price"] for l in cart)
        sale = c.execute("INSERT INTO sales (day, total) VALUES (?, ?)", (datetime.date.today().isoformat(), total)).lastrowid
        for l in cart:
            c.execute("INSERT INTO sale_items (sale, product, qty, price) VALUES (?, ?, ?, ?)", (sale, l["product"], l["qty"], l["price"]))
            c.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (l["qty"], l["product"]))
    session["cart"] = []
    return sales(session, "Sale saved")


@rt("/report")
def get():
    with db() as c:
        rows = c.execute("SELECT day, total FROM sales ORDER BY day DESC, id DESC").fetchall()
    return page(H1("Sales"), grid(rows, ["day", "total"]))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", 5001)))
