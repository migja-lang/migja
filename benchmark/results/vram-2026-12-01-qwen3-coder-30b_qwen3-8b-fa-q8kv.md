# VRAM and speed measurement — 2026-12-01T13:54:10

GPU: NVIDIA GeForce RTX 4090, 24564 MiB. Ollama 0.40.18. Prompt filled to 75% of context (cap 49152 tokens), 256 output tokens, temperature 0.

| Model | num_ctx | Fully in VRAM | Size / in VRAM (GB) | Prompt tokens | Prompt tok/s | Gen tok/s | Note |
| :--- | ---: | :---: | ---: | ---: | ---: | ---: | :--- |
| qwen3-coder:30b | 8192 | yes | 18.9 / 18.9 | 4098 | 7205.4 | 190.9 |  |
| qwen3-coder:30b | 16384 | yes | 19.35 / 19.35 |  |  |  | generation failed: HTTP Error 500: Internal Server Error |
| qwen3-coder:30b | 32768 | no |  /  |  |  |  | load failed: HTTP Error 500: Internal Server Error |
| qwen3:8b | 8192 | yes | 5.75 / 5.75 | 4098 | 7582.1 | 115.7 |  |
| qwen3:8b | 16384 | yes | 6.41 / 6.41 | 8194 | 8449.4 | 107.3 |  |
| qwen3:8b | 32768 | yes | 7.72 / 7.72 | 16386 | 8301.3 | 109.3 |  |
| qwen3:8b | 65536 | yes | 8.68 / 8.68 | 20482 | 7907.5 | 103.2 |  |
| qwen3:8b | 131072 | yes | 8.68 / 8.68 | 20482 | 8032.9 | 103.4 |  |
