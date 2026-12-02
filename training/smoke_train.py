"""Phase 0 / P0-2: prove the QLoRA stack works on this machine.

Trains a LoRA adapter on Qwen3-8B (4-bit) with 10 toy examples for a few steps,
saves it, reloads it and generates once. It checks the toolchain, not quality.

Usage:
  .venv\\Scripts\\python training\\smoke_train.py
"""

from __future__ import annotations

import json
import pathlib
import time

import unsloth  # noqa: F401  (must be imported before transformers/trl)
from unsloth import FastLanguageModel
from datasets import Dataset
from trl import SFTConfig, SFTTrainer

BASE = "unsloth/Qwen3-8B-unsloth-bnb-4bit"
OUT = pathlib.Path(__file__).parent / "outputs" / "smoke-adapter"
RESULT = pathlib.Path(__file__).parents[1] / "benchmark" / "results" / "smoke-train.json"

EXAMPLES = [
    ("Add a table for products with name and price.",
     '{"op":"add","path":"/nodes/db:products","value":{"kind":"db","cols":{"id":"int pk","name":"str","price":"f64"}}}'),
    ("Add a table for customers with name and email.",
     '{"op":"add","path":"/nodes/db:customers","value":{"kind":"db","cols":{"id":"int pk","name":"str","email":"str"}}}'),
    ("Add a boolean state called vip, default false.",
     '{"op":"add","path":"/nodes/state:vip","value":{"kind":"state","type":"bool","default":false}}'),
    ("Add a route / that shows the inventory view.",
     '{"op":"add","path":"/nodes/route:/","value":{"kind":"route","view":"view:inventory"}}'),
    ("Remove the customers table.",
     '{"op":"remove","path":"/nodes/db:customers"}'),
    ("Add a stock column of type int to products.",
     '{"op":"add","path":"/nodes/db:products/cols/stock","value":"int"}'),
    ("Add a list state called cart of CartItem.",
     '{"op":"add","path":"/nodes/state:cart","value":{"kind":"state","type":"list<CartItem>","default":[]}}'),
    ("Add a route /sales that shows the sales view.",
     '{"op":"add","path":"/nodes/route:/sales","value":{"kind":"route","view":"view:sales"}}'),
    ("Add a table for sales with product_id and qty.",
     '{"op":"add","path":"/nodes/db:sales","value":{"kind":"db","cols":{"id":"int pk","product_id":"int","qty":"int"}}}'),
    ("Rename the price column type to f64.",
     '{"op":"replace","path":"/nodes/db:products/cols/price","value":"f64"}'),
]


def main() -> None:
    t0 = time.time()
    model, tok = FastLanguageModel.from_pretrained(BASE, max_seq_length=1024, load_in_4bit=True)
    model = FastLanguageModel.get_peft_model(
        model, r=16, lora_alpha=16, lora_dropout=0,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
        use_gradient_checkpointing="unsloth",
    )

    def fmt(task: str, patch: str) -> str:
        msgs = [{"role": "user", "content": task}, {"role": "assistant", "content": patch}]
        return tok.apply_chat_template(msgs, tokenize=False, enable_thinking=False)

    ds = Dataset.from_list([{"text": fmt(t, p)} for t, p in EXAMPLES])
    trainer = SFTTrainer(
        model=model, tokenizer=tok, train_dataset=ds,
        args=SFTConfig(
            dataset_text_field="text", per_device_train_batch_size=2, max_steps=10,
            learning_rate=2e-4, logging_steps=1, output_dir=str(OUT.parent / "smoke-run"),
            report_to="none", seed=0,
        ),
    )
    stats = trainer.train()
    model.save_pretrained(str(OUT))
    tok.save_pretrained(str(OUT))
    train_s = time.time() - t0

    # Free the training model first: with a small Windows page file, two 8B loads
    # at once exhaust the commit limit (os error 1455).
    import gc
    import torch
    peak_train_vram = torch.cuda.max_memory_reserved() / 1e9
    del trainer, model
    gc.collect()
    torch.cuda.empty_cache()

    # Reload the saved adapter and generate once.
    model2, tok2 = FastLanguageModel.from_pretrained(str(OUT), max_seq_length=1024, load_in_4bit=True)
    FastLanguageModel.for_inference(model2)
    prompt = tok2.apply_chat_template(
        [{"role": "user", "content": "Add a table for suppliers with name and phone."}],
        tokenize=False, add_generation_prompt=True, enable_thinking=False,
    )
    ids = tok2(prompt, return_tensors="pt").to("cuda")
    out = model2.generate(**ids, max_new_tokens=80, do_sample=False)
    text = tok2.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True)

    result = {
        "base": BASE,
        "examples": len(EXAMPLES),
        "steps": 10,
        "mean_train_loss": round(stats.training_loss, 3),
        "train_and_save_s": round(train_s, 1),
        "peak_train_vram_gb": round(peak_train_vram, 2),
        "sample_output": text.strip(),
    }
    RESULT.parent.mkdir(parents=True, exist_ok=True)
    RESULT.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
