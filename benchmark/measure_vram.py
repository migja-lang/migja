"""Phase 0 / P0-1: measure real context budget and speed of local models on this GPU.

For each model and each context size it:
  1. loads the model with that num_ctx and reads /api/ps to see whether it fits fully in VRAM;
  2. if it fits, fills ~75% of the context (capped) with a prompt and measures
     prompt-processing speed and generation speed.

Only the Python standard library is used. Results go to benchmark/results/.

Usage:
  python benchmark/measure_vram.py                       # default models and sizes
  python benchmark/measure_vram.py --models qwen3:8b --ctx 8192 32768
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import subprocess
import time
import urllib.request

import os

OLLAMA = os.environ.get("MEASURE_OLLAMA_URL", "http://127.0.0.1:11434")
DEFAULT_MODELS = ["qwen3-coder:30b", "qwen3:8b"]
DEFAULT_CTX = [8192, 16384, 32768, 65536, 131072]
FILL_RATIO = 0.75
FILL_CAP = 49152  # tokens; keeps a single prefill run under a couple of minutes
GEN_TOKENS = 256
RESULTS_DIR = pathlib.Path(__file__).parent / "results"


def call(path: str, payload: dict | None = None, timeout: float = 900) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        OLLAMA + path,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST" if data is not None else "GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def unload(model: str) -> None:
    try:
        call("/api/generate", {"model": model, "keep_alive": 0, "prompt": ""}, timeout=120)
    except Exception:
        pass
    time.sleep(2)


def loaded_info(model: str) -> dict | None:
    for m in call("/api/ps").get("models", []):
        if m.get("name") == model or m.get("model") == model:
            return m
    return None


def gpu_used_mib() -> int | None:
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=10,
        ).stdout.strip()
        return int(out.splitlines()[0])
    except Exception:
        return None


def filler(approx_tokens: int) -> str:
    # ~12 tokens per line in Qwen's tokenizer; the exact count comes back from Ollama.
    lines = []
    for i in range(approx_tokens // 12 + 1):
        lines.append(f"Row {i}: product {i % 97} has stock {(i * 7) % 113} and price {(i * 13) % 251}.")
    return "\n".join(lines)


def chat(model: str, num_ctx: int, prompt: str, num_predict: int) -> dict:
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "keep_alive": "5m",
        "options": {"num_ctx": num_ctx, "num_predict": num_predict, "temperature": 0},
    }
    if model.startswith("qwen3:"):
        payload["think"] = False
    return call("/api/chat", payload)


def measure(model: str, num_ctx: int) -> dict:
    row: dict = {"model": model, "num_ctx": num_ctx}
    unload(model)
    t0 = time.time()
    for attempt in range(2):  # the first cold load after an Ollama restart can return HTTP 500
        try:
            chat(model, num_ctx, "Say OK.", 4)
            break
        except Exception as e:  # load failure (e.g. out of memory)
            if attempt == 1:
                row["error"] = f"load failed: {e}"
                return row
            time.sleep(5)
    row["load_s"] = round(time.time() - t0, 1)
    info = loaded_info(model) or {}
    size, size_vram = info.get("size", 0), info.get("size_vram", 0)
    row["size_gb"] = round(size / 1e9, 2)
    row["size_vram_gb"] = round(size_vram / 1e9, 2)
    row["fully_in_vram"] = bool(size) and size_vram >= size
    row["ollama_context_length"] = info.get("context_length")
    row["gpu_used_mib"] = gpu_used_mib()
    if not row["fully_in_vram"]:
        return row

    fill = min(int(num_ctx * FILL_RATIO), FILL_CAP)
    prompt = filler(fill) + "\n\nIn one paragraph, describe what kind of data the rows above contain."
    try:
        r = chat(model, num_ctx, prompt, GEN_TOKENS)
    except Exception as e:
        row["error"] = f"generation failed: {e}"
        return row
    pe_n, pe_d = r.get("prompt_eval_count", 0), r.get("prompt_eval_duration", 1)
    ev_n, ev_d = r.get("eval_count", 0), r.get("eval_duration", 1)
    row["prompt_tokens"] = pe_n
    row["prompt_tok_s"] = round(pe_n / (pe_d / 1e9), 1)
    row["output_tokens"] = ev_n
    row["gen_tok_s"] = round(ev_n / (ev_d / 1e9), 1)
    row["gpu_used_mib_after"] = gpu_used_mib()
    return row


def to_markdown(meta: dict, rows: list[dict]) -> str:
    out = [
        f"# VRAM and speed measurement — {meta['date']}",
        "",
        f"GPU: {meta['gpu']}. Ollama {meta['ollama_version']}. "
        f"Prompt filled to {int(FILL_RATIO * 100)}% of context (cap {FILL_CAP} tokens), {GEN_TOKENS} output tokens, temperature 0.",
        "",
        "| Model | num_ctx | Fully in VRAM | Size / in VRAM (GB) | Prompt tokens | Prompt tok/s | Gen tok/s | Note |",
        "| :--- | ---: | :---: | ---: | ---: | ---: | ---: | :--- |",
    ]
    for r in rows:
        out.append(
            f"| {r['model']} | {r['num_ctx']} | {'yes' if r.get('fully_in_vram') else 'no'} "
            f"| {r.get('size_gb', '')} / {r.get('size_vram_gb', '')} | {r.get('prompt_tokens', '')} "
            f"| {r.get('prompt_tok_s', '')} | {r.get('gen_tok_s', '')} | {r.get('error', '')} |"
        )
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=DEFAULT_MODELS)
    ap.add_argument("--ctx", nargs="+", type=int, default=DEFAULT_CTX)
    args = ap.parse_args()

    gpu = subprocess.run(
        ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
        capture_output=True, text=True,
    ).stdout.strip()
    meta = {
        "date": dt.datetime.now().isoformat(timespec="seconds"),
        "gpu": gpu,
        "ollama_version": call("/api/version").get("version"),
    }
    rows = []
    for model in args.models:
        for ctx in args.ctx:
            print(f"-> {model} num_ctx={ctx}", flush=True)
            row = measure(model, ctx)
            print("   ", json.dumps(row), flush=True)
            rows.append(row)
            if not row.get("fully_in_vram"):
                break  # larger contexts will not fit either
        unload(model)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    meta["flash_attention"] = os.environ.get("OLLAMA_FLASH_ATTENTION", "default")
    meta["kv_cache_type"] = os.environ.get("OLLAMA_KV_CACHE_TYPE", "default")
    tag = os.environ.get("MEASURE_TAG", "")
    stamp = dt.date.today().isoformat() + "-" + "_".join(m.replace(":", "-") for m in args.models) + (f"-{tag}" if tag else "")
    (RESULTS_DIR / f"vram-{stamp}.json").write_text(json.dumps({"meta": meta, "rows": rows}, indent=2))
    (RESULTS_DIR / f"vram-{stamp}.md").write_text(to_markdown(meta, rows), encoding="utf-8")
    print(f"written to {RESULTS_DIR}")


if __name__ == "__main__":
    main()
