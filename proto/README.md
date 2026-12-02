# Migja prototype oracle (Phase 0)

Python 3.12, standard library only. It is the reference implementation the Rust engine will be ported from, and the oracle that filters training data.

| Module | What it does |
| :--- | :--- |
| `migja/sexpr.py` | S-expression reader and canonical printer |
| `migja/graph.py` | Graph store: nodes, versions, hashes, save/load, summary, atomic patches |
| `migja/checker.py` | Types, capabilities, database schema, UI bindings, view cycles |
| `migja/interp.py` | Runs `fn` nodes and view expressions against SQLite; handlers are transactions |
| `migja/render.py` | Views to HTML |
| `migja/server.py` | `migja run`: local server on 127.0.0.1 with hot reload |
| `migja/diagnostics.py` | Stable error codes and the JSONL log |

## Try it

```powershell
cd proto
python -m migja import ..\benchmark\apps\migja-hand\app.migja --out ..\app.migja.json
python -m migja summary ..\app.migja.json
python -m migja run ..\app.migja.json          # open http://127.0.0.1:8765
```

While it runs, apply a patch from another terminal; the page picks it up on the next request:

```powershell
'(patch (put (view report (col (show nav) (text "Sales" title) (grid (query sales (group day) (fields (day day) (total (sum total)))) (cols day total)))) (ver 1)))' |
  python -m migja patch ..\app.migja.json -
```

A rejected patch leaves the file untouched and prints diagnostics; add `--json` for the structured form.

## Tests

```powershell
python proto\tests\test_oracle.py
```
