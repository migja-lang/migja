# Vanilla stack — reference solutions report

Validated with `benchmark/tasks/run_task.py --stack vanilla` on Windows/PowerShell,
venv Python with fastapi/uvicorn/playwright.

- `--all --solution` → **39/39 pass** (`benchmark/runs/after-vanilla.json`).
- `--all` (repairs seeded, other tasks on the plain reference app) → **0/39 pass**,
  i.e. every task fails as required (`benchmark/runs/seeded-vanilla.json`).

Each solution is a minimal edit list on `benchmark/apps/vanilla`. Repair solutions
are applied after the seed and undo exactly the seeded bug. Feature solutions follow
the app's existing shape: server-rendered pages via `shell()`, interactions in
`static/app.js`, Pydantic request models, SQLite through `connect()`.

## Results

| ID | kind | passes w/ solution | seeded/unsolved fails | notes |
| :-- | :-- | :-- | :-- | :-- |
| C01 | create | yes | yes | `/suppliers` + suppliers table; add posts then re-renders the table from `/api/suppliers`. |
| C02 | create | yes | yes | `/customers`; list ordered by name; empty email → "Email required", not saved (client guard + server 400). |
| C03 | create | yes | yes | `/daily`; `SUM(total)`, `COUNT(*)` grouped by day, newest first. |
| C04 | create | yes | yes | `/top`; top 5 by `SUM(qty)` desc, name tie-break. |
| C05 | create | yes | yes | `/restock`; product select + `restock_qty`; `stock = stock + qty`; "Stock updated". |
| C06 | create | yes | yes | categories table + `products.category` column; category `<select>` on inventory; `category` column shown. |
| C07 | create | yes | yes | `/out`; `WHERE stock = 0`. |
| C08 | create | yes | yes | `/expenses` + expenses table; day = today; "Total expenses: X". |
| C09 | create | yes | yes | `search` input filters the main table by name (contains, case-insensitive); rows rebuilt from embedded data so hidden rows are not counted. |
| C10 | create | yes | yes | `/notes` + notes table; newest first (`ORDER BY id DESC`). |
| C11 | create | yes | yes | `/orders` + orders table; Receive sets `received` and adds qty to stock, idempotent (only when `pending`). |
| C12 | create | yes | yes | "Products: N" and "Stock value: X" (Σ price×stock), recomputed from DB per load. |
| E01 | evolve | yes | yes | VIP checkbox; 10% off total and saved sale; server rounds to 2 dp. |
| E02 | evolve | yes | yes | tiered: 5% over 10000, 10% over 50000 (strict `>`); display and saved total. |
| E03 | evolve | yes | yes | reject price ≤ 0 or stock < 0 with "Invalid product" before posting; stock 0 is valid. |
| E04 | evolve | yes | yes | cart `subtotal` column = qty×price. |
| E05 | evolve | yes | yes | "Clear cart" empties the in-page cart. |
| E06 | evolve | yes | yes | per-line "Remove" button splices that line and re-renders. |
| E07 | evolve | yes | yes | re-adding a product merges into its line, capped at stock, else "Not enough stock". |
| E08 | evolve | yes | yes | "Delete empty" deletes `WHERE stock = 0`, then refreshes. |
| E09 | evolve | yes | yes | product select + `edit_price` + "Update price"; updates `products.price` only, past `sale_items.price` untouched. |
| E10 | evolve | yes | yes | report `items` column = `SUM(qty)` per sale (LEFT JOIN). |
| E11 | evolve | yes | yes | `low_limit` input (default 5); low-stock table re-filtered live from embedded data. |
| E12 | evolve | yes | yes | `payment` select (cash/card) stored in `sales.payment`; shown in report. |
| U01 | user | yes | yes | "volverse socio" toggles to a red "cancelar sociedad"; state persisted in `app_state`, survives reload. |
| U02 | user | yes | yes | per-product "destacar producto" button; featured row shows "5%"; prices unchanged; `products.featured` persisted. |
| U03 | user | yes | yes | 10% service fee on the subtotal; base `checkout`/`report` checks skipped by the task. |
| R01 | repair | yes | yes | seed drops the stock-subtract on checkout; solution restores it. |
| R02 | repair | yes | yes | seed removes the `qty > stock` guard in `addToCart`; solution restores it. |
| R03 | repair | yes | yes | seed makes the cart total ignore qty (`+= price`); solution restores `+= qty*price`. |
| R04 | repair | yes | yes | seed changes low-stock to `<= 5` (server render); solution restores `< 5`. |
| R05 | repair | yes | yes | seed orders the report oldest first; solution restores `DESC`. |
| R06 | repair | yes | yes | seed drops the `new_name` clear after add; solution restores it. |
| R07 | repair | yes | yes | seed inserts sales with total 0; solution restores the computed total. |
| R08 | repair | yes | yes | seed renames `price`→`unit_price` in the products table definition only; GET / then 500s and never answers 200 (startup fails); solution renames it back. |
| R09 | repair | yes | yes | seed removes the empty-cart guard in both the client and the API, so an empty checkout creates a total-0 sale; solution restores both guards. |
| R10 | repair | yes | yes | seed drops `UNIQUE` on product name; solution restores it. |
| R11 | repair | yes | yes | seed stores qty×price as the `sale_items.price`; solution restores the unit price. |
| R12 | repair | yes | yes | seed stops clearing the cart after checkout; solution restores `CART = []`. |

## DISPUTES

None. Every task passes with its solution and fails in the seeded/unsolved state,
with no check that demands behaviour outside its request.

## Implementation notes (not disputes)

- **R09** is seeded as two edits (client guard in `checkout()` and the API guard in
  `create_sale`) because the described symptom — an empty checkout *creating* a
  total-0 sale — needs both the client to POST and the server to accept. A single
  guard removal would either be invisible to the UI checks (server-only) or stop
  short of creating the sale (client-only). Both guards together reproduce the bug
  and are caught by `base:cart_rules`.
- **E03** validates on the client (where the "Invalid product" message is shown and
  the POST is suppressed), matching where the task's check observes the behaviour.
- New feature state uses the SQLite file per the contract: new tables
  (`suppliers`, `customers`, `expenses`, `notes`, `orders`, `categories`, `app_state`)
  and added columns (`products.category`, `products.featured`, `sales.payment`) are
  created by `init_db` on first start; existing contract tables/columns are unchanged.
