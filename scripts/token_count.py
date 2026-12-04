import json
import os
from pathlib import Path
from transformers import AutoTokenizer

TOKENIZER_NAME = os.getenv("PROMPT_TOKENIZER", "Qwen/Qwen3-1.7B")
tokenizer = AutoTokenizer.from_pretrained(TOKENIZER_NAME, use_fast=True)

def count(text):
    return len(tokenizer.encode(text, add_special_tokens=False))

def main():
    registry = Path("registry/prompts")
    latest = {}
    for p in sorted(registry.glob("*.json")):
        entry = json.loads(p.read_text(encoding="utf-8"))
        old = latest.get(entry["id"])
        version = tuple(map(int, entry["version"].split(".")))
        if old is None or version > tuple(map(int, old["version"].split("."))):
            latest[entry["id"]] = entry
    total = 0
    print(f"Active prompt token report using {TOKENIZER_NAME} (latest version per prompt ID)")
    for prompt_id, entry in sorted(latest.items()):
        n = count(entry["template"])
        total += n
        print(f"{prompt_id}@{entry['version']}: {n}")
    print(f"Active prompt count: {len(latest)}")
    print(f"Combined active template tokens: {total}")

if __name__ == "__main__":
    main()
