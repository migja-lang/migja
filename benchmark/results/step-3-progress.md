# Step 3 progress: automatic versions and typed repair plans (2026-12-02)

Two pieces the pilot needs before generating data.

## Automatic versions

The model no longer writes `(ver N)`. A `Session` (`proto/migja/graph.py`) records the version of every node the agent reads; `(put NODE)` on an existing node is checked against that read. Stale-edit protection is unchanged:

| Situation | Result |
| :--- | :--- |
| Replace a node read at its current version | Applied, version bumped |
| Replace a node never read | `E_NOT_READ`: query it first |
| Replace a node someone changed after the read | `E_STALE_VER`: query it again |
| Same node written twice in one patch | `E_BAD_PATCH` (seen from base Qwen3-8B) |
| `(put X)` plus `(drop X)` in one patch | `E_BAD_PATCH` with a repair plan that removes the drop (seen from base Qwen3-8B under GBNF) |

CLI: `migja nodes ... --session FILE` and `migja patch ... --session FILE`. Explicit `(ver N)` still works for scripts without a session.

## Typed repair plans (from Zero)

Diagnostics now carry a `fix` when the checker knows one: rename a misspelled name, column, field or function (`E_UNKNOWN_NAME`, `E_DB_COL_NOT_FOUND`, `E_UNKNOWN_FIELD`, `E_UNKNOWN_FN`), or drop a redundant `drop`. `repair_patch` applies them to the rejected patch, including on nodes the patch broke without touching, and the result goes through the checker again. CLI: `migja patch --fix`.

Corrected 2026-12-02 after an external review: (1) a rename is only proposed when one candidate is clearly closer than the next (the first version took the top match even on near ties); (2) missing capabilities are reported with an `add_capability` suggestion but **never applied automatically**, since granting an effect is a decision, not a typo (the first version did apply it, which defeated the capability check).

## Base Qwen3-8B preview, rerun

Same 5 requests and prompt as in step 1 (`preview-constrained-v2.md`), with sessions and repair plans on. One attempt, no model repair loop.

| | Step 1 | Now |
| :--- | :---: | :---: |
| Spec only, passes check | 0/5 | 1/5 — **false positive**: it added an unused `vip` state and left the screen unchanged, so it passes the checker but does none of the task |
| Spec + GBNF, passes check | 0/5 | 1/5 (after a repair plan) |

Correction 2026-12-02: passing the checker is not passing the task. The checker validates types and references, not intent; only the behavioral verifiers in `benchmark/tasks/` decide whether a task is done. Read these numbers as "patches that are well-formed", not as progress on the tasks.

The `(ver N)` errors are gone (they were 10/10). What remains is semantic: calling a function the patch does not define, an inline handler, a new required column not added to the insert, a grid column a query no longer has. Those are what training and the model's own repair round have to fix. Five requests are a signal, not a measurement.

Tests: 48 pass (`proto/tests/test_oracle.py`).

## Next

The procedural data generator (apps + typed mutations from the oracle, requests written by local `qwen3-coder:30b` in the owner's style), then the 500-example pilot.
