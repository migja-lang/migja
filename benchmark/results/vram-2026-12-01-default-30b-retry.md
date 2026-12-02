# VRAM and speed measurement — 2026-12-01T13:52:26

GPU: NVIDIA GeForce RTX 4090, 24564 MiB. Ollama 0.40.18. Prompt filled to 75% of context (cap 49152 tokens), 256 output tokens, temperature 0.

| Model | num_ctx | Fully in VRAM | Size / in VRAM (GB) | Prompt tokens | Prompt tok/s | Gen tok/s | Note |
| :--- | ---: | :---: | ---: | ---: | ---: | ---: | :--- |
| qwen3-coder:30b | 8192 | yes | 19.28 / 19.28 |  |  |  | generation failed: HTTP Error 500: Internal Server Error |
| qwen3-coder:30b | 16384 | no |  /  |  |  |  | load failed: HTTP Error 500: Internal Server Error |
