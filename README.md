# Migja

An agent-first programming language for visual apps (UI + reactive state + SQLite), meant to be paired with a small local model trained only on it.

**Status: closed (2026-12-02). The hypothesis was refuted in Phase 0, before any model was trained.** The repository stays public as a reproducible negative result.

## The result

The thesis: a new, narrow language plus a 7B–9B model trained only on it needs far fewer tokens to build and edit apps than a model writing conventional code.

What we measured, in Qwen3 tokens, for what a model has to write to complete each task (reference solutions, same verifier for every stack):

| Comparison | Tasks | Conventional ÷ Migja |
| :--- | ---: | ---: |
| HTML/JS + FastAPI | 39 | 2.5x |
| React + Vite + FastAPI | 39 | 1.9x |
| **FastHTML + sqlite3 (compact Python)** | 6 | **1.09x** |

Against React, Migja was 3.2x smaller when creating screens, 1.3x when evolving them, 1.2x on the owner's real requests, and 2.3x *larger* on repairs, because its patches rewrite whole nodes.

Against a compact, server-driven Python framework the advantage disappears: 1,574 tokens for Migja against 1,710 for FastHTML, and FastHTML wins 3 of the 6 tasks. The project's own rule was to stop if a conventional control came within 1.5x.

**Conclusion:** most of the savings a new language appears to bring over React or HTML/JS come from dropping the REST layer, the client-side state and the SPA tooling, not from new syntax. A server-driven framework in a language the model already knows gets the same density, with an existing ecosystem. A small local model would also have to learn a new language from scratch: base Qwen3-8B wrote 0 of 5 working Migja patches.

Details: [`benchmark/results/step-3-compact-control.md`](benchmark/results/step-3-compact-control.md), [`step-2-report.md`](benchmark/results/step-2-report.md).

## What may still be useful

- **A stack-agnostic benchmark**: one app contract, 39 tasks (create, evolve, repair, and 3 written by a real user) with Playwright + SQLite checks, seeded bugs and reference solutions in Migja, HTML/JS, React and (6 tasks) FastHTML. See [`benchmark/tasks/`](benchmark/tasks/) and [`benchmark/apps/CONTRACT.md`](benchmark/apps/CONTRACT.md). Do not train on it.
- **Measurements on one RTX 4090**: context budget and speed of Qwen3-8B and Qwen3-Coder 30B, and a QLoRA setup that runs natively on Windows ([`step-0-report.md`](benchmark/results/step-0-report.md)).
- **Agent-tooling ideas, independent of the language**: edits checked against what the agent actually read (no version numbers for the model to forget), compact diagnostics with stable codes, and typed repair plans that the tool applies only when there is one clear fix ([`proto/migja/graph.py`](proto/migja/graph.py)).
- **Mistakes worth reading**: an early token measurement compared text diffs instead of real Migja patches and overstated the advantage; an automatic repair silently granted missing capabilities. Both were caught by an external review and are documented with the corrections.

## Try the prototype

Python 3.12, standard library only:

```bash
cd proto
python -m migja import ../benchmark/apps/migja-hand/app.migja --out ../app.migja.json
python -m migja run ../app.migja.json      # http://127.0.0.1:8765
python tests/test_oracle.py
```

## Repository

- [`benchmark/`](benchmark/) — apps, tasks, verifiers, measurement scripts and results
- [`proto/`](proto/) — the Migja prototype: checker, interpreter, local runtime
- [`spec/`](spec/), [`grammars/`](grammars/) — the language as it stood at closing
- [`openspec/`](openspec/) — the original proposal, design and plan (in Spanish)
- [`research/competitors/`](research/competitors/) — analysis of the 52 agent-first languages at [agentlanguages.dev](https://agentlanguages.dev/) (in Spanish)

## License

Code is dual-licensed under [Apache-2.0](LICENSE-APACHE) or [MIT](LICENSE-MIT), at your option. Documentation and specs: CC-BY-4.0.
