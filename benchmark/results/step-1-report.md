# Step 1 report: Migja-lite and its oracle (2026-12-01)

## Check

The 3-screen Inventory + Sales app written by hand in Migja passes `migja check` and runs in the browser (`step-1-inventory.png`, `step-1-sales.png`, `step-1-report.png`). **Step 1 passes.**

## What exists

| Piece | Where | Evidence |
| :--- | :--- | :--- |
| Grammar v0.1 (6 node kinds) | `spec/grammar-v0.1.md` | 1,442 tokens, under the 3,200 cap |
| Reference app | `benchmark/apps/inventory.migja` | 22 nodes, 663 tokens canonical |
| Oracle: graph store, checker, interpreter, renderer, server | `proto/migja/` | 34 tests pass, 18 of them rejection cases |
| GBNF grammar | `grammars/migja.gbnf` | Accepted by llama.cpp b12900; accepts all 22 reference nodes and rejects 9 malformed patches (pure-Python Earley check in `proto/migja/gbnf.py`) |
| Diagnostics | `proto/migja/diagnostics.py` | Worst case measured at 84 Qwen tokens (limit 120) |

## Token measurements

`grammar-tokens.md`. Migja patch for "add a VIP discount": 304 tokens, against 348 for JSON Patch with the node as a string and 462 with the node as JSON arrays. After the keyword changes every keyword is one token in the position where it appears.

## Keyword decisions (P0-3b)

`keyword-probabilities.md` scores each candidate with base Qwen3-8B. Three of the six "2-token" keywords were an error in the earlier measurement: `pure`, `bold` and `muted` never appear right after `(`, and after a space they are already one token.

| Keyword | Decision | Reason |
| :--- | :--- | :--- |
| `fold` | **→ `acc`** | Most probable (−7.27 vs −9.01) and one token instead of two |
| `none` | **→ `nil`** | Most probable both as a pattern and as a value/type, one token |
| `muted` | **→ `small`** | Most probable (−10.35 vs −13.55) |
| `some` | keep | Most probable even with two tokens; `val` is 1.43 lower |
| `bold` | keep | Most probable by 4.5 |
| `pure` | keep, against the measurement | `const` scored 0.85 higher, but in most languages it means an immutable binding, not an effect-free function. A small probability gain is not worth a misleading name |

Limits: 2–3 snippets per keyword, base model without the spec in context. Fine-tuning will teach whatever spelling we pick, so this matters most for the zero-shot configurations (C1, C7).

## Preview: base Qwen3-8B writing patches

`preview-constrained.md`. Not the acid test: 5 requests, one attempt, no repair loop, full spec and app in the prompt (~2,270 tokens).

| | Spec only | Spec + GBNF |
| :--- | :---: | :---: |
| Parses | 5/5 | 5/5 |
| Passes check | **0/5** | **0/5** |
| Output tokens | 83–275 | 83–131 |
| Time per patch | 0.6–2.4 s | 0.7–1.0 s |

What went wrong, in order of frequency:

1. **Forgot `(ver N)` on replaced nodes: 10/10.** With the versions filled in by hand the patches still fail, so this is not the only problem.
2. **Changed one node and left its dependencies out: 3/5.** It called `delete_zero_stock` without defining it; added a `category` column without updating the insert; used a `vip` state without declaring it.
3. **Wrote forms the language does not have: 2/5.** An inline `(fn ...)` as a button handler, and `(check (state is_vip) "VIP")` with an inline state and a label.

Conclusions:

- **Syntax is not the problem for this model; semantics is.** The output parsed every time even without the grammar, so GBNF added nothing on this sample. It may still matter for a fine-tuned or smaller model; keep it as configuration C3 and measure it.
- **The zero-shot base model is far from usable.** It produced 0/5 working patches. This is the configuration C1 measures and it supports the thesis that training is needed, but it also means the specialist has a lot to learn.
- **Every failure got a precise diagnostic**, and after this step the hints name the fix (for example "Add the node in the same patch: (put (fn delete_zero_stock ...))"). Whether the model can repair from them in 1–2 rounds is the next thing to measure.
- **Open design question:** `(ver N)` was forgotten every time. Options: (a) keep it and let training teach it; (b) make it optional, so `put` replaces when the node exists and the version is only checked when given. Option (b) costs fewer tokens and errors but weakens stale-edit protection. Decide with pilot data in step 3, not now.

## Next

Step 2: the same app in HTML/JS + Python + SQLite and the hand-written task suite with automated verifiers for both stacks.
