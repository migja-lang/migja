# Reference app contract (Inventory + Sales)

Every implementation of the reference app (Migja, vanilla HTML/JS + FastAPI, React + FastAPI) MUST follow this contract exactly. One stack-agnostic verifier (`benchmark/verify/verify_app.py`) drives the UI with Playwright and reads the SQLite file directly, so it tests behavior, never code.

## 1. How the verifier runs an app

Each app directory has a `bench.json`:

```json
{
  "build": [["npm", "install"], ["npm", "run", "build"]],
  "start": ["{python}", "server.py"],
  "env": {"PORT": "{port}", "DB_PATH": "{db}"}
}
```

- `build` (optional): commands run once in the app directory before the first start.
- `start`: command that serves the app on `127.0.0.1:{port}` and stores all data in the SQLite file `{db}`. It must create the schema if the file is empty. It must bind to 127.0.0.1 only.
- Placeholders: `{python}` (the project venv's Python), `{port}`, `{db}`, `{root}` (repo root), `{appdir}`, `{work}` (a temporary directory for the run).
- The app must answer `GET /` with HTTP 200 within 60 seconds of starting.

## 2. Database (SQLite, exact names)

| Table | Columns |
| :--- | :--- |
| `products` | `id` integer primary key autoincrement, `name` text unique, `price` real, `stock` integer default 0 |
| `sales` | `id` integer primary key autoincrement, `day` text (`YYYY-MM-DD`, local date), `total` real |
| `sale_items` | `id` integer primary key autoincrement, `sale` integer → `sales.id`, `product` integer → `products.id`, `qty` integer, `price` real |

## 3. Screens

All screens show three navigation links with the exact texts **Inventory** (`/`), **Sales** (`/sales`) and **Report** (`/report`).

### `/` Inventory
- Heading (`h1`) **Inventory**.
- First table: all products ordered by name, header cells exactly `name`, `price`, `stock`.
- Heading (`h2`) **Low stock**, then a second table with products whose stock is below 5, header cells `name`, `stock`.
- Three inputs with placeholders exactly `new_name` (text), `new_price` (number), `new_stock` (number), and a button **Add**.
- **Add** inserts the product, clears the `new_name` input, shows the message **Product added** and refreshes both tables. A duplicate name must not create a row.

### `/sales` New sale
- Heading (`h1`) **New sale**.
- One `<select>` whose first option has an empty value and whose other options have the product `id` as value and the product name as label.
- A number input with placeholder `pick_qty`, initial value `1`.
- Button **Add to cart**:
  - no product selected → message **Pick a product**;
  - quantity above the product's stock → message **Not enough stock**, cart unchanged;
  - otherwise appends a cart line (product, name, qty, unit price).
- Cart table with header cells `name`, `qty`, `price`.
- Text **Total: X** where X is the sum of qty × price of the cart lines, as a plain number (no thousands separators or currency sign).
- Button **Checkout**:
  - empty cart → message **Cart is empty**;
  - otherwise, in one transaction: insert a `sales` row (today, total), one `sale_items` row per cart line, subtract each qty from the product's stock; then empty the cart and show **Sale saved**.
- The cart lives in the page session; it does not need to survive a reload.

### `/report` Sales
- Heading (`h1`) **Sales**.
- Table of sales ordered by day, newest first, header cells `day`, `total`.

## 4. Messages

A message is any visible element whose text contains the exact message string, appearing within 3 seconds of the action. It may disappear later.
