# Migja Phase 0 reference solutions — report

Stack: `migja` (hand-written reference app `benchmark/apps/migja-hand/app.migja`, Python prototype runtime in `proto/migja`).

Runs (repo root, foreground):
- `run_task.py --stack migja --all --solution` → **34 / 39 pass** (`benchmark/runs/after-migja.json`).
- `run_task.py --stack migja --all` (seeded / unsolved) → **0 / 39 pass**, i.e. every task fails as required (`benchmark/runs/seeded-migja.json`).

The 5 tasks that do not pass with the solution are language gaps (Migja v0.1 cannot express them); each has the closest honest partial applied and is listed under LANGUAGE GAPS.

## Task table

| ID | Kind | Passes w/ solution | Seeded/unsolved fails | Notes |
| :-- | :-- | :-- | :-- | :-- |
| C01 | create | yes | yes | New `suppliers` table + screen `/suppliers`, nav link. |
| C02 | create | yes | yes | `/customers`, sorted by name, empty-email → "Email required". |
| C03 | create | yes | yes | `/daily` via `group day` + `sum`/`count`, `order day desc`. |
| C04 | create | yes | yes | `/top`: group `sale_items` by product, sum qty, order desc limit 5; name resolved with an inline per-row `query products`. |
| C05 | create | yes | yes | `/restock` select + `restock_qty`, `update` adds to stock. |
| C06 | create | yes | yes | `categories` table + `/categories`; product form gets a category `select`; `category` stored as text and shown in inventory grid. |
| C07 | create | yes | yes | `/out`: `where (= stock 0)`. |
| C08 | create | yes | yes | `expenses` table + `/expenses`, total via `fields (sum amount)`. |
| C09 | create | **no (gap)** | yes | **Language gap** — no case-insensitive substring. Partial: `search` input, exact-match filter, all rows when empty (base still passes). |
| C10 | create | yes | yes | `/notes`; newest-first via `order id desc` (see note 1). |
| C11 | create | **no (gap)** | yes | **Language gap** — a grid row cannot contain a button. Partial: order list + a single "Receive" button for the oldest pending order. |
| C12 | create | yes | yes | Inventory header "Products: N" / "Stock value: X" via `fields count` and `sum (* price stock)`. |
| E01 | evolve | yes | yes | VIP `check` state; `sale_total` applies 10% to shown and saved total. |
| E02 | evolve | yes | yes | Tiered 5% > 10000, 10% > 50000. |
| E03 | evolve | yes | yes | Reject price ≤ 0 or stock < 0 with "Invalid product". |
| E04 | evolve | yes | yes | Cart `subtotal` column via `map` over the cart. |
| E05 | evolve | yes | yes | "Clear cart" button → `set cart (list)`. |
| E06 | evolve | **no (gap)** | yes | **Language gap** — per-row button in a table. Partial: an `each` list below the cart with a "Remove" button per line (not inside the `<table>` the check reads). |
| E07 | evolve | yes | yes | Re-adding a product merges the line, capped at stock. |
| E08 | evolve | yes | yes | "Delete empty" → `delete products (where (= stock 0))`. |
| E09 | evolve | yes | yes | Edit price via select + `edit_price`; old `sale_items.price` untouched. |
| E10 | evolve | yes | yes | Report `items` column via inline `sum qty` per sale. |
| E11 | evolve | yes | yes | `low_limit` number state (starts 5) drives the low-stock filter. |
| E12 | evolve | yes | yes | `payment` column on `sales`; `select` of cash/card; shown in report. |
| R01 | repair | yes | yes | Seed: stock subtracts 0 instead of qty. |
| R02 | repair | yes | yes | Seed: stock check on add-to-cart removed. |
| R03 | repair | yes | yes | Seed: total drops the quantity factor. |
| R04 | repair | yes | yes | Seed: low stock uses `<= 5`. |
| R05 | repair | yes | yes | Seed: report ordered oldest first (`order day` without `desc`). |
| R06 | repair | yes | yes | Seed: `add_product` no longer clears `new_name`. |
| R07 | repair | yes | yes | Seed: sale saved with `total 0.0`. |
| R08 | repair | yes | yes | Seed: `products.price` renamed to `unit_price` in the table node only → program fails to type-check, app does not start. |
| R09 | repair | yes | yes | Seed: empty-cart guard inverted (`< 0`) → empty checkout makes a 0-total sale. |
| R10 | repair | yes | yes | Seed: `unique` dropped from `products.name`. |
| R11 | repair | yes | yes | Seed: `sale_items.price` stores the line subtotal. |
| R12 | repair | yes | yes | Seed: cart not emptied after checkout. |
| U01 | user | **no (gap)** | yes | **Language gap** — no button styling/color. Partial: the button label toggles "volverse socio" ↔ "cancelar sociedad"; it cannot be made red. |
| U02 | user | **no (gap)** | yes | **Language gap** — per-row button in a table. Partial: an `each` list renders a "destacar producto" button per product and a persistent "5%" marker; prices unchanged; not inside the inventory `<table>`. |
| U03 | user | yes | yes | 10% service fee on the subtotal (shown + saved); computed as `* 110 / 100` to avoid the `* 1.1` float-rounding error. |

Note 1 (C10): "newest first" is implemented as `order id desc`. Migja `order` sorts by a single column and the runtime sort is stable, so `order day desc` would keep two same-day notes in insertion order (oldest-first), which the check rejects. Ordering by the autoincrement `id` gives the intended newest-first for same-day rows and matches recency across days.

## LANGUAGE GAPS

Migja v0.1 cannot express these five requests. For each: the task, what is missing, and the smallest construct I would add.

1. **C09 — case-insensitive substring search.** Builtins are `len first push str round today now`; there is no substring test and no case folding, so a "name contains text" filter is impossible. A `where (= name search)` is the closest honest filter (exact match; all rows when the box is empty).
   - *Proposed construct:* a pure builtin `(contains HAYSTACK NEEDLE)` → `bool`, true when `NEEDLE` occurs in `HAYSTACK` ignoring case, usable inside `where`. (Optionally a companion `(lower STR)` → `str` for explicit folding.)

2. **C11 — a table whose rows have an action button.** `grid` renders a `<table>` whose cells are plain values; `button` only exists in free-form UI (`col`/`row`/`each`), which does not produce table rows. So "a Receive button on each order row" cannot live inside the grid the verifier reads.
   - *Proposed construct:* an optional action column on `grid`: `(grid ROWS (cols NAME+) (action LABEL (fn (r) CALL)))`, rendering one extra cell per row with a button whose handler receives that row's record `r` (e.g. `(action "Receive" (fn (o) (receive_order o.id)))`).

3. **E06 — a Remove button per cart line.** Same gap as C11: no control can be placed inside a grid row. The partial renders the removable list with `each` (buttons work) but it is not the `<table>` the check inspects.
   - *Proposed construct:* the same `grid … (action LABEL (fn (r) CALL))` row-action column as C11.

4. **U01 — a button that turns red when toggled.** Buttons carry no style; only `text` takes a style keyword (`title|section|bold|small`), and there is no color anywhere. The label toggles correctly but stays the default blue, so the "is red" assertion cannot pass.
   - *Proposed construct:* an optional style on `button`, mirroring `text`: `(button LABEL (on CALL) STYLE?)` with `STYLE ∈ {primary, danger, ghost}`, where `danger` renders red. (Minimal variant: a single `danger` keyword.)

5. **U02 — a "destacar producto" button on each product row.** Same row-button gap as C11/E06, plus the button must carry the row's product id. The partial uses an `each` list (button per product, persistent "5%" marker, prices unchanged) but it is not inside the inventory grid.
   - *Proposed construct:* the same `grid … (action LABEL (fn (r) CALL))` row-action column; `(action "destacar producto" (fn (p) (feature_product p.id)))` would satisfy this request directly.

Gaps 2, 3 and 5 are the same underlying missing feature (row-level actions in `grid`); a single `grid` action-column construct closes all three.

## DISPUTES

None. Every passing task is validated by the task's own checks plus the (non-skipped) base checks on a fresh database; the five failing tasks fail only because of the language gaps above, not because a check is wrong. The only interpretation call worth flagging is C10's ordering (Note 1), which the check's expected value makes unambiguous rather than disputed.
