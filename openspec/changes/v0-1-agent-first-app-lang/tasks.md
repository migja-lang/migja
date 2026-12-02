# Implementation Tasks — Migja v0.1

> **Closed 2026-12-02.** Phase 0 stopped before training: a compact-Python control (FastHTML) came within 1.09x of Migja on a 6-task sample, inside the 1.5x pivot line, and the owner chose to close instead of pivoting. See `benchmark/results/step-3-compact-control.md` and the README. Unchecked tasks below were not done.

## Phase 0: Acid Test in Python (Specialist vs Generalist, on RTX 4090)
Each step ends with a check. If the check fails, fix it before moving on; do not carry a broken step forward.

### Step 0 — Environment (1 day)
- [x] <!-- P0-1 --> Measure the real context budget and speed of `qwen3-coder:30b` and Qwen3-8B on the RTX 4090 (max `num_ctx` fully in VRAM, tok/s) <!-- file: benchmark/measure_vram.py -->
- [x] <!-- P0-2 --> Pick and verify the training stack on this machine (Unsloth native on Windows or via WSL2) with a 10-example dummy QLoRA run <!-- file: training/smoke_train.py -->
- Check: both models' numbers recorded; dummy adapter trains and loads. **Passed 2026-12-01** — see `benchmark/results/step-0-report.md`. Findings: the 30B works only at ~8K context (with flash attention + 8-bit KV); the 8B reaches its 40K maximum in under 12 GB; Unsloth runs natively on Windows.

### Step 1 — Migja-lite and its oracle (week 1)
- [x] <!-- P0-3a --> Grammar v0.1 draft: 6 node kinds, core forms, S-expression patch language with revision numbers; reference app; token measurement (spec 1,402 tokens, app 663) <!-- file: spec/grammar-v0.1.md, benchmark/results/grammar-tokens.md -->
- [x] <!-- P0-3b --> Keyword probability check: `fold`→`acc`, `none`→`nil`, `muted`→`small`; `some`, `bold`, `pure` kept <!-- file: benchmark/measure_keywords.py, benchmark/results/keyword-probabilities.md -->
- [x] <!-- P0-4 --> Python oracle: graph store with revisions, patch apply, static checker, `fn` interpreter, renderer to HTML + SQLite, stable-code JSON diagnostics <!-- file: proto/migja/ --> — 30 tests pass; worst diagnostic measured at 84 Qwen tokens (limit 120)
- [x] <!-- P0-5 --> Export the grammar as GBNF and verify llama.cpp accepts it (Ollama's API does not take GBNF; constrained runs use llama.cpp `llama-server` on the same GGUF) <!-- file: grammars/migja.gbnf --> — preview: base 8B 0/5 patches pass check with or without GBNF, see `benchmark/results/step-1-report.md`
- Check: the 3-screen Inventory + Sales app written by hand in Migja passes `check` and renders in the browser. **Passed 2026-12-01**; step 1 complete. Report: `benchmark/results/step-1-report.md`.

### Step 2 — Apps and task suite (week 1–2)
- [ ] <!-- P0-6 --> Baseline 3-screen Inventory + Sales app (HTML/JS + Python + SQLite), functionally identical to the Migja one <!-- file: benchmark/apps/ -->
- [ ] <!-- P0-7 --> Held-out suite of >= 30 tasks (create / evolve / repair), each with an automated verifier (Playwright UI assertions + DB-state assertions) for both targets <!-- file: benchmark/tasks/ -->
- Check: a reference solution for every task passes its verifier in both targets. **2026-12-01:** baselines are HTML/JS + FastAPI and React + FastAPI; 39 tasks. HTML/JS 39/39, React 39/39, Migja 34/39 (5 blocked by language gaps). Report: `benchmark/results/step-2-report.md`.
- [x] <!-- P0-7b --> Close the Migja v0.1 language gaps (grid row actions, text search, button style, money arithmetic) and finish the 5 Migja solutions <!-- file: spec/grammar-v0.1.md, proto/migja/ --> — Migja 39/39
- [x] <!-- P0-7c --> Typed repair plans in diagnostics (Zero): a machine-applicable fix where the checker knows one <!-- file: proto/migja/diagnostics.py, proto/migja/graph.py --> — plus automatic versions via sessions; see `benchmark/results/step-3-progress.md`

### Step 3 — Pilot (week 2)
- [ ] <!-- P0-8 --> Generate ~500 verified Migja examples: procedural apps + mutations from the oracle, natural-language requests written by local `qwen3-coder:30b` <!-- file: training/gen_dataset.py -->
- [ ] <!-- P0-9 --> Train a pilot Migja adapter on Qwen3-8B; run it and C1 (base 8B + spec) on the suite <!-- file: training/train_qlora.py -->
- Check (pilot gate): pilot clearly beats C1. If not, fix grammar, oracle or generator before spending more compute.

### Step 4 — Full experiment (week 3)
- [ ] <!-- P0-10 --> Generate 3k–5k verified examples each for Migja and for the baseline stack with the same generator and method; run the contamination check <!-- file: training/gen_dataset.py -->
- [ ] <!-- P0-11 --> Train the Migja adapter and the baseline control adapter with the identical recipe <!-- file: training/train_qlora.py -->
- [ ] <!-- P0-12 --> Run C2, C3, C5 (mandatory) and C1, C4 locally; run C6, C7 through Kiro Crew subagents (no paid API); produce the report (pass@1, pass after repair, tokens-to-success, wall time) <!-- file: benchmark/run_acid_test.py -->
- [ ] <!-- P0-13 --> End-to-end demo: build one new app outside the suite, from scratch to a local deploy, talking only to the local specialist <!-- file: benchmark/demo/ -->
- [ ] <!-- P0-14 --> **DECISION GATE**: apply the thresholds in `specs/acid-test-benchmark/spec.md`. Pass → Phase 1. C5 within 1.5x tokens → pivot to a specialist on the conventional stack. Below 60% pass → revise or halt.

Phase 0 cost rule: no paid API spend. Generation, training and local evaluation run on the RTX 4090; the frontier reference uses the owner's existing Kiro Crew plan.

## Phase 1: Rust Engine (Open Source Core)
- [ ] <!-- P1-1 --> Initialize Rust workspace for the single-binary `migja` CLI with embedded SQLite (`rusqlite`) <!-- file: Cargo.toml -->
- [ ] <!-- P1-2 --> Graph store: persistent node IDs, content hash covering callees, `migja query --summary/--nodes`, atomic S-expression patches with per-node revision checks (see `spec/grammar-v0.1.md`) <!-- file: src/graph/ -->
- [ ] <!-- P1-3 --> Parser and static checker (types, capabilities, SQL column/table checks against `db:*` nodes), ported from the Phase 0 oracle <!-- file: src/checker/ -->
- [ ] <!-- P1-4 --> Diagnostics: stable error codes, typed repair plans, `logs/migja-diagnostics.jsonl`, compact CLI formatter <!-- file: src/diagnostics/ -->
- [ ] <!-- P1-5 --> `migja explain` deterministic human projection <!-- file: src/explain/ -->
- [ ] <!-- P1-6 --> Compiler: Migja graph -> reactive HTML/JS + embedded SQLite HTTP server (`migja run` with hot-reload) <!-- file: src/compiler/ -->
- [ ] <!-- P1-7 --> `migja skill`: emit the agent guide and GBNF pinned to the installed engine version <!-- file: src/skill/ -->

## Phase 2: Agent Loop + IDE ("the LLM as framework")
- [ ] <!-- P2-1 --> Local agent runner (`migja agent "crea pantalla de..."`) over `query`/`patch`/`check` with the specialist model and GBNF <!-- file: src/agent/ -->
- [ ] <!-- P2-2 --> MCP server exposing the graph tools so any editor or agent can drive Migja <!-- file: src/mcp/ -->
- [ ] <!-- P2-3 --> Editor integration (VS Code extension first) that shows the running app, the graph, and `migja explain` views; edits go through patches, never raw text <!-- file: ide/ -->
- [ ] <!-- P2-4 --> Cost routing: local specialist by default, escalate to a frontier model only after N failed repair attempts <!-- file: src/agent/routing.rs -->

## Phase 3: Scale the Specialist
- [ ] <!-- P3-1 --> Grow the dataset with the empirical loop: every model confusion seen in Phase 2 becomes a language bug, a regression test, and new training data <!-- file: training/ -->
- [ ] <!-- P3-2 --> RL with verifiable reward (checker + verifier as reward) on top of the SFT adapter <!-- file: training/train_rlvr.py -->
- [ ] <!-- P3-3 --> Publish the language, the adapter weights, and a reproducible public benchmark
