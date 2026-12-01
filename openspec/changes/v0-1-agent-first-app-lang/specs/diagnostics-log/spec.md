# Diagnostics Log & Human Projection Specification (Delta)

## Added Capabilities

### Requirement: English Structured Error Log (Bitácora)
All static check errors (`migja check`), patch rejections (`migja patch`), and runtime exceptions (`migja run` SQL/JS/state errors) MUST be emitted in concise **English** as both structured JSONL entries (`logs/migja-diagnostics.jsonl`) and a compact human-readable console summary.

#### Scenario: Recovering from a schema mismatch without entering a loop
- GIVEN a runtime or check failure caused by referencing an invalid column in a `db.q` node
- WHEN the diagnostic entry is written to the log
- THEN the entry MUST include `code`, `node_id`, `path`, `message` (in English), `available` valid symbols/columns, and a concrete `repair_hint`
- AND the total diagnostic payload SHOULD remain under 120 tokens so it can be fed directly back to a local LLM.

### Requirement: Deterministic Human-Readable Projection (`migja explain`)
The toolchain SHALL provide a zero-LLM deterministic command (`migja explain --node <id>` or `--all`) that translates any compact graph node into clear, readable pseudocode and data-flow summaries so a human developer can inspect logic bugs and instruct the LLM how to fix them.

#### Scenario: Human inspecting a logic bug in an opaque calculation
- GIVEN the app compiles and runs with zero technical errors, but computes the wrong invoice total
- WHEN the human runs `migja explain --node fn:calc_total`
- THEN the tool MUST print a readable step-by-step description of inputs, formulas, conditions, and state/DB effects for `fn:calc_total`.
