# Migja grammar v0.1 (draft)

Status: draft for Phase 0, step 1. Every keyword below is subject to the token measurement in `benchmark/results/grammar-tokens.md`.

## 1. Program model

A program is a graph of **nodes**. Each node is one top-level S-expression. A node's ID is `kind:name` (for example `fn:checkout`). The engine stores the graph in `app.migja.json` together with each node's revision number, content hash and dependency edges; the model never edits that file directly.

There are six node kinds:

| Kind | Form | Purpose |
| :--- | :--- | :--- |
| `table` | `(table NAME COL+)` | SQLite table |
| `type` | `(type NAME FIELD+)` | Record type |
| `state` | `(state NAME TYPE EXPR)` | Reactive state with an initial value |
| `fn` | `(fn NAME (PARAM*) TYPE EFFECT BODY+)` | Function or event handler |
| `view` | `(view NAME UI)` | Piece of UI |
| `route` | `(route PATH VIEW)` | URL path to view |

```text
COL    := (NAME TYPE MOD*)        MOD := pk | auto | unique | (default LIT) | (ref TABLE)
FIELD  := (NAME TYPE)
PARAM  := (NAME TYPE)
EFFECT := pure | (uses CAP+)      CAP := db | state | ui | http
TYPE   := int | float | str | bool | date | nil | (list TYPE) | (opt TYPE) | TYPE_NAME | TABLE_NAME
```

A table name used as a type means one row of that table. Keep nodes small: a large screen is split into several `view` nodes composed with `show`, so an edit only rewrites the node it touches.

## 2. Expressions

The body of a `fn` is a sequence of expressions; the last one is the result.

| Form | Meaning |
| :--- | :--- |
| `12` `1.5` `"text"` `true` `false` `nil` | Literals |
| `x` `x.qty` | Name, field access |
| `(let NAME EXPR)` | Bind a name for the rest of the sequence |
| `(set STATE EXPR)` | Write a state node (needs `state`) |
| `(do EXPR+)` | Sequence; value of the last |
| `(if C A B)` | Conditional |
| `(match E (PAT EXPR)+)` | Pattern match. `PAT := LIT \| _ \| nil \| (some x) \| (ok x) \| (err x)` |
| `(fn (NAME*) EXPR)` | Anonymous function; parameter types are inferred |
| `(map L F)` `(filter L F)` `(acc L INIT F)` | Collections |
| `(rec (NAME EXPR)+)` `(list EXPR*)` | Record and list constructors |
| `(ok E)` `(err E)` `(try E)` | Explicit errors; `try` unwraps `ok` or returns the `err` |
| `(NAME ARG*)` | Call a `fn` node or a builtin |

Operators are calls: `+ - * / % = != < <= > >= and or not`.
Builtins: `len first push str round today now contains`. `str` converts and concatenates its arguments. `(round X)` gives an int; `(round X N)` gives a float with N decimals, so use `(round (* total 1.1) 2)` for money. `(contains TEXT PART)` is true when TEXT includes PART, ignoring case; it works inside `where`. `first` returns `(opt T)`: unwrap it with `(match ... (nil ...) ((some x) ...))`. `today` returns a `date`, stored as `YYYY-MM-DD` text.

`fn` nodes may call themselves, so the core is Turing-complete.

## 3. Effects

Each effect form is only allowed inside a `fn` whose `EFFECT` lists its capability. The checker rejects anything else with `E_CAPABILITY_DENIED`.

| Capability | Forms |
| :--- | :--- |
| `db` | `(query TABLE CLAUSE*)` `(insert TABLE REC)` `(update TABLE (where E) REC)` `(delete TABLE (where E))` |
| `state` | `(set STATE EXPR)` |
| `ui` | `(go PATH)` `(msg EXPR)` |
| `http` | `(fetch URL)` |

```text
CLAUSE := (where E) | (order NAME desc?) | (limit N) | (group NAME+) | (fields (NAME E)+)
```

Inside `where`, `fields` and the `REC` of `update`, the table's column names are in scope and shadow other names (an unknown name there is reported as `E_DB_COL_NOT_FOUND`). The `REC` of `insert` is evaluated outside the table, since there is no row yet. `fields` may use `count sum avg min max`. `query` returns a list of records, `insert` returns the new ID, `update` and `delete` return the number of rows.

Views may also call `query`: a view re-reads its queries when the tables they read change.

## 4. UI

| Form | Meaning |
| :--- | :--- |
| `(col UI+)` `(row UI+)` | Vertical and horizontal layout |
| `(text EXPR STYLE?)` | Text. `STYLE := title \| section \| bold \| small` |
| `(button EXPR (on CALL) danger?)` | Button; `CALL` is a call to a `fn` node; `danger` shows it in red |
| `(input STATE)` `(number STATE)` `(check STATE)` | Inputs bound to a state node |
| `(select STATE EXPR)` | Dropdown; `EXPR` yields records with `value` and `label` |
| `(grid EXPR (cols NAME+) ACTION*)` | Table of records. `ACTION := (action LABEL (fn (r) CALL))` adds a button to every row; `r` is that row |
| `(each EXPR (fn (x) UI))` | Repeat UI per item |
| `(when EXPR UI)` | Conditional UI |
| `(link EXPR PATH)` | Navigation link |
| `(show VIEW)` | Embed another view node |

Every expression in a view is reactive: it re-evaluates when the state or tables it reads change.

## 5. Patches

The model changes the program only through a patch:

```lisp
(patch
  (put NODE)              ; add a node, or replace one you have read
  (drop ID))              ; delete a node you have read
```

You never write versions. The tool remembers the version of every node you read with `migja query nodes`; when you `put` an existing node it checks that nobody changed it since your read. Replacing or dropping a node you have not read fails with `E_NOT_READ`: query it first. A node changed since your read fails with `E_STALE_VER`: query it again. A patch applies atomically: if any operation fails the check, nothing is written.

Diagnostics may carry a `fix` (a typed repair plan, such as renaming a misspelled column or adding a missing capability). The tool can apply it for you with `migja patch --fix`; you only rewrite what no plan covers.

Tools and scripts without a session may still write `(put NODE (ver N))` and `(drop ID (ver N))`.

## 6. Queries

`migja query summary` returns one line per node:

```text
fn cart_total (items (list CartItem)) float pure r1
view sales -> cart_total checkout add_to_cart nav r3
```

`migja query nodes ID+` returns the full source of those nodes with their revisions.
