# Program Graph Specification (Delta)

## Added Capabilities

### Requirement: Graph-Native Program Storage
The system SHALL store the entire application as a typed semantic graph (`app.migja.json`) rather than unstructured multi-file source text, where every database table, reactive state, function, UI view, and route is an addressable node with a stable `id`, `kind`, `hash`, and explicit dependency edges.

#### Scenario: Inspecting a multi-screen app within tight VRAM budget
- GIVEN an application graph containing 10 screens, 5 database tables, and 20 business-logic functions
- WHEN the local LLM executes `migja query --summary`
- THEN the engine MUST return an index of node IDs, types, signatures, and edges using fewer than 600 tokens
- AND the LLM SHALL NOT need to load unrelated screen implementations into context.

### Requirement: Atomic Checked Graph Patching
The system SHALL mutate the program graph exclusively through atomic structured patches (`migja patch`) that validate graph integrity, types, capability contracts, and optimistic node hashes before committing changes to disk.

#### Scenario: Rejecting a broken patch before corrupting the app
- GIVEN a valid program graph where `fn:calc_total` expects `(items: list<Item>, vip: bool)`
- WHEN an LLM submits a patch to `view:sales` calling `calc_total` with only 1 argument
- THEN `migja patch` MUST reject the commit without modifying `app.migja.json`
- AND MUST emit a structured English diagnostic with code `E_ARITY_MISMATCH` referencing node `view:sales`.

#### Scenario: Stale patch protection
- GIVEN node `fn:checkout` has current hash `h_2`
- WHEN a patch references `expected_hash: h_1`
- THEN `migja patch` MUST reject the operation with code `E_STALE_HASH` and prompt the agent to re-query `fn:checkout`.
