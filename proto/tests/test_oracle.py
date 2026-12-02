"""Tests for the Phase 0 oracle. Run from the repo root:

    python -m unittest discover -s proto/tests -t proto
"""

from __future__ import annotations

import json
import pathlib
import shutil
import socket
import sys
import tempfile
import threading
import unittest
import urllib.request

ROOT = pathlib.Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "proto"))

from migja.checker import check  # noqa: E402
from migja.graph import Graph, apply_patch  # noqa: E402
from migja.interp import Runtime  # noqa: E402
from migja.render import Renderer  # noqa: E402

APP = (ROOT / "benchmark" / "apps" / "migja-hand" / "app.migja").read_text(encoding="utf-8")


def load():
    g, diags = Graph.from_source(APP)
    assert not diags, diags
    return g


def codes(diags):
    return [d.code for d in diags]


def patched(g, text):
    return apply_patch(g, text, check)


class CheckReferenceApp(unittest.TestCase):
    def test_reference_app_passes(self):
        g = load()
        diags, deps = check(g)
        self.assertEqual(diags, [], [d.short() for d in diags])
        self.assertEqual(len(g.nodes), 22)
        self.assertIn("fn:cart_total", deps["view:sales"])

    def test_summary_is_small(self):
        g = load()
        _, deps = check(g)
        summary = g.summary(deps)
        self.assertEqual(len(summary.splitlines()), 22)
        self.assertIn("(fn cart_total ((items (list CartItem))) float pure) v1", summary)


class CheckRejects(unittest.TestCase):
    """Each case is a patch an LLM might plausibly write. All must be rejected."""

    def reject(self, patch, code):
        g = load()
        before = g.to_source()
        new, diags, _ = patched(g, patch)
        self.assertIsNone(new, f"patch was accepted, expected {code}")
        self.assertIn(code, codes(diags), [d.short() for d in diags])
        self.assertEqual(g.to_source(), before, "original graph was modified")
        return diags

    def test_capability_denied_in_pure_fn(self):
        d = self.reject(
            "(patch (put (fn cart_total ((items (list CartItem))) float pure"
            " (update products (where true) (rec (stock 0))) 0.0) (ver 1)))",
            "E_CAPABILITY_DENIED")
        self.assertTrue(any("[db]" in x.message for x in d))

    def test_pure_fn_cannot_read_state(self):
        self.reject("(patch (put (fn double_cart () int pure (* 2 (len cart)))))", "E_CAPABILITY_DENIED")

    def test_view_cannot_call_effectful_fn(self):
        self.reject("(patch (put (view report (col (text (checkout)))) (ver 1)))", "E_CAPABILITY_DENIED")

    def test_arity_mismatch(self):
        self.reject(
            '(patch (put (view report (col (show nav) (text (str "Total: " (cart_total))))) (ver 1)))',
            "E_ARITY_MISMATCH")

    def test_stale_version(self):
        self.reject("(patch (put (state cart (list CartItem) (list)) (ver 7)))", "E_STALE_VER")

    def test_add_existing_without_version(self):
        self.reject("(patch (put (state cart (list CartItem) (list))))", "E_NODE_EXISTS")

    def test_db_column_not_found_lists_columns(self):
        d = self.reject(
            "(patch (put (view report (col (grid (query products (where (< net_price 5))) (cols name)))) (ver 1)))",
            "E_DB_COL_NOT_FOUND")
        col = next(x for x in d if x.code == "E_DB_COL_NOT_FOUND")
        self.assertEqual(col.available, ["id", "name", "price", "stock"])
        self.assertIn("price", col.repair_hint)

    def test_unknown_table(self):
        self.reject("(patch (put (view report (col (grid (query product) (cols name)))) (ver 1)))", "E_DB_TABLE_NOT_FOUND")

    def test_grid_unknown_field(self):
        self.reject("(patch (put (view report (col (grid (query sales) (cols day amount)))) (ver 1)))", "E_UNKNOWN_FIELD")

    def test_set_wrong_type(self):
        self.reject('(patch (put (fn reset () nil (uses state) (set new_price "abc"))))', "E_TYPE_MISMATCH")

    def test_insert_missing_required_column(self):
        self.reject('(patch (put (fn quick_add () nil (uses db) (insert products (rec (name "x"))))))', "E_DB_MISSING_COL")

    def test_unknown_name_suggests(self):
        d = self.reject("(patch (put (fn grand () float (uses state) (cart_total carts))))", "E_UNKNOWN_NAME")
        self.assertIn("cart", next(x for x in d if x.code == "E_UNKNOWN_NAME").repair_hint)

    def test_input_bound_to_non_state(self):
        self.reject("(patch (put (view product_form (row (input new_title))) (ver 1)))", "E_NOT_STATE")

    def test_error_path_inside_do_is_absolute(self):
        g = load()
        _, diags, _ = patched(g, "(patch (put (fn cart_total ((items (list CartItem)) (vip bool)) float pure 0.0) (ver 1)))")
        d = next(x for x in diags if x.node_id == "fn:checkout")
        # checkout: [5] the if, [3] its else branch (do ...), [1] the let, [2] the insert, [2] the rec,
        # [2] the (total ...) field, [1] its value: the (cart_total cart) call.
        self.assertEqual(d.path, "[5][3][1][2][2][2][1]")

    def test_mistakes_seen_from_base_qwen3_8b(self):
        # Taken from benchmark/results/preview-constrained.md: each must be rejected with a hint that names the fix.
        d = self.reject('(patch (put (view product_form (row (check (state is_vip) "VIP"))) (ver 1)))', "E_BAD_FORM")
        self.assertIn("(state NAME TYPE INITIAL)", d[0].repair_hint)
        d = self.reject("(patch (put (view product_form (row (button \"Clear\" (on (fn () (set cart (list))))))) (ver 1)))",
                        "E_UNKNOWN_FN")
        self.assertIn("add a fn node", d[0].repair_hint)
        d = self.reject('(patch (put (view product_form (row (button "Del" (on (delete_zero_stock))))) (ver 1)))', "E_UNKNOWN_FN")
        self.assertIn("(put (fn delete_zero_stock", d[0].repair_hint)

    def test_bugs_found_in_second_review(self):
        self.reject("(patch (put (view report (col (grid (query sales (order id) (order day)) (cols day total)))) (ver 1)))", "E_BAD_FORM")
        self.reject("(patch (put (fn f () str (uses http) (fetch 123))))", "E_TYPE_MISMATCH")
        # order written before fields is checked against the fields' output, as the runtime runs it
        self.reject("(patch (put (view report (col (grid (query sales (order total) (fields (d day))) (cols d)))) (ver 1)))",
                    "E_DB_COL_NOT_FOUND")
        g = load()
        ok, d, _ = patched(g, "(patch (put (view report (col (grid (query sales (order d desc) (fields (d day))) (cols d)))) (ver 1)))")
        self.assertEqual(d, [], [x.short() for x in d])

    def test_bugs_found_in_external_review(self):
        self.reject('(patch (put (fn f () bool pure (< "abc" 5))))', "E_TYPE_MISMATCH")
        self.reject('(patch (put (table t (id int pk) (n int (default "x")))))', "E_TYPE_MISMATCH")
        self.reject('(patch (put (fn f () nil (uses ui) (go "/nope"))))', "E_UNKNOWN_ROUTE")

    def test_drop_still_referenced_node(self):
        self.reject("(patch (drop fn:cart_total (ver 1)))", "E_UNKNOWN_FN")

    def test_link_to_missing_route(self):
        self.reject('(patch (put (view nav (row (link "Stats" "/stats"))) (ver 1)))', "E_UNKNOWN_ROUTE")

    def test_syntax_error(self):
        self.reject("(patch (put (fn broken () int pure 1))", "E_SYNTAX")


class NewConstructs(unittest.TestCase):
    """Constructs added after the step 2 language gaps (grid actions, contains, button style, round N)."""

    SRC = APP + """
(state search str "")
(fn remove_line ((pid int)) nil (uses state) (set cart (filter cart (fn (x) (!= x.product pid)))))
(fn with_fee ((t float)) float pure (round (* t 1.1) 2))
(view cart_view (col
  (grid cart (cols name qty) (action "Remove" (fn (r) (remove_line r.product))))
  (grid (query products (where (contains name search))) (cols name))
  (button "Cancelar" (on (checkout)) danger)))
"""

    def setUp(self):
        self.g, d = Graph.from_source(self.SRC)
        self.assertEqual(d, [])

    def test_checks(self):
        diags, deps = check(self.g)
        self.assertEqual(diags, [], [x.short() for x in diags])
        self.assertIn("fn:remove_line", deps["view:cart_view"])

    def test_bad_action_and_style(self):
        bad = self.SRC.replace('(fn (r) (remove_line r.product))', '(fn (r) (remove_line r.nope))').replace(" danger)", " loud)")
        g, _ = Graph.from_source(bad)
        cs = codes(check(g)[0])
        self.assertIn("E_UNKNOWN_FIELD", cs)
        self.assertIn("E_BAD_FORM", cs)

    def test_runtime(self):
        rt = Runtime(self.g)
        rt.db.execute("INSERT INTO products (name, price, stock) VALUES ('Mate', 1.0, 1), ('Yerba', 2.0, 1)")
        rt.state["cart"] = [{"product": 1, "name": "Mate", "qty": 1, "price": 1.0},
                            {"product": 2, "name": "Yerba", "qty": 1, "price": 2.0}]
        rt.state["search"] = "ma"
        r = Renderer(rt)
        html = r.render_view("cart_view")
        self.assertIn('class="danger"', html)
        self.assertEqual(html.count(">Remove<"), 2)
        search_table = html.split("<table>")[2]
        self.assertIn("Mate", search_table)
        self.assertNotIn("Yerba", search_table)
        fn, args = r.actions[1]
        self.assertEqual((fn, args), ("remove_line", [2]))
        rt.run_handler(fn, args)
        self.assertEqual([x["name"] for x in rt.state["cart"]], ["Mate"])
        self.assertEqual(rt.call_fn("with_fee", [6500.0]), 7150.0)


class AutoVersions(unittest.TestCase):
    def test_put_after_read_needs_no_version(self):
        from migja.graph import Session
        g, s = load(), Session()
        s.show(g, ["state:pick_qty"])
        new, diags, _ = s.patch(g, "(patch (put (state pick_qty int 2)))", check)
        self.assertEqual(diags, [], [d.short() for d in diags])
        self.assertEqual(new.nodes["state:pick_qty"].ver, 2)
        # the session now knows v2, so a second edit also needs no version
        new2, diags, _ = s.patch(new, "(patch (put (state pick_qty int 3)))", check)
        self.assertEqual((diags, new2.nodes["state:pick_qty"].ver), ([], 3))

    def test_unread_node_is_rejected(self):
        from migja.graph import Session
        new, diags, _ = Session().patch(load(), "(patch (put (state pick_qty int 2)))", check)
        self.assertIsNone(new)
        self.assertEqual(codes(diags), ["E_NOT_READ"])

    def test_node_changed_since_read_is_stale(self):
        from migja.graph import Session
        g, s = load(), Session()
        s.show(g, ["state:pick_qty"])
        other, _, _ = apply_patch(g, "(patch (put (state pick_qty int 9) (ver 1)))", check)  # someone else edits
        new, diags, _ = s.patch(other, "(patch (put (state pick_qty int 2)))", check)
        self.assertIsNone(new)
        self.assertEqual(codes(diags), ["E_STALE_VER"])

    def test_new_nodes_and_drop(self):
        from migja.graph import Session
        g, s = load(), Session()
        new, diags, _ = s.patch(g, "(patch (put (state vip bool false)))", check)
        self.assertEqual(diags, [])
        s.show(new, ["route:/report"])
        g2, diags, _ = s.patch(new, '(patch (drop route:/report) (put (view nav (row (link "Inventory" "/") (link "Sales" "/sales")))))', check)
        self.assertEqual(codes(diags), ["E_NOT_READ"])  # nav was not read
        s.show(new, ["view:nav"])
        g2, diags, _ = s.patch(new, '(patch (drop route:/report) (put (view nav (row (link "Inventory" "/") (link "Sales" "/sales")))))', check)
        self.assertEqual(diags, [], [d.short() for d in diags])
        self.assertNotIn("route:/report", g2.nodes)


class RepairPlans(unittest.TestCase):
    def repair(self, patch, reads=None):
        from migja.graph import repair_patch
        g = load()
        fixed, rest = repair_patch(g, patch, check, reads)
        self.assertIsNotNone(fixed, [d.short() for d in rest])
        new, diags, _ = apply_patch(g, fixed, check, reads)
        self.assertEqual(diags, [], [d.short() for d in diags])
        return new

    def test_typo_in_column_name(self):
        new = self.repair("(patch (put (view report (col (grid (query products (where (< stok 5))) (cols name)))) (ver 1)))")
        self.assertIn("(< stock 5)", new.nodes["view:report"].src)

    def test_typo_in_field_access(self):
        self.repair("(patch (put (fn cart_total ((items (list CartItem))) float pure"
                    " (acc items 0.0 (fn (a x) (+ a (* x.qty x.prise))))) (ver 1)))")

    def test_typo_in_function_name_and_state(self):
        new = self.repair("(patch (put (fn grand () float (uses state) (cart_totl carts))))")
        self.assertIn("(cart_total cart)", new.nodes["fn:grand"].src)

    def test_missing_capability_is_never_granted_automatically(self):
        from migja.graph import repair_patch
        for p in ("(patch (put (fn reset_cart () nil pure (set cart (list)))))",
                  '(patch (put (fn f () nil pure (fetch "http://example.com"))))'):
            fixed, rest = repair_patch(load(), p, check)
            self.assertIsNone(fixed, p)
            d = next(x for x in rest if x.code == "E_CAPABILITY_DENIED")
            self.assertEqual(d.fix["kind"], "add_capability")  # suggested to the model, not applied

    def test_no_rename_on_a_near_tie(self):
        from migja.checker import Checker
        self.assertIsNone(Checker.best("pric", ["price", "prices"]))  # 0.89 vs 0.80: too close to pick
        self.assertEqual(Checker.best("stok", ["stock", "name", "price"]), "stock")

    def test_grid_column_typo(self):
        self.repair("(patch (put (view report (col (grid (query sales) (cols day totl)))) (ver 1)))")

    def test_put_then_drop_same_node(self):
        # Seen from base Qwen3-8B under GBNF: it "replaces" by adding the new node and dropping the old one.
        g = load()
        reads = {i: n.ver for i, n in g.nodes.items()}
        p = '(patch (put (view nav (row (link "Inventory" "/") (link "Sales" "/sales") (link "Report" "/report")))) (drop view:nav))'
        new, diags, _ = apply_patch(g, p, check, reads)
        self.assertIsNone(new)
        self.assertEqual(codes(diags), ["E_BAD_PATCH"])
        self.repair(p, reads)

    def test_no_plan_when_ambiguous_or_unknown(self):
        from migja.graph import repair_patch
        fixed, rest = repair_patch(load(), "(patch (put (fn f () int pure (zzzz 1))))", check)
        self.assertIsNone(fixed)
        self.assertEqual(codes(rest), ["E_UNKNOWN_FN"])


class Patches(unittest.TestCase):
    def test_vip_patch_applies_and_bumps_versions(self):
        g = load()
        sales = g.nodes["view:sales"].src.replace("(cart_total cart)", "(cart_total cart vip)").replace(
            "(number pick_qty)", "(number pick_qty) (check vip)")
        checkout = g.nodes["fn:checkout"].src.replace("(cart_total cart)", "(cart_total cart vip)")
        patch = (
            "(patch (put (state vip bool false))"
            " (put (fn cart_total ((items (list CartItem)) (vip bool)) float pure"
            "  (let sub (acc items 0.0 (fn (a x) (+ a (* x.qty x.price)))))"
            "  (if vip (* sub 0.9) sub)) (ver 1))"
            f" (put {sales} (ver 1)) (put {checkout} (ver 1)))"
        )
        new, diags, changed = patched(g, patch)
        self.assertEqual(diags, [], [d.short() for d in diags])
        self.assertEqual(new.nodes["fn:cart_total"].ver, 2)
        self.assertEqual(new.nodes["state:vip"].ver, 1)
        self.assertEqual(len(changed), 4)

    def test_patch_that_breaks_a_caller_is_rejected(self):
        # Changing a signature without updating its callers must fail atomically.
        g = load()
        new, diags, _ = patched(g, "(patch (put (fn cart_total ((items (list CartItem)) (vip bool)) float pure 0.0) (ver 1)))")
        self.assertIsNone(new)
        self.assertIn("E_ARITY_MISMATCH", codes(diags))
        self.assertIn("view:sales", {d.node_id for d in diags})

    def test_save_and_load_roundtrip(self):
        g = load()
        _, deps = check(g)
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "app.migja.json"
            g.save(p, deps)
            g2 = Graph.load(p)
            self.assertEqual(g.to_source(), g2.to_source())
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertEqual(len(data["nodes"][0]["hash"]), 12)


class Interpreter(unittest.TestCase):
    def setUp(self):
        self.rt = Runtime(load())

    def add_product(self, name, price, stock):
        self.rt.state.update(new_name=name, new_price=price, new_stock=stock)
        ok, err = self.rt.run_handler("add_product", [])
        self.assertTrue(ok, err and err.message)

    def test_full_sale_flow(self):
        self.add_product("Yerba", 2500.0, 10)
        self.add_product("Mate", 8000.0, 3)
        self.assertEqual(self.rt.state["new_name"], "")
        pid = self.rt.e_query([self.sym("products")], {})[0]["id"]
        self.rt.state.update(pick_product=pid, pick_qty=4)
        self.assertTrue(self.rt.run_handler("add_to_cart", [])[0])
        self.assertEqual(len(self.rt.state["cart"]), 1)
        self.assertEqual(self.rt.call_fn("cart_total", [self.rt.state["cart"]]), 10000.0)
        self.assertTrue(self.rt.run_handler("checkout", [])[0])
        self.assertEqual(self.rt.state["cart"], [])
        stock = {r["name"]: r["stock"] for r in self.rt.rows("products")}
        self.assertEqual(stock, {"Yerba": 6, "Mate": 3})
        sales = self.rt.rows("sales")
        self.assertEqual(len(sales), 1)
        self.assertEqual(sales[0]["total"], 10000.0)
        self.assertEqual(len(self.rt.rows("sale_items")), 1)
        self.assertIn("Sale saved", self.rt.msgs)

    def test_not_enough_stock(self):
        self.add_product("Mate", 8000.0, 3)
        self.rt.state.update(pick_product=1, pick_qty=5)
        self.rt.run_handler("add_to_cart", [])
        self.assertEqual(self.rt.state["cart"], [])
        self.assertIn("Not enough stock", self.rt.msgs)

    def test_unique_violation_rolls_back(self):
        self.add_product("Yerba", 1.0, 1)
        self.rt.state.update(new_name="Yerba", new_price=2.0, new_stock=1)
        ok, err = self.rt.run_handler("add_product", [])
        self.assertFalse(ok)
        self.assertEqual(err.code, "E_DB_CONSTRAINT")
        self.assertEqual(self.rt.state["new_name"], "Yerba", "state must roll back with the transaction")
        self.assertEqual(len(self.rt.rows("products")), 1)

    def test_several_where_clauses_all_apply(self):
        from migja.sexpr import parse_all
        self.rt.db.execute("INSERT INTO products (name, price, stock) VALUES ('A', 1, 1), ('B', 2, 9), ('C', 3, 9)")
        q = parse_all("(query products (where (> stock 5)) (where (< price 3)))")[0]
        self.assertEqual([r["name"] for r in self.rt.eval(q, {})], ["B"])

    def test_foreign_keys_enforced_and_fetch_limited(self):
        self.assertEqual(self.rt.db.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        from migja.interp import MigjaRuntimeError
        from migja.sexpr import parse_all
        with self.assertRaises(MigjaRuntimeError):
            self.rt.eval(parse_all('(fetch "file:///etc/passwd")')[0], {})

    def test_group_query_daily_totals(self):
        from migja.sexpr import parse_all
        self.rt.db.execute("INSERT INTO sales (day, total) VALUES ('2026-12-01', 10.0), ('2026-12-01', 5.5), ('2026-12-02', 3.0)")
        q = parse_all("(query sales (group day) (fields (day day) (total (sum total)) (n (count))) (order day desc))")[0]
        self.assertEqual(self.rt.eval(q, {}), [
            {"day": "2026-12-02", "total": 3.0, "n": 1},
            {"day": "2026-12-01", "total": 15.5, "n": 2},
        ])

    def test_recursion_and_errors(self):
        src = APP + """
(fn fact ((n int)) int pure (if (<= n 1) 1 (* n (fact (- n 1)))))
(fn safe_div ((a float) (b float)) float pure (match (div a b) ((ok v) v) ((err e) -1.0)))
(fn div ((a float) (b float)) float pure (if (= b 0.0) (err "zero") (ok (/ a b))))
"""
        g, diags = Graph.from_source(src)
        # div declares float but returns a result: the checker must say so.
        cd, _ = check(g)
        self.assertIn("E_TYPE_MISMATCH", codes(cd))
        rt = Runtime(g)
        self.assertEqual(rt.call_fn("fact", [10]), 3628800)

    @staticmethod
    def sym(name):
        from migja.sexpr import Sym
        return Sym(name)


class Grammar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from migja import gbnf
        cls.gbnf = gbnf
        cls.rules = gbnf.load(ROOT / "grammars" / "migja.gbnf")

    def ok(self, text):
        return self.gbnf.accepts(self.rules, text)

    def test_every_reference_node_as_written(self):
        from migja.sexpr import parse_all
        # Split the source file into the original multi-line text of each node.
        chunks = [c.strip() for c in APP.split("\n\n") if c.strip()]
        self.assertEqual(len(chunks), 22)
        for c in chunks:
            self.assertEqual(len(parse_all(c)), 1)
            self.assertTrue(self.ok(f"(patch (put {c}))"), c[:60])

    def test_versions_and_drop(self):
        self.assertTrue(self.ok("(patch (put (state vip bool false)) (put (state cart (list CartItem) (list)) (ver 3))\n  (drop view:report (ver 2)) (drop route:/sales (ver 1)))"))

    def test_rejects_malformed_patches(self):
        bad = [
            "(patch (put (fn f () int pure 1))",            # unbalanced
            "(patch (put (widget x (col (text 1)))))",       # unknown node kind
            "(patch (put (fn f () int impure 1)))",          # bad effect
            '(patch (put (state s str "open)))',             # unclosed string
            "(patch (drop fn:f (ver x)))",                   # version is not an int
            "(patch)",                                       # empty patch
            "(put (state s int 0))",                         # missing (patch ...)
            "(patch (put (table t (id integer pk))))",       # not a column type
            "(patch (put (fn f () int (uses db disk) 1)))",  # unknown capability
        ]
        for b in bad:
            self.assertFalse(self.ok(b), b)


class Render(unittest.TestCase):
    def test_render_inventory(self):
        rt = Runtime(load())
        rt.db.execute("INSERT INTO products (name, price, stock) VALUES ('Yerba', 2500.0, 2)")
        html = Renderer(rt).render_view("inventory")
        self.assertIn("<h1>Inventory</h1>", html)
        self.assertEqual(html.count("Yerba"), 2, "product should appear in the full list and in low stock")
        self.assertIn('data-bind="new_name"', html)

    def test_render_sales_registers_actions(self):
        r = Renderer(Runtime(load()))
        html = r.render_view("sales")
        self.assertIn("Total: 0", html)
        self.assertEqual([a[0] for a in r.actions], ["add_to_cart", "checkout"])


class Server(unittest.TestCase):
    def test_end_to_end_over_http(self):
        from migja.server import serve
        tmp = pathlib.Path(tempfile.mkdtemp())
        try:
            g = load()
            _, deps = check(g)
            gp = tmp / "app.migja.json"
            g.save(gp, deps)
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            ready = threading.Event()
            t = threading.Thread(target=serve, args=(gp, tmp / "app.db", tmp / "log.jsonl", port, ready), daemon=True)
            t.start()
            self.assertTrue(ready.wait(10))
            base = f"http://127.0.0.1:{port}"

            def post(ev):
                req = urllib.request.Request(base + "/_event", json.dumps(ev).encode(), {"Content-Type": "application/json"})
                return json.loads(urllib.request.urlopen(req, timeout=10).read())

            page = urllib.request.urlopen(base + "/", timeout=10).read().decode()
            self.assertIn("<h1>Inventory</h1>", page)
            post({"path": "/", "kind": "bind", "state": "new_name", "value": "Yerba"})
            post({"path": "/", "kind": "bind", "state": "new_price", "value": "2500"})
            post({"path": "/", "kind": "bind", "state": "new_stock", "value": "7"})
            res = post({"path": "/", "kind": "act", "act": 0})
            self.assertEqual(res["errors"], [])
            self.assertIn("Product added", res["msgs"])
            self.assertIn("Yerba", res["html"])
            report = urllib.request.urlopen(base + "/report", timeout=10).read().decode()
            self.assertIn("<h1>Sales</h1>", report)
            ready.httpd.shutdown()
            ready.httpd.server_close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
