# REACT stack — reference solutions & seeded bugs report

Stack: React + Vite frontend, FastAPI backend (`benchmark/apps/react/`).
Validated with `benchmark/tasks/run_task.py --stack react`.

- `--all --solution` → **39/39 pass** (`benchmark/runs/after-react.json`).
- `--all` (seeded, no solution) → **0/39 pass**; every repair fails its base/task
  checks with the bug seeded, every other task fails its own checks on the
  unmodified reference app (`benchmark/runs/seeded-react.json`).

Each solution is applied to the reference app (for repairs, after the seed) and
edits only what the task needs. Backend changes (new tables/endpoints) go in
`server.py`; UI changes in `src/App.jsx`.

## Implementation note (not a dispute)
Five screens are reached in their test with `nav_to(...)` immediately followed by
a read that does **not** auto-wait (`table_rows` or `product_select`): C03, C04,
C05, C07, C11. A client-side `<Link>` navigates instantly, so the screen's async
`fetch` has not resolved when the table/select is read, and the read fails. The
base checks avoid this because they use `page.goto(...)` (a full load) before such
reads. To match that behaviour, the new nav link for these five screens is a plain
`<a href>` (full page load) instead of a React-Router `<Link>`, and the SPA
fallback route serves the path on reload. All other new screens keep `<Link>`
because their tests use the polling helpers (`wait_rows`) or auto-waiting actions.

Screens read by a direct `page.goto(<new path>)` on reload (C01, C02, C05, C08,
C10, C11, plus the anchor screens C03/C04/C07) include a catch-all
`@app.get("/{full_path:path}")` fallback so FastAPI serves `index.html` for the
SPA route; API routes and the `/assets` mount are registered first and keep
priority.

## Task table

| ID | passes with solution | seeded/unsolved fails | notes |
| :-- | :-- | :-- | :-- |
| C01 | yes | yes | `/suppliers` screen; `suppliers` table + GET/POST; SPA fallback for reload |
| C02 | yes | yes | `/customers`; sorted by name; empty-email → "Email required", not saved |
| C03 | yes | yes | `/daily`; `GROUP BY day` sum(total)+count, newest first; anchor nav |
| C04 | yes | yes | `/top`; `SUM(qty)` per product, top 5 desc; anchor nav |
| C05 | yes | yes | `/restock`; adds qty to stock; anchor nav so product select is populated |
| C06 | yes | yes | categories table + `/categories`; product category select; `category` column via LEFT JOIN |
| C07 | yes | yes | `/out`; filters stock==0; anchor nav |
| C08 | yes | yes | `/expenses`; expenses table; day=today; "Total expenses: X" |
| C09 | yes | yes | `search` input filters main table by name (case-insensitive) |
| C10 | yes | yes | `/notes`; notes table; newest first (`ORDER BY id DESC`) |
| C11 | yes | yes | `/orders`; order table; Receive adds stock once (idempotent server-side); anchor nav |
| C12 | yes | yes | "Products: N" and "Stock value: X" (sum price×stock) above inventory |
| E01 | yes | yes | VIP checkbox → 10% off total and saved total (rounded) |
| E02 | yes | yes | tiered discount: 5% over 10000, 10% over 50000 (display + saved) |
| E03 | yes | yes | reject price≤0 or stock<0 → "Invalid product", not saved |
| E04 | yes | yes | cart `subtotal` column = qty×price |
| E05 | yes | yes | "Clear cart" empties the cart |
| E06 | yes | yes | per-line "Remove" button |
| E07 | yes | yes | re-adding a product merges qty on the line, capped at stock |
| E08 | yes | yes | "Delete empty" → DELETE products WHERE stock=0 |
| E09 | yes | yes | product select + `edit_price` + "Update price"; sale_items keep old price |
| E10 | yes | yes | report `items` column = sum of sale line qtys |
| E11 | yes | yes | `low_limit` input (default 5) drives the low-stock table |
| E12 | yes | yes | `payment` select (cash/card) stored on `sales`, shown in report |
| R01 | yes | yes | bug: checkout omits the stock UPDATE; fix restores it |
| R02 | yes | yes | bug: add-to-cart drops the `q > stock` guard; fix restores it |
| R03 | yes | yes | bug: total sums price, not qty×price; fix restores qty×price |
| R04 | yes | yes | bug: low stock uses `<= 5`; fix restores `< 5` |
| R05 | yes | yes | bug: report `ORDER BY day ASC`; fix restores `DESC` |
| R06 | yes | yes | bug: add() drops `setName('')`; fix restores it |
| R07 | yes | yes | bug: checkout saves `total = 0`; fix restores the sum |
| R08 | yes | yes | bug: `price` column renamed to `unit_price` in the table definition only (app breaks); fix renames back |
| R09 | yes | yes | bug: checkout drops the empty-cart guard; fix restores it |
| R10 | yes | yes | bug: `name TEXT UNIQUE` loses `UNIQUE`; fix restores it |
| R11 | yes | yes | bug: sale_items stores qty×price as unit price; fix stores unit price |
| R12 | yes | yes | bug: checkout drops `setCart([])`; fix restores it |
| U01 | yes | yes | "volverse socio" ⇄ "cancelar sociedad" toggle, red when active, state persisted via `app_state` |
| U02 | yes | yes | per-product "destacar producto" button; `featured` flag persisted; shows "5%"; prices unchanged |
| U03 | yes | yes | 10% service fee on the sale subtotal (display + saved); base checkout/report skipped by the task |

## DISPUTES

None. Every solution passes its task with `--solution`, and every task fails in
the seeded/unsolved state, so no check appeared wrong or to demand something the
request did not state.
