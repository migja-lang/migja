"""The Phase 0 evaluation suite: 39 hand-reviewed tasks (benchmark/tasks/DRAFT.md).

Each task has the exact request the model receives, its kind, the base checks it may skip
(because the task changes that behavior on purpose) and its own checks. Task checks run on
a fresh database; the base checks run on another fresh database to catch regressions.

Do not use these tasks, their checks or their reference solutions as training data.
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "verify"))
from playwright.sync_api import expect  # noqa: E402

from lib import (add_product, add_to_cart, assert_eq, click, close, days_ago, fill, find_table,  # noqa: E402,F401
                 message, no_message, num, product_select, row_with, seed_products, seed_sale, select_by_values,
                 sell, table_rows, text_number, today, total_number, wait_rows)


@dataclass
class Task:
    id: str
    kind: str  # create | evolve | repair | user
    request: str
    checks: object = None  # fn(page, app) -> list of check callables
    skip_base: set = field(default_factory=set)
    bug: str = ""  # repair tasks: the bug seeded into the reference app


TASKS: dict[str, Task] = {}


def task(id, kind, request, skip_base=(), bug=""):
    def deco(fn):
        TASKS[id] = Task(id, kind, request, fn, set(skip_base), bug)
        return fn
    return deco


def nav_to(page, app, link_text, path):
    page.goto(app.url("/"))
    expect(page.get_by_role("link", name=link_text, exact=True).first).to_be_visible()
    page.get_by_role("link", name=link_text, exact=True).first.click()
    page.wait_for_url(re.compile(re.escape(path) + r"$"))
    # Client-side routers change the URL before the new screen has fetched its data.
    page.wait_for_load_state("networkidle")


def press_tab(page, placeholder):
    page.get_by_placeholder(placeholder, exact=True).press("Tab")


def low_stock_names(page):
    for t in page.locator("table").all():
        heads = [h.strip().lower() for h in t.locator("th").all_inner_texts()]
        if "name" in heads and "stock" in heads and "price" not in heads:
            col = heads.index("name") + 1
            return sorted(c.strip() for c in t.locator(f"tbody tr td:nth-child({col})").all_inner_texts()
                          if c.strip() and c.strip().lower() != "empty")
    raise AssertionError("no low-stock table (columns name, stock without price)")


def wait_low(page, expected, timeout=3.0):
    import time
    deadline = time.time() + timeout
    got = None
    while time.time() < deadline:
        got = low_stock_names(page)
        if got == expected:
            return got
        page.wait_for_timeout(100)
    return got


# ============================== create ======================================
@task("C01", "create", 'Agregá una pantalla de proveedores en `/suppliers` con un link "Suppliers" en el menú. Cada proveedor tiene nombre y teléfono; se cargan con inputs `supplier_name` y `supplier_phone` y un botón "Add supplier", y se listan en una tabla con columnas `name` y `phone`.')
def c01(page, app):
    def t_add_and_list():
        nav_to(page, app, "Suppliers", "/suppliers")
        for name, phone in (("Distribuidora Cuyo", "264-555-1111"), ("Yerbatera Norte", "264-555-2222")):
            fill(page, "supplier_name", name)
            fill(page, "supplier_phone", phone)
            click(page, "Add supplier")
            page.wait_for_timeout(300)
        rows = wait_rows(page, ["name", "phone"], 2)
        assert_eq(sorted(map(tuple, rows)), [("Distribuidora Cuyo", "264-555-1111"), ("Yerbatera Norte", "264-555-2222")], "suppliers")

    def t_persists():
        page.goto(app.url("/suppliers"))
        assert_eq(len(table_rows(page, ["name", "phone"])), 2, "suppliers after reload")
    return [t_add_and_list, t_persists]


@task("C02", "create", 'Agregá una pantalla `/customers` (link "Customers") para cargar clientes con nombre y email (inputs `customer_name`, `customer_email`, botón "Add customer") y listarlos ordenados por nombre (columnas `name`, `email`).')
def c02(page, app):
    def t_sorted():
        nav_to(page, app, "Customers", "/customers")
        for name, email in (("Zoe", "zoe@mail.com"), ("Ana", "ana@mail.com")):
            fill(page, "customer_name", name)
            fill(page, "customer_email", email)
            click(page, "Add customer")
            page.wait_for_timeout(300)
        rows = wait_rows(page, ["name", "email"], 2)
        assert_eq([r[0] for r in rows], ["Ana", "Zoe"], "order")

    def t_email_required():
        page.goto(app.url("/customers"))
        fill(page, "customer_name", "Pedro")
        fill(page, "customer_email", "")
        click(page, "Add customer")
        message(page, "Email required")
        page.goto(app.url("/customers"))
        assert_eq([r[0] for r in table_rows(page, ["name", "email"])], ["Ana", "Zoe"], "after empty email")
    return [t_sorted, t_email_required]


@task("C03", "create", 'Quiero una pantalla `/daily` (link "Daily") que muestre por cada día el total vendido y la cantidad de ventas, del más nuevo al más viejo (columnas `day`, `total`, `sales`).')
def c03(page, app):
    def t_daily():
        ids = seed_products(app, [("A", 100, 50)])
        seed_sale(app, days_ago(1), [(ids["A"], 1, 100)])
        seed_sale(app, days_ago(1), [(ids["A"], 1, 250)])
        seed_sale(app, today(), [(ids["A"], 3, 100)])
        nav_to(page, app, "Daily", "/daily")
        rows = [(r[0], num(r[1]), num(r[2])) for r in table_rows(page, ["day", "total", "sales"])]
        assert_eq(rows, [(today(), 300, 1), (days_ago(1), 350, 2)], "daily rows")
    return [t_daily]


@task("C04", "create", 'Agregá una pantalla `/top` (link "Top") con los 5 productos más vendidos por unidades, de mayor a menor (columnas `name`, `units`).')
def c04(page, app):
    def t_top():
        units = {"P1": 10, "P2": 3, "P3": 7, "P4": 1, "P5": 8, "P6": 5, "P7": 2}
        ids = seed_products(app, [(n, 100, 100) for n in units])
        for n, u in units.items():
            half = u // 2
            if half:
                seed_sale(app, days_ago(1), [(ids[n], half, 100)])
            seed_sale(app, today(), [(ids[n], u - half, 100)])
        nav_to(page, app, "Top", "/top")
        rows = [(r[0], num(r[1])) for r in table_rows(page, ["name", "units"])]
        assert_eq(rows, [("P1", 10), ("P5", 8), ("P3", 7), ("P6", 5), ("P2", 3)], "top 5")
    return [t_top]


@task("C05", "create", 'Necesito reponer stock: en `/restock` (link "Restock") elegir un producto, poner cuánto llegó en `restock_qty` y apretar "Restock", que le suma esa cantidad al stock.')
def c05(page, app):
    def t_restock():
        seed_products(app, [("Yerba", 2500, 2), ("Mate", 8000, 3)])
        nav_to(page, app, "Restock", "/restock")
        product_select(page).select_option(label="Yerba")
        fill(page, "restock_qty", 10)
        click(page, "Restock")
        message(page, "Stock updated")
        assert_eq(dict(app.sql("SELECT name, stock FROM products")), {"Yerba": 12, "Mate": 3}, "stock")
        page.goto(app.url("/"))
        rows = {r[0]: num(r[1]) for r in table_rows(page, ["name", "stock", "price"])}
        assert_eq(rows["Yerba"], 12, "inventory shows new stock")
    return [t_restock]


@task("C06", "create", 'Agregá categorías: una tabla de categorías con nombre, una pantalla `/categories` (link "Categories") para cargarlas (input `category_name`, botón "Add category"), y que al dar de alta un producto se pueda elegir su categoría con un select. Mostrá la categoría como columna `category` en el inventario.')
def c06(page, app):
    def t_categories():
        nav_to(page, app, "Categories", "/categories")
        for c in ("Infusiones", "Accesorios"):
            fill(page, "category_name", c)
            click(page, "Add category")
            page.wait_for_timeout(300)
        page.goto(app.url("/"))
        page.locator("select").filter(has=page.locator("option", has_text="Accesorios")).first.select_option(label="Accesorios")
        fill(page, "new_name", "Bombilla")
        fill(page, "new_price", 1500)
        fill(page, "new_stock", 4)
        page.get_by_role("button", name="Add", exact=True).click()
        message(page, "Product added")
        page.goto(app.url("/"))
        rows = {r[0]: r[1] for r in table_rows(page, ["name", "category"])}
        assert_eq(rows.get("Bombilla"), "Accesorios", "category column")
    return [t_categories]


@task("C07", "create", 'Agregá una pantalla `/out` (link "Out of stock") que liste solo los productos con stock 0 (columnas `name`, `price`).')
def c07(page, app):
    def t_out():
        ids = seed_products(app, [("Mate", 8000, 1), ("Yerba", 2500, 5)])
        sell(page, app, [(ids["Mate"], 1)])
        nav_to(page, app, "Out of stock", "/out")
        rows = [(r[0], num(r[1])) for r in table_rows(page, ["name", "price"])]
        assert_eq(rows, [("Mate", 8000)], "out of stock")
    return [t_out]


@task("C08", "create", 'Quiero registrar gastos: pantalla `/expenses` (link "Expenses") con descripción, monto y fecha de hoy (inputs `expense_desc`, `expense_amount`, botón "Add expense"), una tabla `description`, `amount`, `day` y el texto "Total expenses: X".')
def c08(page, app):
    def t_expenses():
        nav_to(page, app, "Expenses", "/expenses")
        for d, a in (("Luz", 15000), ("Internet", 9000)):
            fill(page, "expense_desc", d)
            fill(page, "expense_amount", a)
            click(page, "Add expense")
            page.wait_for_timeout(300)
        rows = wait_rows(page, ["description", "amount", "day"], 2)
        assert_eq(sorted((r[0], num(r[1]), r[2]) for r in rows), [("Internet", 9000, today()), ("Luz", 15000, today())], "rows")
        assert_eq(text_number(page, "Total expenses:"), 24000, "total")

    def t_persists():
        page.goto(app.url("/expenses"))
        assert_eq(len(table_rows(page, ["description", "amount", "day"])), 2, "after reload")
    return [t_expenses, t_persists]


@task("C09", "create", "En el inventario agregá un buscador: un input `search` que filtre la tabla principal por nombre (que contenga el texto, sin importar mayúsculas).")
def c09(page, app):
    def main_names():
        return [r[0] for r in table_rows(page, ["name", "price", "stock"])]

    def t_search():
        seed_products(app, [("Yerba", 2500, 12), ("Mate", 8000, 3), ("Matera", 9000, 2)])
        page.goto(app.url("/"))
        fill(page, "search", "MA")
        press_tab(page, "search")
        rows = wait_rows(page, ["name", "price", "stock"], 2)
        assert_eq(sorted(r[0] for r in rows), ["Mate", "Matera"], "filtered")
        fill(page, "search", "")
        press_tab(page, "search")
        wait_rows(page, ["name", "price", "stock"], 3)
        assert_eq(sorted(main_names()), ["Mate", "Matera", "Yerba"], "cleared")
    return [t_search]


@task("C10", "create", 'Agregá una pantalla `/notes` (link "Notes") para dejar notas cortas: input `note_text`, botón "Add note", y una lista de notas con la fecha, la más nueva primero (columnas `day`, `text`).')
def c10(page, app):
    def t_notes():
        nav_to(page, app, "Notes", "/notes")
        for n in ("Llamar al proveedor", "Pagar la luz"):
            fill(page, "note_text", n)
            click(page, "Add note")
            page.wait_for_timeout(400)
        rows = wait_rows(page, ["day", "text"], 2)
        assert_eq(rows, [[today(), "Pagar la luz"], [today(), "Llamar al proveedor"]], "newest first")
        page.goto(app.url("/notes"))
        assert_eq(len(table_rows(page, ["day", "text"])), 2, "after reload")
    return [t_notes]


@task("C11", "create", 'Agregá pedidos a proveedor: en `/orders` (link "Orders") elegir producto y cantidad (`order_qty`) y "Add order". Cada pedido aparece en una tabla (`name`, `qty`, `status`) con estado `pending` y un botón "Receive" que lo pasa a `received` y suma la cantidad al stock.')
def c11(page, app):
    def t_orders():
        seed_products(app, [("Yerba", 2500, 2)])
        nav_to(page, app, "Orders", "/orders")
        product_select(page).select_option(label="Yerba")
        fill(page, "order_qty", 10)
        click(page, "Add order")
        rows = wait_rows(page, ["name", "qty", "status"], 1)
        assert_eq((rows[0][0], num(rows[0][1]), rows[0][2].lower()), ("Yerba", 10, "pending"), "new order")
        row_with(page, ["name", "qty", "status"], "Yerba").get_by_role("button", name="Receive").click()
        page.wait_for_timeout(500)
        page.goto(app.url("/orders"))
        assert_eq(table_rows(page, ["name", "qty", "status"])[0][2].lower(), "received", "status")
        assert_eq(app.sql("SELECT stock FROM products")[0][0], 12, "stock after receive")
        again = row_with(page, ["name", "qty", "status"], "Yerba").get_by_role("button", name="Receive")
        if again.count() and again.first.is_visible() and again.first.is_enabled():
            again.first.click()
            page.wait_for_timeout(500)
        assert_eq(app.sql("SELECT stock FROM products")[0][0], 12, "receiving twice must not add twice")
    return [t_orders]


@task("C12", "create", 'En el inventario, arriba de todo, mostrá "Products: N" y "Stock value: X" (suma de precio × stock).')
def c12(page, app):
    def t_summary():
        ids = seed_products(app, [("Yerba", 2500, 12), ("Mate", 8000, 3)])
        page.goto(app.url("/"))
        assert_eq(text_number(page, "Products:"), 2, "products")
        assert_eq(text_number(page, "Stock value:"), 54000, "stock value")
        sell(page, app, [(ids["Mate"], 1)])
        page.goto(app.url("/"))
        assert_eq(text_number(page, "Stock value:"), 46000, "after a sale")
    return [t_summary]


# ============================== evolve ======================================
def vip_box(page):
    loc = page.get_by_label("VIP")
    return loc.first if loc.count() else page.get_by_role("checkbox").first


@task("E01", "evolve", 'Agregá un descuento del 10% para clientes VIP: un checkbox "VIP" en la pantalla de venta que, si está marcado, aplica el descuento al total y a lo que se guarda en la venta.')
def e01(page, app):
    def t_vip():
        ids = seed_products(app, [("Yerba", 1000, 50)])
        page.goto(app.url("/sales"))
        add_to_cart(page, ids["Yerba"], 3)
        wait_rows(page, ["name", "qty"], 1)
        assert_eq(total_number(page, expect_value=3000), 3000, "without VIP")
        vip_box(page).check()
        assert_eq(total_number(page, expect_value=2700), 2700, "with VIP")
        click(page, "Checkout")
        message(page, "Sale saved")
        page.goto(app.url("/sales"))
        box = vip_box(page)
        if box.is_checked():
            box.uncheck()
        add_to_cart(page, ids["Yerba"], 1)
        wait_rows(page, ["name", "qty"], 1)
        click(page, "Checkout")
        message(page, "Sale saved")
        assert_eq([r[0] for r in app.sql("SELECT total FROM sales ORDER BY id")], [2700.0, 1000.0], "saved totals")
    return [t_vip]


@task("E02", "evolve", "Quiero descuentos escalonados: 5% si el total pasa de 10000 y 10% si pasa de 50000.")
def e02(page, app):
    def t_tiers():
        ids = seed_products(app, [("A", 1000, 1000)])
        for qty, expected in ((5, 5000), (20, 19000), (60, 54000)):
            page.goto(app.url("/sales"))
            add_to_cart(page, ids["A"], qty)
            wait_rows(page, ["name", "qty"], 1)
            assert_eq(total_number(page, expect_value=expected), expected, f"total for {qty} units")
            click(page, "Checkout")
            message(page, "Sale saved")
        assert_eq([r[0] for r in app.sql("SELECT total FROM sales ORDER BY id")], [5000.0, 19000.0, 54000.0], "saved totals")
    return [t_tiers]


@task("E03", "evolve", 'No dejes cargar productos con precio menor o igual a cero ni stock negativo: en ese caso mostrá "Invalid product" y no lo guardes.')
def e03(page, app):
    def t_invalid():
        for name, price, stock in (("Cero", 0, 5), ("Negativo", -5, 5), ("Raro", 100, -1)):
            add_product(page, app, name, price, stock)
            message(page, "Invalid product")
        assert_eq(app.sql("SELECT COUNT(*) FROM products")[0][0], 0, "invalid products saved")
        add_product(page, app, "Yerba", 2500, 0)
        message(page, "Product added")
        assert_eq(app.sql("SELECT name FROM products"), [("Yerba",)], "valid product")
    return [t_invalid]


@task("E04", "evolve", "En el carrito agregá una columna `subtotal` con cantidad × precio de cada línea.")
def e04(page, app):
    def t_subtotal():
        ids = seed_products(app, [("Yerba", 2500, 12), ("Bombilla", 1500, 4)])
        page.goto(app.url("/sales"))
        add_to_cart(page, ids["Yerba"], 2)
        wait_rows(page, ["name", "qty"], 1)
        add_to_cart(page, ids["Bombilla"], 1)
        rows = wait_rows(page, ["name", "subtotal"], 2)
        assert_eq([(r[0], num(r[1])) for r in rows], [("Yerba", 5000), ("Bombilla", 1500)], "subtotals")
    return [t_subtotal]


@task("E05", "evolve", 'Agregá un botón "Clear cart" en la venta que vacíe el carrito.')
def e05(page, app):
    def t_clear():
        ids = seed_products(app, [("Yerba", 2500, 12), ("Bombilla", 1500, 4)])
        sell(page, app, [(ids["Yerba"], 2), (ids["Bombilla"], 1)], checkout=False)
        click(page, "Clear cart")
        assert_eq(wait_rows(page, ["name", "qty"], 0), [], "cart")
        assert_eq(total_number(page, expect_value=0), 0, "total")
        assert_eq(app.sql("SELECT COUNT(*) FROM sales")[0][0], 0, "sales")
        assert_eq(dict(app.sql("SELECT name, stock FROM products")), {"Yerba": 12, "Bombilla": 4}, "stock")
    return [t_clear]


@task("E06", "evolve", 'Cada línea del carrito tiene que tener un botón "Remove" que la saque.')
def e06(page, app):
    def t_remove():
        ids = seed_products(app, [("A", 100, 10), ("B", 200, 10), ("C", 300, 10)])
        sell(page, app, [(ids["A"], 1), (ids["B"], 1), (ids["C"], 1)], checkout=False)
        row_with(page, ["name", "qty"], "B").get_by_role("button", name="Remove").click()
        rows = wait_rows(page, ["name", "qty"], 2)
        assert_eq([r[0] for r in rows], ["A", "C"], "remaining lines")
        assert_eq(total_number(page, expect_value=400), 400, "total")
    return [t_remove]


@task("E07", "evolve", "Si agrego al carrito un producto que ya está, sumá la cantidad a esa línea en vez de agregar otra, sin pasarte del stock.")
def e07(page, app):
    def t_merge():
        ids = seed_products(app, [("A", 100, 6)])
        page.goto(app.url("/sales"))
        add_to_cart(page, ids["A"], 2)
        wait_rows(page, ["name", "qty"], 1)
        add_to_cart(page, ids["A"], 3)
        page.wait_for_timeout(500)
        rows = wait_rows(page, ["name", "qty"], 1)
        assert_eq([(r[0], num(r[1])) for r in rows], [("A", 5)], "merged line")
        add_to_cart(page, ids["A"], 2)
        message(page, "Not enough stock")
        rows = wait_rows(page, ["name", "qty"], 1)
        assert_eq([(r[0], num(r[1])) for r in rows], [("A", 5)], "line after rejected add")
        assert_eq(total_number(page, expect_value=500), 500, "total")
    return [t_merge]


@task("E08", "evolve", 'Agregá en el inventario un botón "Delete empty" que borre todos los productos con stock 0.')
def e08(page, app):
    def t_delete_empty():
        seed_products(app, [("A", 100, 0), ("B", 200, 0), ("C", 300, 5)])
        page.goto(app.url("/"))
        click(page, "Delete empty")
        page.wait_for_timeout(500)
        assert_eq([r[0] for r in app.sql("SELECT name FROM products")], ["C"], "remaining products")
        page.goto(app.url("/"))
        assert_eq([r[0] for r in table_rows(page, ["name", "price", "stock"])], ["C"], "inventory")
    return [t_delete_empty]


@task("E09", "evolve", 'Quiero poder cambiar el precio de un producto: en el inventario, elegir el producto en un select, poner el nuevo precio en `edit_price` y apretar "Update price".')
def e09(page, app):
    def t_price():
        ids = seed_products(app, [("Yerba", 2500, 12), ("Mate", 8000, 3)])
        seed_sale(app, days_ago(1), [(ids["Yerba"], 1, 2500)])
        page.goto(app.url("/"))
        product_select(page).select_option(label="Yerba")
        fill(page, "edit_price", 3000)
        click(page, "Update price")
        page.wait_for_timeout(500)
        assert_eq(dict(app.sql("SELECT name, price FROM products")), {"Yerba": 3000.0, "Mate": 8000.0}, "prices")
        assert_eq(app.sql("SELECT price FROM sale_items"), [(2500.0,)], "old sale keeps its price")
        page.goto(app.url("/"))
        assert_eq({r[0]: num(r[1]) for r in table_rows(page, ["name", "price"])}["Yerba"], 3000, "inventory")
    return [t_price]


@task("E10", "evolve", "En el reporte agregá una columna `items` con la cantidad de unidades de cada venta.")
def e10(page, app):
    def t_items():
        ids = seed_products(app, [("A", 100, 50), ("B", 200, 50)])
        seed_sale(app, days_ago(1), [(ids["A"], 2, 100), (ids["B"], 1, 200)])
        seed_sale(app, today(), [(ids["A"], 5, 100)])
        page.goto(app.url("/report"))
        rows = [(r[0], num(r[1])) for r in table_rows(page, ["day", "items"])]
        assert_eq(rows, [(today(), 5), (days_ago(1), 3)], "items per sale")
    return [t_items]


@task("E11", "evolve", 'El límite de "Low stock" tiene que ser configurable: un input `low_limit` en el inventario, que empieza en 5.')
def e11(page, app):
    def t_limit():
        seed_products(app, [("A", 100, 3), ("B", 100, 7), ("C", 100, 12)])
        page.goto(app.url("/"))
        expect(page.get_by_placeholder("low_limit", exact=True)).to_have_value("5")
        assert_eq(low_stock_names(page), ["A"], "default limit")
        fill(page, "low_limit", 10)
        press_tab(page, "low_limit")
        assert_eq(wait_low(page, ["A", "B"]), ["A", "B"], "limit 10")
    return [t_limit]


@task("E12", "evolve", "Registrá el medio de pago de cada venta (`cash` o `card`, select `payment`) y mostralo en el reporte como columna `payment`.")
def e12(page, app):
    def choose(method):
        s = select_by_values(page, numeric=False)
        try:
            s.select_option(value=method, timeout=1000)
        except Exception:
            s.select_option(label=method)

    def t_payment():
        ids = seed_products(app, [("A", 100, 10)])
        for method, qty in (("card", 1), ("cash", 2)):
            page.goto(app.url("/sales"))
            choose(method)
            add_to_cart(page, ids["A"], qty)
            wait_rows(page, ["name", "qty"], 1)
            click(page, "Checkout")
            message(page, "Sale saved")
        page.goto(app.url("/report"))
        rows = sorted((num(r[0]), r[1].lower()) for r in table_rows(page, ["total", "payment"]))
        assert_eq(rows, [(100, "card"), (200, "cash")], "report")
        cols = app.columns("sales")
        stored = [c for c in cols if {r[0] for r in app.sql(f'SELECT "{c}" FROM sales')} == {"card", "cash"}]
        assert stored, f"no column in sales stores the payment method; columns: {cols}"
    return [t_payment]


# ============================== repair ======================================
# The bug is seeded into the reference app of each stack; the model receives only the request.
# Most bugs are caught by the base checks; extra checks cover the ones the base data misses.
REPAIRS = [
    ("R01", "Checkout does not subtract stock", "Vendo y el stock no baja."),
    ("R02", "The stock check on add to cart was removed", "Me deja vender más de lo que tengo y el stock queda negativo."),
    ("R03", "The total ignores the quantity", "El total del carrito está mal cuando compro más de una unidad."),
    ("R04", "Low stock uses <= 5 instead of < 5", "En stock bajo me aparecen productos con 5 y no deberían."),
    ("R05", "The report is ordered oldest first", "El reporte muestra primero las ventas viejas."),
    ("R06", "Adding a product does not clear the name input", "Después de agregar un producto el nombre queda escrito."),
    ("R07", "Sales are saved with total 0", "Las ventas se guardan con total 0."),
    ("R08", "Column price renamed to unit_price in the table definition only", "La app no arranca."),
    ("R09", "Checkout with an empty cart creates a sale with total 0", "Si aprieto Checkout sin nada se crea una venta vacía."),
    ("R10", "The unique constraint on product name was removed", "Puedo cargar dos productos con el mismo nombre."),
    ("R11", "sale_items.price stores the line subtotal instead of the unit price", "En el detalle de ventas el precio unitario sale multiplicado."),
    ("R12", "The cart is not emptied after checkout", "Después de vender el carrito sigue lleno y puedo vender dos veces lo mismo."),
]


def _repair_checks(rid):
    def checks(page, app):
        def t_low_stock_boundary():
            seed_products(app, [("Cinco", 100, 5), ("Cuatro", 100, 4)])
            page.goto(app.url("/"))
            assert_eq(low_stock_names(page), ["Cuatro"], "low stock with a product at exactly 5")

        def t_report_order():
            ids = seed_products(app, [("A", 100, 50)])
            seed_sale(app, days_ago(2), [(ids["A"], 1, 100)])
            seed_sale(app, today(), [(ids["A"], 2, 100)])
            page.goto(app.url("/report"))
            assert_eq([r[0] for r in table_rows(page, ["day", "total"])], [today(), days_ago(2)], "newest first")

        def t_never_negative():
            ids = seed_products(app, [("A", 100, 2)])
            page.goto(app.url("/sales"))
            add_to_cart(page, ids["A"], 3)
            message(page, "Not enough stock")
            click(page, "Checkout")
            page.wait_for_timeout(500)
            assert app.sql("SELECT stock FROM products")[0][0] >= 0, "stock went negative"

        return {"R02": [t_never_negative], "R04": [t_low_stock_boundary], "R05": [t_report_order]}.get(rid, [])
    return checks


for _rid, _bug, _req in REPAIRS:
    TASKS[_rid] = Task(_rid, "repair", _req, _repair_checks(_rid), set(), _bug)


# ============================== owner's tasks ==================================
def find_button_anywhere(page, app, text):
    for path in ("/", "/sales", "/report"):
        page.goto(app.url(path))
        b = page.get_by_role("button", name=re.compile(re.escape(text), re.I))
        if b.count() and b.first.is_visible():
            return path, b.first
    raise AssertionError(f"no button {text!r} on /, /sales or /report")


def is_red(rgb: str) -> bool:
    m = re.findall(r"[\d.]+", rgb)
    if len(m) < 3:
        return False
    r, g, b = (float(x) for x in m[:3])
    alpha = float(m[3]) if len(m) > 3 else 1.0
    return alpha > 0.1 and r >= 150 and g <= 110 and b <= 110


@task("U01", "user", 'la gente de producto quiere que los vendedores sean "partners" mientras paguen una suscripcion mensual... se puede activar con un boton que dice "volverse socio" y cuando se activa ese boton se pone en color rojo y dice "cancelar sociedad"')
def u01(page, app):
    def t_partner_toggle():
        path, b = find_button_anywhere(page, app, "volverse socio")
        b.click()
        cancel = page.get_by_role("button", name=re.compile("cancelar sociedad", re.I)).first
        expect(cancel).to_be_visible(timeout=3000)
        colors = cancel.evaluate("e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).color]")
        assert any(is_red(c) for c in colors), f"button is not red: {colors}"
        page.goto(app.url(path))
        expect(page.get_by_role("button", name=re.compile("cancelar sociedad", re.I)).first).to_be_visible(timeout=3000)
        page.get_by_role("button", name=re.compile("cancelar sociedad", re.I)).first.click()
        expect(page.get_by_role("button", name=re.compile("volverse socio", re.I)).first).to_be_visible(timeout=3000)
    return [t_partner_toggle]


@task("U02", "user", 'los vendedores ahora pueden poner productos destacados por un 5% de comision, pueden hacerlo sobre el producto y con el boton de "destacar producto", el monto sigue siendo el mismo pero en la ganancia se descuenta el 5%')
def u02(page, app):
    def t_featured():
        seed_products(app, [("Yerba", 2500, 12), ("Mate", 8000, 3)])
        page.goto(app.url("/"))
        buttons = page.get_by_role("button", name=re.compile("destacar producto", re.I))
        assert buttons.count() >= 2, f"expected a 'destacar producto' button per product, found {buttons.count()}"
        row_with(page, ["name", "price"], "Yerba").get_by_role("button", name=re.compile("destacar producto", re.I)).click()
        expect(page.get_by_text("5%").first).to_be_visible(timeout=3000)
        page.goto(app.url("/"))
        expect(page.get_by_text("5%").first).to_be_visible(timeout=3000)
        assert_eq({r[0]: num(r[1]) for r in table_rows(page, ["name", "price"])}, {"Yerba": 2500, "Mate": 8000}, "prices unchanged")
    return [t_featured]


@task("U03", "user", "en el subtotal de la venta se le cobra un 10% de costo de servicio", skip_base={"checkout", "report"})
def u03(page, app):
    def t_service_fee():
        ids = seed_products(app, [("Yerba", 2500, 12), ("Bombilla", 1500, 4)])
        sell(page, app, [(ids["Yerba"], 2), (ids["Bombilla"], 1)], checkout=False)
        assert_eq(total_number(page, expect_value=7150), 7150, "total with 10% service fee")
        click(page, "Checkout")
        message(page, "Sale saved")
        assert_eq(app.sql("SELECT total FROM sales"), [(7150.0,)], "saved total")
    return [t_service_fee]


assert len(TASKS) == 39, len(TASKS)
