# Phase 0 Acid Test Benchmark Specification (Delta)

## Added Capabilities

### Requirement: Controlled Token-Efficiency Experiment
Before building the Rust engine, the IDE, or any larger model, the project SHALL run a controlled experiment in Python on the local RTX 4090 that answers one question: does a 7B–9B model fine-tuned on Migja get app-building tasks working with far fewer tokens and less wall time than the same model writing a conventional stack, while still getting them working?

The primary metric is **tokens-to-success**: all prompt and output tokens spent on a task, including every repair attempt and any spec or grammar in context, counted only for tasks that end passing their verifier. A cheap answer that fails and needs retries is not cheap.

The experiment MUST NOT require paid API spend. The frontier reference (C6, C7) runs through the Kiro Crew subagents available to the project owner; its token counts are approximate (counted with the Qwen tokenizer over what the subagent read and wrote) and MUST be labeled as such in the report.

The experiment MUST evaluate the following configurations on the identical task suite:

| ID | Model | Target language | Adaptation |
| :--- | :--- | :--- | :--- |
| C1 | Qwen3-8B base | Migja | Spec in context, no fine-tuning |
| C2 | Qwen3-8B + Migja QLoRA | Migja | Fine-tuned, no spec in context |
| C3 | Qwen3-8B + Migja QLoRA | Migja | Fine-tuned + GBNF constrained decoding |
| C4 | Qwen3-8B base | HTML/JS + Python + SQLite | None |
| C5 | Qwen3-8B + baseline QLoRA | HTML/JS + Python + SQLite | Fine-tuned on a dataset of equal size and generation method as C2 |
| C6 | Frontier model (Claude, via Kiro Crew subagent) | HTML/JS + Python + SQLite | None (frontier reference; beating it is the stretch goal) |
| C7 | Frontier model (Claude, via Kiro Crew subagent) | Migja | Spec in context (replicates the VeraBench setup) |

C2, C3 and C5 are mandatory. C5 is the control: same model, same fine-tuning recipe, conventional language. It separates the effect of the language from the effect of fine-tuning. C1, C4, C6 and C7 SHOULD run as well.

#### Scenario: Pilot gate before the full dataset
- GIVEN a pilot Migja adapter trained on about 500 verified examples
- WHEN it runs the task suite
- THEN if its pass-after-repair rate is not clearly above C1, the project MUST fix the grammar, oracle or data generator before generating the full dataset.

#### Scenario: Running the task suite
- GIVEN a held-out suite of at least 30 tasks in the Inventory + Sales domain, split into create (new screen/table), evolve (add rule or feature to an existing app), and repair (fix a seeded bug from diagnostics)
- AND every task has an automated verifier (checker pass + DB-state assertions + headless UI assertions) that is identical in intent across both target languages
- WHEN each configuration runs every task with at most 3 repair attempts
- THEN the harness MUST record pass@1, pass after repair, prompt tokens (including any spec or grammar in context), output tokens, tokens-to-success, and wall time per task.

#### Scenario: Fair edit protocol for the baseline
- GIVEN the Migja configurations read a node summary and edit through node-level patches
- WHEN the baseline configurations (C4, C5, C6) run
- THEN they MUST get equivalent tooling: a repository map (file list with function and component signatures), reading single files on request, and search/replace edit blocks instead of whole-file rewrites
- AND the same tooling MUST be used to generate the C5 training data.
Rationale: without this, Migja wins on tooling (reading less, editing locally), which any language can have, and the experiment says nothing about the language.

#### Scenario: Evaluation tasks are written by people
- GIVEN the training data is produced by a procedural generator
- WHEN the evaluation suite is assembled
- THEN every evaluation task MUST be written by hand (by the project owner or reviewed by them), never produced by the training-data generator.

#### Scenario: Preventing contamination
- GIVEN the synthetic training datasets for C2/C3 and C5
- WHEN the task suite is assembled
- THEN no evaluation task or near-duplicate of one MAY appear in any training set, verified by a structural fingerprint comparison.

### Requirement: Pass / Kill Decision Gate
The project SHALL proceed to Phase 1 ONLY IF all of the following hold for the best of C2/C3:
- **It works:** pass-after-repair rate of at least 80% on the suite.
- **Fewer tokens:** median tokens-to-success at least **3.0x lower than C5** (stretch goal: 5x or more).
- **Faster:** median wall time to success lower than C5.
- **End-to-end demo:** the project owner builds one new app outside the task suite, from scratch to a locally deployed build, talking only to the local specialist model.

**Stretch goal (not a gate condition):** the best of C2/C3 beats C6 and C7, meaning an equal or higher pass-after-repair rate with lower tokens-to-success. The report MUST state whether this was reached.

#### Scenario: Fine-tuning alone explains the gain
- GIVEN C5's median tokens-to-success is within 1.5x of the best of C2/C3
- THEN the report MUST conclude that the new language is not justified
- AND the project SHOULD pivot to a specialist model on the conventional stack instead of building the Migja engine.

#### Scenario: The specialist does not get apps working
- GIVEN the best of C2/C3 passes fewer than 60% of the tasks after repair
- THEN the project MUST either revise the representation or the dataset and rerun Phase 0, or formally halt before Phase 1.

#### Scenario: The language helps frontier models too
- GIVEN C7 reaches C6's pass rate with fewer tokens-to-success
- THEN the report MUST record it as evidence that the language alone saves tokens for frontier models, independent of the specialist-model result.
