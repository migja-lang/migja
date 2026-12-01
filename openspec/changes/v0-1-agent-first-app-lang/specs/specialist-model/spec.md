# Specialist Model Specification (Delta)

## Added Capabilities

### Requirement: Compiler-as-Oracle Synthetic Dataset
The project SHALL generate its fine-tuning data synthetically and MUST keep only examples that the Migja checker accepts and whose automated verifier passes.

#### Scenario: Filtering a generated example
- GIVEN a generator model produces a `(task, query context) -> patch` example
- WHEN the patch is applied to its source graph
- THEN the example MUST be kept only if `migja check` passes and every DB-state and UI assertion of the task passes
- AND rejected examples with their diagnostics MAY be kept as `(diagnostic -> repair patch)` pairs once a valid repair is found.

#### Scenario: Default generator is local
- GIVEN dataset generation is starting
- THEN the default generator SHOULD be a local model (`qwen3-coder:30b` via Ollama) so the dataset costs no cloud credits
- AND a frontier generator MAY be used only with an explicit budget approved by the project owner.

### Requirement: Local QLoRA Adaptation
The specialist model SHALL be a QLoRA adapter on an open 7B–9B coder base model, trainable on a single RTX 4090 (24 GB VRAM).

#### Scenario: Training the Phase 0 adapter
- GIVEN a verified dataset of 3,000–6,000 examples
- WHEN the adapter is trained
- THEN training MUST complete on the local RTX 4090 without cloud GPUs
- AND the identical recipe MUST be used for the baseline-stack control adapter (acid test C5).

### Requirement: Grammar-Constrained Decoding
The toolchain SHALL export the Migja patch and expression grammar as GBNF so that inference can be constrained to syntactically valid output.

#### Scenario: Zero syntax errors under constraint
- GIVEN the specialist model runs with the exported GBNF grammar
- WHEN it generates 1,000 patches for evaluation tasks
- THEN 0 patches MAY fail to parse.

### Requirement: Readable, Measured Keywords
Every keyword and operator in the Migja surface SHALL be chosen by measurement: it MUST be a single token in the Qwen tokenizer, and among candidate spellings the project SHOULD pick the one the base model assigns highest probability in context.

#### Scenario: Rejecting a cryptic glyph
- GIVEN a candidate operator that is a non-English symbol or splits into more than one Qwen token
- THEN it MUST NOT be adopted into the grammar.
