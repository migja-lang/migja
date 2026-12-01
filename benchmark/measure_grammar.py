"""Phase 0 / P0-3: measure the token cost of the Migja v0.1 surface with the real Qwen3 tokenizer.

Reports:
  1. tokens of the grammar spec (the cost of putting it in a prompt);
  2. tokens of the reference app in three encodings: S-expressions as written,
     canonical one-line S-expressions, and the same tree as JSON arrays;
  3. tokens of one realistic edit (add a VIP discount) as a Migja patch vs two JSON Patch variants;
  4. per-keyword token counts in the position they appear, i.e. right after "(".

Usage:
  .venv\\Scripts\\python benchmark\\measure_grammar.py
"""

from __future__ import annotations

import json
import pathlib
import sys

from transformers import AutoTokenizer

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "proto"))
from migja.sexpr import Sym, dump, parse_all, to_json_ast  # noqa: E402

TOKENIZER = "unsloth/Qwen3-8B-unsloth-bnb-4bit"
OUT = ROOT / "benchmark" / "results" / "grammar-tokens.md"

KEYWORDS = [
    # node kinds
    "table", "type", "state", "fn", "view", "route",
    # column / type words
    "pk", "auto", "unique", "default", "ref", "int", "float", "str", "bool", "date", "nil", "list", "opt",
    "pure", "uses", "db", "ui", "http",
    # expressions
    "let", "set", "do", "if", "match", "some", "ok", "err", "try", "map", "filter", "acc", "rec",
    "len", "first", "push", "round", "today", "now",
    # effects
    "query", "insert", "update", "delete", "where", "order", "desc", "limit", "group", "fields",
    "count", "sum", "avg", "go", "msg", "fetch", "contains", "action", "danger",
    # ui
    "col", "row", "text", "button", "on", "input", "number", "check", "select", "grid", "cols",
    "each", "when", "link", "show", "title", "section", "bold", "small",
    # patch
    "patch", "put", "drop", "ver",
]

# Keywords renamed in v0.1 after measuring them right after "(" (see report).
ALTERNATIVES = {
    "float": ["f64"],
    "msg": ["toast", "notify", "alert"],
    "fields": ["pick", "select"],
    "title": ["h1", "heading"],
    "section": ["h2", "subtitle"],
    "ver": ["rev", "revision"],
    "acc": ["fold", "reduce"],
    "nil": ["none", "null"],
    "small": ["muted", "dim"],
    "some": ["val", "just"],
}


def node_name(form) -> str:
    return f"{form[0].name}:{form[1] if isinstance(form[1], str) else form[1].name}"


def vip_edit(nodes: dict) -> tuple[list, list]:
    """Return (new_or_changed_nodes, revisions) for 'add a 10% VIP discount with a checkbox'."""
    new_state = parse_all("(state vip bool false)")[0]
    new_total = parse_all(
        "(fn cart_total ((items (list CartItem)) (vip bool)) float pure"
        " (let sub (acc items 0.0 (fn (a x) (+ a (* x.qty x.price)))))"
        " (if vip (* sub 0.9) sub))"
    )[0]
    sales = dump(nodes["view:sales"])
    sales = sales.replace("(cart_total cart)", "(cart_total cart vip)")
    sales = sales.replace("(number pick_qty)", "(number pick_qty) (check vip)")
    checkout = dump(nodes["fn:checkout"]).replace("(cart_total cart)", "(cart_total cart vip)")
    return (
        [("put", new_state, None), ("put", new_total, 1),
         ("put", parse_all(sales)[0], 1), ("put", parse_all(checkout)[0], 1)],
        [],
    )


def migja_patch(ops) -> str:
    parts = []
    for op, node, rev in ops:
        parts.append(f"(put {dump(node)})" if rev is None else f"(put {dump(node)} (ver {rev}))")
    return "(patch\n  " + "\n  ".join(parts) + ")"


def json_patch(ops, as_ast: bool) -> str:
    out = []
    for op, node, rev in ops:
        path = "/nodes/" + node_name(node)
        value = to_json_ast(node) if as_ast else dump(node)
        entry = {"op": "add" if rev is None else "replace", "path": path, "value": value}
        if rev is not None:
            entry["ver"] = rev
        out.append(entry)
    return json.dumps(out, ensure_ascii=False, separators=(",", ":"))


def main() -> None:
    tok = AutoTokenizer.from_pretrained(TOKENIZER)
    n = lambda s: len(tok.encode(s, add_special_tokens=False))  # noqa: E731

    grammar = (ROOT / "spec" / "grammar-v0.1.md").read_text(encoding="utf-8")
    app_src = (ROOT / "benchmark" / "apps" / "migja-hand" / "app.migja").read_text(encoding="utf-8")
    forms = parse_all(app_src)
    nodes = {node_name(f): f for f in forms}
    canonical = "\n".join(dump(f) for f in forms)
    json_ast = json.dumps([to_json_ast(f) for f in forms], ensure_ascii=False, separators=(",", ":"))

    ops, _ = vip_edit(nodes)
    p_migja = migja_patch(ops)
    p_json_str = json_patch(ops, as_ast=False)
    p_json_ast = json_patch(ops, as_ast=True)

    kw_rows = []
    multi = []
    for kw in KEYWORDS:
        in_paren = tok.tokenize("(" + kw)
        after_space = tok.tokenize(" " + kw)
        kw_rows.append((kw, len(in_paren) - (1 if in_paren[0] == "(" else 0), len(after_space), in_paren))
        if len(after_space) > 1:
            multi.append(kw)

    alt_rows = []
    for kw, alts in ALTERNATIVES.items():
        cells = []
        for a in [kw] + alts:
            p = tok.tokenize("(" + a)
            cells.append(f"`{a}`: {len(p) - (1 if p[0] == '(' else 0)}")
        alt_rows.append(f"| `{kw}` | " + ", ".join(cells) + " |")

    lines = [
        "# Migja v0.1 token measurements",
        "",
        f"Tokenizer: `{TOKENIZER}` (Qwen3). Generated by `benchmark/measure_grammar.py`.",
        "",
        "## Spec and reference app",
        "",
        "| Item | Tokens |",
        "| :--- | ---: |",
        f"| Grammar spec (`spec/grammar-v0.1.md`, full markdown) | {n(grammar)} |",
        f"| Reference app, S-expressions as written ({len(forms)} nodes) | {n(app_src)} |",
        f"| Reference app, canonical one-line S-expressions | {n(canonical)} |",
        f"| Reference app, same tree as compact JSON arrays | {n(json_ast)} |",
        "",
        f"JSON arrays cost {n(json_ast) / n(canonical):.2f}x the canonical S-expressions.",
        "",
        "## One edit: add a 10% VIP discount with a checkbox",
        "",
        "The edit adds one state node and rewrites three nodes (`fn:cart_total`, `view:sales`, `fn:checkout`).",
        "",
        "| Patch encoding | Tokens |",
        "| :--- | ---: |",
        f"| Migja patch (S-expressions) | {n(p_migja)} |",
        f"| JSON Patch, node source as an escaped string | {n(p_json_str)} |",
        f"| JSON Patch, node as JSON arrays | {n(p_json_ast)} |",
        "",
        "```lisp",
        p_migja,
        "```",
        "",
        "## Keywords",
        "",
        f"Keywords that take more than one token after a space: {', '.join(f'`{k}`' for k in multi) or 'nil'}.",
        "",
        "| Keyword | Tokens after `(` | Tokens after space | Pieces after `(` |",
        "| :--- | ---: | ---: | :--- |",
    ]
    for kw, a, b, pieces in kw_rows:
        lines.append(f"| `{kw}` | {a} | {b} | `{' '.join(pieces)}` |")
    lines += ["", "## Chosen keyword vs alternatives (tokens right after `(`)", "", "| Keyword | Candidates |", "| :--- | :--- |"]
    lines += alt_rows
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:22]))
    print(f"multi-token keywords: {multi}")


if __name__ == "__main__":
    main()
