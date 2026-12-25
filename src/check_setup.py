"""Checks the Mac, the data and what the model will actually learn, before the long run."""
import argparse, os, platform, yaml
from pathlib import Path
from mlx_lm import load
from common import read_jsonl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    cfg = yaml.safe_load(open(ap.parse_args().config))
    ram = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 2**30
    print(f"Machine: {platform.system()} {platform.machine()}, {ram:.0f} GB memory")
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"):
        print("WARNING: not an Apple Silicon Mac (or Python is running under Rosetta). Training will be very slow.")
    _, tok = load(cfg["model"])
    longest = 0
    for split in ("train", "valid", "test"):
        for r in read_jsonl(Path(cfg["data"]) / f"{split}.jsonl"):
            m = r["messages"]
            full = tok.apply_chat_template(m, return_dict=False)
            head = tok.apply_chat_template(m[:-1], add_generation_prompt=True, return_dict=False)
            ask = tok.apply_chat_template(m[:-1], add_generation_prompt=True, enable_thinking=False, return_dict=False)
            # If this fails, the model would be trained on one format and asked in another.
            assert full[:len(ask)] == ask, "Training and inference prompts differ"
            # MLX-LM masks the first len(head) tokens. The answer itself must never be masked.
            assert len(head) <= len(ask), "Part of the answer would be masked"
            longest = max(longest, len(full))
    assert longest <= cfg["max_seq_length"], f"Longest example is {longest} tokens, over max_seq_length"
    print(f"Prompt format: OK. Longest example: {longest} tokens (limit {cfg['max_seq_length']})")
    print("\nThe model only learns to write this part (the prompt is masked):\n" + tok.decode(full[len(head):]))


if __name__ == "__main__":
    main()
