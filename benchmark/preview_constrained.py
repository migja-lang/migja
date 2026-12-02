"""Preview (not the acid test): base Qwen3-8B writing Migja patches with and without GBNF.

Starts llama-server (llama.cpp) on 127.0.0.1 with the GGUF that Ollama already downloaded,
asks for a patch for each request, and records whether the output parses, passes the
grammar, applies, and passes `migja check`. One attempt per request, no repair loop.

Usage:
  python benchmark/preview_constrained.py --gguf PATH_TO_GGUF
"""

from __future__ import annotations

import argparse
import json
import pathlib
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = pathlib.Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "proto"))
from migja import gbnf  # noqa: E402
from migja.checker import check  # noqa: E402
from migja.graph import Graph, apply_patch, repair_patch  # noqa: E402
from migja.sexpr import ParseError, parse_all  # noqa: E402

SERVER = ROOT / ".tools" / "llama.cpp" / "llama-server.exe"
GRAMMAR = ROOT / "grammars" / "migja.gbnf"
OUT = ROOT / "benchmark" / "results" / "preview-constrained-v2.md"

REQUESTS = [
    "Add a 10% discount for VIP customers, with a checkbox on the sales screen to mark the sale as VIP.",
    "Add a category column (text) to products and show it in the inventory table.",
    "Add a button on the inventory screen that deletes every product with zero stock.",
    "On the report screen, also show the total sold per day.",
    "Add a 'Clear cart' button on the sales screen that empties the cart.",
]

SYSTEM = """You edit Migja programs. Migja is described below. Reply with exactly one (patch ...) form and nothing else.
To change an existing node, repeat the whole new node with (put NODE). You have read every node below.

{spec}"""

USER = """Current program:

{app}

Request: {request}"""


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def post(url, payload, timeout=600):
    req = urllib.request.Request(url, json.dumps(payload).encode(), {"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=timeout).read())


def extract(text: str) -> str:
    i = text.find("(patch")
    if i < 0:
        return text.strip()
    depth, in_str, esc = 0, False, False
    for j in range(i, len(text)):
        c = text[j]
        if in_str:
            esc = (c == "\\") and not esc
            if c == '"' and not esc:
                in_str = False
            continue
        if c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[i:j + 1]
    return text[i:]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gguf", required=True)
    ap.add_argument("--max-tokens", type=int, default=1200)
    args = ap.parse_args()

    spec = (ROOT / "spec" / "grammar-v0.1.md").read_text(encoding="utf-8")
    app_src = (ROOT / "benchmark" / "apps" / "migja-hand" / "app.migja").read_text(encoding="utf-8")
    graph, _ = Graph.from_source(app_src)
    grammar_text = GRAMMAR.read_text(encoding="utf-8")
    rules = gbnf.load(GRAMMAR)

    port = free_port()
    proc = subprocess.Popen(
        [str(SERVER), "-m", args.gguf, "--host", "127.0.0.1", "--port", str(port), "-ngl", "99", "-c", "8192",
         "--no-webui"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{port}"
    try:
        for _ in range(180):
            try:
                if json.loads(urllib.request.urlopen(base + "/health", timeout=2).read()).get("status") == "ok":
                    break
            except Exception:
                time.sleep(1)
        else:
            raise SystemExit("llama-server did not become healthy")

        rows = []
        for mode in ("spec only", "spec + GBNF"):
            for k, request in enumerate(REQUESTS, 1):
                prompt = (
                    "<|im_start|>system\n" + SYSTEM.format(spec=spec) + "<|im_end|>\n"
                    "<|im_start|>user\n" + USER.format(app=app_src, request=request) + "<|im_end|>\n"
                    "<|im_start|>assistant\n<think>\n\n</think>\n\n"
                )
                payload = {"prompt": prompt, "n_predict": args.max_tokens, "temperature": 0, "cache_prompt": True}
                if mode == "spec + GBNF":
                    payload["grammar"] = grammar_text
                t0 = time.time()
                r = post(base + "/completion", payload)
                wall = time.time() - t0
                raw = r["content"]
                patch = extract(raw) if mode == "spec only" else raw.strip()
                row = {"mode": mode, "task": k, "out_tokens": r["tokens_predicted"], "prompt_tokens": r["tokens_evaluated"],
                       "wall_s": round(wall, 1), "truncated": r.get("stop_type") == "limit"}
                try:
                    parse_all(patch)
                    row["parses"] = True
                except ParseError:
                    row["parses"] = False
                row["grammar_ok"] = row["parses"] and gbnf.accepts(rules, patch)
                reads = {i: n.ver for i, n in graph.nodes.items()}  # the prompt shows every node
                row["fixed"] = False
                if row["parses"]:
                    new, diags, _ = apply_patch(graph, patch, check, reads)
                    if new is None:
                        fixed, _ = repair_patch(graph, patch, check, reads)
                        if fixed:
                            new2, diags2, _ = apply_patch(graph, fixed, check, reads)
                            if new2 is not None:
                                new, row["fixed"], row["fix_codes"] = new2, True, sorted({d.code for d in diags if d.fix})
                            else:
                                diags = diags2
                    row["check_ok"] = new is not None
                    row["first_error"] = "" if new is not None else diags[0].short()[:160]
                else:
                    row["check_ok"], row["first_error"] = False, "does not parse"
                row["patch"] = patch
                rows.append(row)
                print(json.dumps({k2: v for k2, v in row.items() if k2 != "patch"}), flush=True)
    finally:
        proc.terminate()
        try:
            proc.wait(15)
        except subprocess.TimeoutExpired:
            proc.kill()

    lines = [
        "# Preview: base Qwen3-8B writing Migja patches (with and without GBNF)",
        "",
        "Not the acid test. Base model (no Migja training), full spec and program in the prompt, temperature 0,",
        f"one attempt per request, no repair loop, {len(REQUESTS)} requests written for this preview. Generated by",
        "`benchmark/preview_constrained.py` with llama.cpp b12900 on the RTX 4090.",
        "",
        "Automatic versions (session) and typed repair plans (`repair_patch`) are on.",
        "",
        "| Mode | Request | Parses | Grammar | Passes check | Output tokens | Time (s) | First diagnostic |",
        "| :--- | ---: | :---: | :---: | :---: | ---: | ---: | :--- |",
    ]
    for r in rows:
        ok = "yes" + (f" (after plans: {', '.join(r['fix_codes'])})" if r.get("fixed") else "") if r["check_ok"] else "no"
        lines.append(f"| {r['mode']} | {r['task']} | {'yes' if r['parses'] else 'no'} | {'yes' if r['grammar_ok'] else 'no'} "
                     f"| {ok} | {r['out_tokens']}{' (cut)' if r['truncated'] else ''} "
                     f"| {r['wall_s']} | {r['first_error'].replace('|', '/')} |")
    for mode in ("spec only", "spec + GBNF"):
        rs = [r for r in rows if r["mode"] == mode]
        lines.append("")
        lines.append(f"**{mode}:** parses {sum(r['parses'] for r in rs)}/{len(rs)}, passes check "
                     f"{sum(r['check_ok'] for r in rs)}/{len(rs)}, prompt {rs[0]['prompt_tokens']} tokens.")
    lines += ["", "## Patches", ""]
    for r in rows:
        lines += [f"### {r['mode']}, request {r['task']}", "", "```lisp", r["patch"], "```", ""]
    OUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"written {OUT}")


if __name__ == "__main__":
    main()
