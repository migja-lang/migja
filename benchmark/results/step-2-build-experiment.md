# Step 2 side experiment: a frontier agent builds the reference app in three stacks (2026-12-01)

Same model (Kiro Crew subagent, `claude-opus-4.8`), same brief, same contract (`benchmark/apps/CONTRACT.md`) and the same verifier (`benchmark/verify/verify_app.py`), one run per stack. Each agent stopped at 7/7 or after 15 verifier runs. The Migja agent could read only the language spec and use the CLI; it never saw the hand-written Migja app.

| Stack | Verifier | Verifier runs | Credits | Wall time | Source size (Qwen tokens) |
| :--- | :---: | ---: | ---: | ---: | ---: |
| React + FastAPI | 7/7 | 1 | 5.86 | 3 min 9 s | 2,594 |
| HTML/JS + FastAPI | 7/7 | 1 | 8.21 | 4 min 38 s | 2,818 |
| Migja, from the spec only | 7/7 | 4 (+7 `migja import`) | 37.6 | 20 min 24 s | 858 |
| Migja, hand-written (reference) | 7/7 | — | — | — | 722 |

Source size counts the hand-written files only (no `bench.json`, lock files, `node_modules` or build output). Credits and time are as reported by Kiro Crew; it does not report tokens.

## What the numbers say

- **The Migja app is about 3x smaller**: 858 tokens against 2,594 (React) and 2,818 (vanilla). That is the size a model has to write once and read on every later edit.
- **Building it cost the frontier agent 4.6–6.4x more credits and time.** This is the opposite of the thesis for a frontier model writing a language it has never seen.

## Why it cost more: two causes, only one is the language

1. **A bug in the Migja runtime (not the language).** When a response re-rendered the page while the verifier was typing into the quantity input, the runtime replaced the input element and the typed value was lost. The agent spent most of its 20 minutes diagnosing this and finally worked around it by resetting the quantity after each add. Reproduced afterwards without the workaround: 3 of 8 runs failed. Fixed in `proto/migja/server.py` (events are serialized and the page is updated in place, so the input being typed into keeps its value): 24 of 24 runs pass across the three Migja variants. The React and vanilla apps passed 5 of 5 repeated runs, so the verifier itself is not flaky.
2. **Learning a new language from the spec (the language).** 7 `migja import` runs and 6 type errors, all `E_TYPE_MISMATCH`: an `int` 0 as the start of a `float` total, using the result of `first` without unwrapping the `opt`, and `today` (a `date`) written into a `str` column. All were fixed from the diagnostics alone.

## Spec gaps the agent reported

- `first` returns `(opt T)`; the spec only implies it through the `(some x)` pattern.
- How a `date` is stored (`YYYY-MM-DD` text) is not stated.
- The runtime's input behavior was not documented (now fixed instead).

## Limits

One run per stack, so the credit and time differences are an order of magnitude, not a measurement. Part of the Migja cost is a bug that is now fixed; the experiment would have to be rerun to know the cost without it. Frontier models know React and FastAPI from training and Migja only from a 1,500-token spec, which is exactly the gap the specialist model is meant to close.
