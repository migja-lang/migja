"""Phase 0 / P0-3b: which spelling does the base model expect for each disputed keyword?

For every keyword we write a few short Migja snippets with the keyword's slot, then
score each candidate spelling as log P(candidate + next char | snippet prefix) with
Qwen3-8B. A higher score means the model is more likely to emit that spelling
unprompted. The sum covers every token of the candidate, so multi-token spellings
pay for their extra tokens.

Usage:
  .venv\\Scripts\\python benchmark\\measure_keywords.py
"""

from __future__ import annotations

import math
import pathlib

import unsloth  # noqa: F401
import torch
from unsloth import FastLanguageModel

ROOT = pathlib.Path(__file__).parents[1]
OUT = ROOT / "benchmark" / "results" / "keyword-probabilities.md"
MODEL = "unsloth/Qwen3-8B-unsloth-bnb-4bit"

HEADER = (
    "; Migja: a Lisp-like language for apps with tables, state, functions and views.\n"
    "(table products (id int pk auto) (name str) (price float) (stock int))\n"
    "(type Item (product int) (qty int) (price float))\n"
)

# keyword -> (candidates, [(prefix, suffix), ...]); "{}" marks the slot.
CASES = {
    "fold": (["fold", "reduce", "acc", "sum"], [
        "(fn total ((items (list Item))) float pure\n  ({} items 0.0 (fn (a x) (+ a (* x.qty x.price)))))",
        "(fn count_units ((items (list Item))) int pure\n  ({} items 0 (fn (n x) (+ n x.qty))))",
        "(fn max_price ((items (list Item))) float pure\n  ({} items 0.0 (fn (m x) (if (> x.price m) x.price m))))",
    ]),
    "some": (["some", "just", "val", "has"], [
        '(fn find_name ((id int)) str (uses db)\n  (match (first (query products (where (= id id))))\n    (none "missing")\n    (({} p) p.name)))',
        "(fn stock_of ((id int)) int (uses db)\n  (match (first (query products (where (= id id))))\n    (none 0)\n    (({} p) p.stock)))",
        "(fn price_or_zero ((p (opt products))) float pure\n  (match p\n    (none 0.0)\n    (({} x) x.price)))",
    ]),
    "none (pattern)": (["none", "nil", "null", "nothing"], [
        '(fn find_name ((id int)) str (uses db)\n  (match (first (query products (where (= id id))))\n    ({} "missing")\n    ((some p) p.name)))',
        "(fn stock_of ((id int)) int (uses db)\n  (match (first (query products (where (= id id))))\n    ({} 0)\n    ((some p) p.stock)))",
    ]),
    "none (value/type)": (["none", "nil", "null", "void"], [
        "(state picked (opt int) {})",
        '(fn reset () {} (uses state)\n  (set picked none))',
        '(fn save () {} (uses db ui)\n  (insert products (rec (name "x") (price 1.0) (stock 0)))\n  (msg "saved"))',
    ]),
    "pure": (["pure", "clean", "safe", "const"], [
        "(fn total ((items (list Item))) float {}\n  (fold items 0.0 (fn (a x) (+ a (* x.qty x.price)))))",
        "(fn discount ((sub float) (vip bool)) float {}\n  (if vip (* sub 0.9) sub))",
        "(fn is_low ((p products)) bool {}\n  (< p.stock 5))",
    ]),
    "bold": (["bold", "strong", "b", "heavy"], [
        '(view summary\n  (col\n    (text "Total: 120" {})\n    (text "Thanks" muted)))',
        '(view cart\n  (col\n    (text "Cart" title)\n    (text (str "Items: " 3) {})))',
    ]),
    "muted": (["muted", "dim", "gray", "faint", "small"], [
        '(view summary\n  (col\n    (text "Total: 120" bold)\n    (text "Prices include tax" {})))',
        '(view empty\n  (col\n    (text "Cart" title)\n    (text "Nothing here yet" {})))',
    ]),
}


def main() -> None:
    model, tok = FastLanguageModel.from_pretrained(MODEL, max_seq_length=1024, load_in_4bit=True)
    FastLanguageModel.for_inference(model)

    @torch.no_grad()
    def score(prefix: str, continuation: str) -> float:
        p_ids = tok(prefix, add_special_tokens=False)["input_ids"]
        full = tok(prefix + continuation, add_special_tokens=False)["input_ids"]
        # BPE may merge across the boundary; score whatever tokens follow the shared prefix.
        k = 0
        while k < min(len(p_ids), len(full)) and p_ids[k] == full[k]:
            k += 1
        ids = torch.tensor([full], device="cuda")
        logp = torch.log_softmax(model(ids).logits[0].float(), dim=-1)
        return sum(logp[i - 1, full[i]].item() for i in range(k, len(full)))

    lines = [
        "# Keyword probabilities (P0-3b)",
        "",
        f"Model: `{MODEL}` (base, no Migja training, no grammar in context). Score = mean over snippets of",
        "log P(candidate + following character | prefix); higher is more expected. `Δ` is the gap to the best.",
        "",
    ]
    for kw, (cands, snippets) in CASES.items():
        rows = []
        for c in cands:
            vals = []
            for s in snippets:
                pre, post = s.split("{}")
                vals.append(score(HEADER + pre, c + post[:1]))
            p_tokens = tok.tokenize(("(" if snippets[0].split("{}")[0].endswith("(") else " ") + c)
            rows.append((c, sum(vals) / len(vals), len(p_tokens) - (1 if p_tokens[0] in ("(", " ") else 0)))
        rows.sort(key=lambda r: -r[1])
        best = rows[0][1]
        lines += [f"## `{kw}`", "", "| Candidate | Mean log-prob | Δ | Approx. prob | Tokens in position |",
                  "| :--- | ---: | ---: | ---: | ---: |"]
        for c, v, n in rows:
            lines.append(f"| `{c}` | {v:.2f} | {v - best:.2f} | {math.exp(v):.1%} | {n} |")
        lines.append("")
        print(kw, [(c, round(v, 2), n) for c, v, n in rows])
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"written {OUT}")


if __name__ == "__main__":
    main()
