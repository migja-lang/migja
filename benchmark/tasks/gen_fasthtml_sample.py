"""Write the FastHTML seed and reference solutions for the 6-task sample (C01 C06 E01 E07 R01 U02).

Edits are search/replace blocks on app.py, the same protocol as the HTML/JS and React stacks.
Run once; the JSON files are the artifacts.
"""

import json
import pathlib

HERE = pathlib.Path(__file__).parent
MAIN = 'if __name__ == "__main__":'
NAV = 'A("Report", href="/report"))'
PRODUCTS = "price REAL, stock INTEGER DEFAULT 0);"
ITEMS = "product INTEGER REFERENCES products(id), qty INTEGER, price REAL);"
INSERT_ITEM = 'c.execute("INSERT INTO sale_items (sale, product, qty, price) VALUES (?, ?, ?, ?)", (sale, l["product"], l["qty"], l["price"]))'
UPDATE_STOCK = '            c.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (l["qty"], l["product"]))\n'


def e(old, new):
    return {"file": "app.py", "old": old, "new": new}


def before_main(code):
    return e(MAIN, code.strip("\n") + "\n\n\n" + MAIN)


SOL = {}

SOL["C01"] = [
    e(NAV, 'A("Report", href="/report"), " ", A("Suppliers", href="/suppliers"))'),
    e(ITEMS, ITEMS + "\n    CREATE TABLE IF NOT EXISTS suppliers (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, phone TEXT);"),
    before_main('''
def suppliers():
    with db() as c:
        rows = c.execute("SELECT * FROM suppliers ORDER BY name").fetchall()
    return page(H1("Suppliers"), grid(rows, ["name", "phone"]),
                Form(Input(name="name", placeholder="supplier_name"), Input(name="phone", placeholder="supplier_phone"),
                     Button("Add supplier"), **swap(hx_post="/suppliers")))


@rt("/suppliers")
def get():
    return suppliers()


@rt("/suppliers")
def post(name: str, phone: str):
    with db() as c:
        c.execute("INSERT INTO suppliers (name, phone) VALUES (?, ?)", (name, phone))
    return suppliers()
'''),
]

SOL["C06"] = [
    e(PRODUCTS, "price REAL, stock INTEGER DEFAULT 0, category INTEGER REFERENCES categories(id));\n"
                "    CREATE TABLE IF NOT EXISTS categories (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT UNIQUE);"),
    e(NAV, 'A("Report", href="/report"), " ", A("Categories", href="/categories"))'),
    e('products = c.execute("SELECT * FROM products ORDER BY name").fetchall()',
      'products = c.execute("SELECT p.*, coalesce(k.name, \'\') AS category_name FROM products p "\n'
      '                             "LEFT JOIN categories k ON k.id = p.category ORDER BY p.name").fetchall()\n'
      '        cats = c.execute("SELECT * FROM categories ORDER BY name").fetchall()'),
    e('H1("Inventory"), grid(products, ["name", "price", "stock"]),',
      'H1("Inventory"),\n'
      '        Table(Thead(Tr(Th("name"), Th("price"), Th("stock"), Th("category"))),\n'
      '              Tbody(*[Tr(Td(p["name"]), Td(num(p["price"])), Td(p["stock"]), Td(p["category_name"])) for p in products])),'),
    e('Input(name="stock", type="number", placeholder="new_stock"),',
      'Input(name="stock", type="number", placeholder="new_stock"),\n'
      '             Select(Option("", value=""), *[Option(k["name"], value=k["id"]) for k in cats], name="category"),'),
    e('def post(name: str, price: float, stock: int):\n    try:\n        with db() as c:\n'
      '            c.execute("INSERT INTO products (name, price, stock) VALUES (?, ?, ?)", (name, price, stock))',
      'def post(name: str, price: float, stock: int, category: str = ""):\n    try:\n        with db() as c:\n'
      '            c.execute("INSERT INTO products (name, price, stock, category) VALUES (?, ?, ?, ?)",\n'
      '                      (name, price, stock, category or None))'),
    before_main('''
def categories():
    with db() as c:
        rows = c.execute("SELECT * FROM categories ORDER BY name").fetchall()
    return page(H1("Categories"), grid(rows, ["name"]),
                Form(Input(name="name", placeholder="category_name"), Button("Add category"), **swap(hx_post="/categories")))


@rt("/categories")
def get():
    return categories()


@rt("/categories")
def post(name: str):
    with db() as c:
        c.execute("INSERT INTO categories (name) VALUES (?)", (name,))
    return categories()
'''),
]

SOL["E01"] = [
    e('    total = sum(l["qty"] * l["price"] for l in cart)\n    return page(',
      '    vip = session.get("vip", False)\n    return page('),
    e('Button("Add to cart", **swap(hx_post="/cart/add")),',
      'Button("Add to cart", **swap(hx_post="/cart/add")),\n'
      '             Label(Input(type="checkbox", name="vip", checked=vip, hx_post="/vip", hx_target="#total",\n'
      '                         hx_swap="outerHTML"), " VIP"),'),
    e('P(f"Total: {num(float(total))}"),', 'total_text(session),'),
    e('        total = sum(l["qty"] * l["price"] for l in cart)\n        sale =',
      '        total = cart_total(session)\n        sale ='),
    e("def sales(session, msg=None):", '''def cart_total(session):
    total = sum(l["qty"] * l["price"] for l in session.get("cart", []))
    return round(total * 0.9, 2) if session.get("vip") else total


def total_text(session):
    return P(f"Total: {num(float(cart_total(session)))}", id="total")


def sales(session, msg=None):'''),
    before_main('''
@rt("/vip")
def post(session, vip: str = ""):
    session["vip"] = bool(vip)
    return total_text(session)
'''),
]

SOL["E07"] = [
    e('    if qty > p["stock"]:\n        return sales(session, "Not enough stock")\n'
      '    session["cart"] = session.get("cart", []) + [dict(product=p["id"], name=p["name"], qty=qty, price=p["price"])]',
      '    cart = session.get("cart", [])\n'
      '    line = next((l for l in cart if l["product"] == p["id"]), None)\n'
      '    if qty + (line["qty"] if line else 0) > p["stock"]:\n        return sales(session, "Not enough stock")\n'
      '    if line:\n        line["qty"] += qty\n    else:\n'
      '        cart.append(dict(product=p["id"], name=p["name"], qty=qty, price=p["price"]))\n'
      '    session["cart"] = cart'),
]

SEED_R01 = [e(UPDATE_STOCK, "")]
SOL["R01"] = [e(INSERT_ITEM + "\n", INSERT_ITEM + "\n" + UPDATE_STOCK)]

SOL["U02"] = [
    e(PRODUCTS, "price REAL, stock INTEGER DEFAULT 0, featured INTEGER DEFAULT 0);"),
    e(ITEMS, "product INTEGER REFERENCES products(id), qty INTEGER, price REAL, commission REAL DEFAULT 0);"),
    e('H1("Inventory"), grid(products, ["name", "price", "stock"]),',
      'H1("Inventory"),\n'
      '        Table(Thead(Tr(Th("name"), Th("price"), Th("stock"), Th("featured"), Th(""))),\n'
      '              Tbody(*[Tr(Td(p["name"]), Td(num(p["price"])), Td(p["stock"]), Td("yes" if p["featured"] else ""),\n'
      '                         Td(Button("Destacar producto", **swap(hx_post=f"/feature/{p[\'id\']}")))) for p in products])),\n'
      '        P("Los productos destacados pagan un 5% de comision sobre la ganancia") if any(p["featured"] for p in products) else "",'),
    e(INSERT_ITEM,
      'c.execute("INSERT INTO sale_items (sale, product, qty, price, commission) VALUES (?, ?, ?, ?, "\n'
      '                      "(SELECT CASE WHEN featured THEN round(? * ? * 0.05, 2) ELSE 0 END FROM products WHERE id = ?))",\n'
      '                      (sale, l["product"], l["qty"], l["price"], l["qty"], l["price"], l["product"]))'),
    before_main('''
@rt("/feature/{pid}")
def post(pid: int):
    with db() as c:
        c.execute("UPDATE products SET featured = 1 WHERE id = ?", (pid,))
    return inventory("Producto destacado: se cobra un 5% de comision")
'''),
]

for kind, data in (("solutions", SOL), ("seeds", {"R01": SEED_R01})):
    d = HERE / kind / "fasthtml"
    d.mkdir(parents=True, exist_ok=True)
    for tid, edits in data.items():
        (d / f"{tid}.json").write_text(json.dumps(edits, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        print("wrote", kind, tid)
