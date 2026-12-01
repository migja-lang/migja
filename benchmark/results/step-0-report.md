# Step 0 report: environment (2026-12-01)

Machine: RTX 4090 (24 GB, ~1.3 GB used by the desktop), 32 GB RAM, Windows 11, Ollama 0.40.18. Raw data in the `vram-2026-12-01-*` files in this folder.

Method: for each context size the model is loaded, checked to be fully in VRAM, then given a prompt that fills 75% of the context (capped at ~49K tokens) and asked for up to 256 output tokens.

## P0-1: context budget and speed

### Qwen3-8B (`qwen3:8b`, Q4)

| Setting | Max context | VRAM at max context | Prompt speed | Generation speed |
| :--- | ---: | ---: | ---: | ---: |
| Ollama defaults | 40,960 (model maximum) | 11.5 GB | 8,700–10,300 tok/s | 141 tok/s (4K prompt) → 104 tok/s (20K prompt) |
| Flash attention + 8-bit KV cache | 40,960 (model maximum) | 8.7 GB | 7,600–8,400 tok/s | 116 tok/s (4K prompt) → 103 tok/s (20K prompt) |

The 8B reaches its own maximum context with more than half the card free. Context is not a constraint for the specialist model.

### Qwen3-Coder 30B (`qwen3-coder:30b`, Q4, MoE)

| Setting | 8K context | 16K context | 32K context |
| :--- | :--- | :--- | :--- |
| Ollama defaults | Loads (19.3 GB), but a 4K prompt fails: out of memory allocating a 1.5 GB compute buffer | Does not load | Not tried |
| Flash attention + 8-bit KV cache | Works: 7,200 tok/s prompt, **191 tok/s** generation | Loads (19.4 GB), a 12K prompt fails out of memory | Does not load |

The weights alone take ~17.5 GB. On this card the 30B works at 8K context only with flash attention and an 8-bit KV cache.

**Correction to an earlier estimate:** during planning the agent estimated the 30B would fit ~32K tokens. That was wrong. The original proposal's 8K–16K assumption was right, and for practical use it is closer to 8K. This strengthens the context argument for the thesis: the general 30B model is the one that runs out of room, and the specialist 8B has room to spare.

Not measured yet: a smaller prompt batch size (`num_batch`) may shrink the compute buffer enough to run the 30B at 16K.

## P0-2: training stack

Unsloth runs natively on Windows; WSL is not needed. A QLoRA run on `unsloth/Qwen3-8B-unsloth-bnb-4bit` (10 examples, 10 steps, rank 16) trained, saved the adapter, reloaded it and generated:

| Metric | Value |
| :--- | :--- |
| Training runtime (10 steps) | 5.9 s |
| Load + train + save | 20 s |
| Peak training VRAM | 8.9 GB |
| Loss | 6.1 → 2.6 |
| Adapter size | 175 MB |

The sample output did not follow the patch format, which is expected after 10 steps. This run checks the toolchain only.

Pinned versions: `training/requirements.txt`.

### Issues found

- **Windows page file:** the page file is 4.3 GB (automatic). Holding two 8B models in RAM at once (training model + reloaded adapter) fails with `os error 1455`. The script now frees the first model before reloading. For larger runs, a fixed page file of 32 GB or more avoids this.
- **Attention kernels:** `xformers` does not load with torch 2.11 and `triton-windows` 3.9 lacks a kernel torch wants, so Unsloth falls back to PyTorch attention. Training works; it may be slower than on Linux. Worth checking before the full training runs in step 4.

## Step 0 check

- Both models' numbers recorded: **yes**.
- Dummy adapter trains and loads: **yes**.

Step 0 passes.

## Implications for the plan

- **Dataset generator:** `qwen3-coder:30b` is limited to ~8K context here. Generation prompts (grammar + graph excerpt + task) must stay under ~6K tokens. This fits the plan: the grammar spec has a 3,200-token cap.
- **Specialist:** an 8B adapter trains in under 9 GB and serves at ~100–140 tok/s with up to 40K context. A 300-token patch takes about 2–3 seconds to generate.
