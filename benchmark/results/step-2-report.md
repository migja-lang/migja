# Step 2 report: baseline apps and the evaluation suite (2026-12-01)

## Check

"A reference solution for every task passes its verifier" — now in three stacks instead of two.

| Stack | Reference solutions pass | Seeded or unsolved state fails |
| :--- | :---: | :---: |
| HTML/JS + FastAPI | **39/39** | 39/39 |
| React + FastAPI | **39/39** | 39/39 |
| Migja | **39/39** (34/39 before the language fixes below) | 39/39 |

Runs: `benchmark/runs/after-*.json` and `seeded-*.json` (not committed; regenerate with `run_task.py --all`). **Step 2 passes in all three stacks.**

## What exists

- Three reference apps that pass the same contract: `benchmark/apps/{migja-hand,vanilla,react}`.
- 39 tasks (12 create, 12 evolve, 12 repair, 3 written by the project owner) with stack-agnostic checks: `benchmark/tasks/tasks.py`.
- 12 seeded bugs and 39 reference solutions per stack: `benchmark/tasks/{seeds,solutions}/<stack>/`, each with a `REPORT.md` by the agent that wrote them.
- Runner and edit applier: `benchmark/tasks/run_task.py`, `benchmark/tasks/apply.py`.

**Do not train on any of this.** The tasks, checks, seeds and solutions are the exam.

## Cost of writing the reference material (frontier model, one run per stack)

| Stack | Credits | Time |
| :--- | ---: | ---: |
| HTML/JS | 49.1 | 35 min |
| React | 46.4 | 45 min |
| Migja | 42.6 | 34 min |

Same order of magnitude in all three stacks; with one run each, the differences are noise.

## Size of the changes (early signal for the thesis)

**Correction (2026-12-02).** The first version of this section measured the Migja solutions as text diffs (old + new) on `app.migja`, the same way as HTML/JS and React. That is not the Migja protocol: a model writing Migja emits `(patch (put NODE))` with every changed node in full. An external review caught it. The numbers below measure the real patch for Migja (`benchmark/measure_migja_patches.py`) and search/replace blocks (old + new) for the other two stacks, which is the protocol the acid test gives them.

| Tasks | Migja real patch | HTML/JS | React | HTML/JS ÷ Migja | React ÷ Migja |
| :--- | ---: | ---: | ---: | ---: | ---: |
| Create (12) | 2,284 | 7,760 | 7,352 | 3.4x | 3.2x |
| Evolve (12) | 1,975 | 5,015 | 2,523 | 2.5x | **1.3x** |
| Repair (12) | 943 | 408 | 403 | **0.4x** | **0.4x** |
| Owner's (3) | 886 | 2,201 | 1,020 | 2.5x | 1.2x |
| **All 39** | **6,088** | 15,384 | 11,298 | **2.5x** | **1.9x** |

(The retracted text-diff figures were 4,435 for Migja, 3.5x and 2.5x.)

What this means:

- **Creating** screens and features is where Migja is clearly smaller: about 3x in both stacks.
- **Evolving** existing code is only 1.3x smaller than React.
- **Repairs cost Migja about 2.3x more** than the other stacks: a one-token bug fix forces the model to rewrite the whole node (median 76 tokens against 24–28). Rewriting whole nodes penalizes small edits.
- Against React the overall advantage is 1.9x, below the 3x gate and close to the 1.5x kill line. This is what the model writes; what it reads and its retries are measured in step 4.

Two design responses to test before training: smaller nodes (split large `fn` and `view` nodes), and a sub-node edit form for small changes. Either changes the training format, so it has to be decided before the dataset is generated.

Limits: these solutions were written by a frontier model with full knowledge of each stack, not by the model we will train. They measure what a change costs to write, not what the model has to read before writing it, and not the retries. The thesis is measured on tokens-to-success in step 4.

## Language gaps found and closed (Migja v0.1)

| Tasks | Was missing | Added |
| :--- | :--- | :--- |
| C11, E06, U02 | A table row could not hold a button | `(grid ROWS (cols NAME+) (action LABEL (fn (r) CALL))*)`: a button per row whose handler receives the row |
| C09 | No text search | `(contains TEXT PART)`: case-insensitive, usable in `where` |
| U01 | Buttons had no style | `(button LABEL (on CALL) danger)` |
| U03 | `6500 * 1.1` gives `7150.000000000001` | `(round X N)` with decimals; money is rounded explicitly, no hidden rounding |

Each keyword was measured first: `contains`, `action` and `danger` are one Qwen token where they appear. The five blocked Migja solutions were rewritten with the new constructs and pass; the U01 solution stores the partner status in the database, as agreed.

## Verifier fix found while validating

The React agent noticed that five tasks read a new screen right after clicking its link, before a client-side router had loaded the data. HTML/JS and Migja load the page fully, so they were not affected. Fixed in the verifier (wait for network idle after navigation, and brief polling for tables and selects). All three stacks were rerun after the fix with the same results.

## Ideas from the research still missing

- **Typed repair plans (Zero):** diagnostics carry a text hint, not a fix the agent can apply directly. This affects retries, which are part of tokens-to-success, so it goes in before step 4.
- **Agent guide bundled with the tool (Vow, Zero):** `migja skill`, planned for phase 1.
- **`migja explain`:** in the spec since day 1, not built yet.

## Next

Step 3: automatic versions in patches, the procedural generator, the pilot (about 500 examples, first Qwen3-8B adapter) and its gate.
