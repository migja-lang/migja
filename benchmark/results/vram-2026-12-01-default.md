# VRAM and speed measurement — 2026-12-01T13:50:12

GPU: NVIDIA GeForce RTX 4090, 24564 MiB. Ollama 0.40.18. Prompt filled to 75% of context (cap 49152 tokens), 256 output tokens, temperature 0.

| Model | num_ctx | Fully in VRAM | Size / in VRAM (GB) | Prompt tokens | Prompt tok/s | Gen tok/s | Note |
| :--- | ---: | :---: | ---: | ---: | ---: | ---: | :--- |
| qwen3-coder:30b | 8192 | no |  /  |  |  |  | load failed: HTTP Error 500: Internal Server Error |
| qwen3:8b | 8192 | yes | 6.31 / 6.31 | 4098 | 8743.3 | 141.4 |  |
| qwen3:8b | 16384 | yes | 7.54 / 7.54 | 8194 | 10276.9 | 130.4 |  |
| qwen3:8b | 32768 | yes | 9.99 / 9.99 | 16386 | 9349.6 | 111.6 |  |
| qwen3:8b | 65536 | yes | 11.51 / 11.51 | 20482 | 8712.9 | 104.2 |  |
| qwen3:8b | 131072 | yes | 11.51 / 11.51 | 20482 | 8693.6 | 104.1 |  |
