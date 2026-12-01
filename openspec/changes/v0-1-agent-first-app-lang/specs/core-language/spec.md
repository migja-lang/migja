# Core Language Specification (Delta)

## Added Capabilities

### Requirement: Compact Turing-Complete Expression Core
The system SHALL provide a general-purpose, Turing-complete expression language for `fn` and event handler nodes supporting lexical bindings (`let`), conditionals (`if`, `match`), iteration/recursion (`loop`, `map`, `filter`, `fold`), first-class functions, static types, and explicit error propagation (`ok`, `err`, `try`).

#### Scenario: Expressing arbitrary non-template business logic
- GIVEN a user request for tiered discounts, FIFO stock deduction across batches, and split tax calculations
- WHEN the agent authors `fn` nodes using the core expression language
- THEN the language MUST express the full algorithm without requiring a new hardcoded template in the runtime.

### Requirement: Explicit Capabilities (Zero-Style Effect Isolation)
The system SHALL forbid hidden globals or ambient side effects; every `fn` node MUST declare its capability set (`pure`, `db`, `state`, `ui`, `http`) in its node header, and the checker MUST reject calls to undeclared capabilities.

#### Scenario: Catching undeclared database access
- GIVEN a function node `fn:calc_discount` declared with capability `[pure]`
- WHEN the node body attempts to invoke `db.x` to update a table
- THEN `migja check` MUST fail with code `E_CAPABILITY_DENIED` stating that `fn:calc_discount` lacks `[db]`.

### Requirement: Tokenizer-Aligned Compactness
The core syntax keywords and operators SHOULD map to single tokens in standard BPE tokenizers (Qwen2.5 / Qwen3) to maximize semantic density per token without introducing out-of-vocabulary glyphs.

### Requirement: Rust Engine & Visual App Compilation Target (Web + Embedded SQLite)
The Migja engine SHALL be implemented as a standalone Rust binary (`migja` / `migja.exe`) with zero external runtime dependencies, compiling a valid Migja graph deterministically into a runnable local web application (reactive HTML/JS frontend + embedded SQLite backend) in under 100 ms for a 10-screen app.

#### Scenario: Running a compiled visual app locally
- GIVEN a graph passing `migja check` with `db:products`, `view:inventory`, and `route:/`
- WHEN `migja run` is executed
- THEN the Rust engine MUST initialize/migrate the embedded SQLite schema, serve the interactive UI on localhost, and display live data from SQLite without requiring Python, Node.js, or external DB servers.
