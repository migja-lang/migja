# Migja

An agent-first programming language for visual apps (UI + reactive state + SQLite), paired with a small local model trained only on it.

**Status:** Phase 0, step 3 of 4. A Python prototype runs Migja apps locally and checks programs; a 39-task benchmark runs in three stacks. The model has not been trained yet, so the thesis is still untested. This repository is public from day one, including negative results and corrections.

## Try it

Python 3.12, standard library only:

```bash
cd proto
python -m migja import ../benchmark/apps/migja-hand/app.migja --out ../app.migja.json
python -m migja run ../app.migja.json      # http://127.0.0.1:8765
python tests/test_oracle.py
```

More in [`proto/README.md`](proto/README.md). Results so far: [`benchmark/results/`](benchmark/results/).

## Thesis

A narrow, purpose-built language plus a 7B–9B model fine-tuned only on that language needs far fewer tokens to build and edit an app than a model writing conventional code. Fewer tokens means more speed and better use of context on a consumer GPU (RTX 4090).

Success means one person can build a complete app and deploy it by talking (in Spanish or English) to a model on their own GPU, quickly and without paying for cloud models. The stretch goal is for the specialist model to beat frontier models at writing Migja.

## How

- **The program is a graph** (`app.migja.json`): `table`, `type`, `state`, `fn`, `view` and `route` nodes with persistent IDs, revisions and content hashes. The model reads and edits only the nodes it needs, through `query`, `patch` (S-expression patches with per-node revision checks) and `check`. Draft grammar: [`spec/grammar-v0.1.md`](spec/grammar-v0.1.md).
- **Readable, measured syntax.** Keywords are chosen by measuring the tokenizer and the model's own probabilities. No cryptic symbols.
- **The compiler is the oracle.** It filters synthetic training data, and its diagnostics (stable codes, typed repair plans) drive the repair loop.
- **Constrained decoding.** The grammar is exported as GBNF so the model cannot emit invalid syntax.

## Phase 0: the acid test

Before writing the Rust engine or the IDE, a controlled experiment on one RTX 4090 compares a Qwen3-8B fine-tuned on Migja against the same model fine-tuned on a conventional stack (HTML/JS + Python + SQLite), with a frontier model as reference. The main metric is **tokens-to-success**: every token spent until the task passes its verifier, retries included. The full gate is in [the acid test spec](openspec/changes/v0-1-agent-first-app-lang/specs/acid-test-benchmark/spec.md). Phase 0 has a no-paid-API rule.

## Repository

- [`openspec/`](openspec/) — proposal, design, specs and task plan
- [`research/competitors/`](research/competitors/) — analysis of the 52 agent-first languages catalogued at [agentlanguages.dev](https://agentlanguages.dev/)
- [`docs/open-source-plan.md`](docs/open-source-plan.md) — what is published where, and licenses

Most planning documents are currently in Spanish.

## License

Code is dual-licensed under [Apache-2.0](LICENSE-APACHE) or [MIT](LICENSE-MIT), at your option. Documentation and specs: CC-BY-4.0.
