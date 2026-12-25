"""Paste a message, get JSON.

python src/extract.py --config config/lora_2b.yaml "I started ramipril 5 mg and got a dry cough"
Add --base to see the untuned model's answer.
"""
import argparse, json, sys, yaml
from mlx_lm import load
from common import CRITERIA, parse
from evaluate import ask

ap = argparse.ArgumentParser()
ap.add_argument("text", nargs="?")
ap.add_argument("--config", default="config/lora_2b.yaml")
ap.add_argument("--base", action="store_true")
a = ap.parse_args()
cfg = yaml.safe_load(open(a.config))
text = a.text or sys.stdin.read()
model, tok = load(cfg["model"], adapter_path=None if a.base else cfg["adapter_path"])
raw = ask(model, tok, "report", text)
obj, _ = parse(raw)
if obj is None:
    sys.exit("The model did not return valid JSON:\n" + raw)
# Seriousness is a plain rule in code, not the model's opinion.
found = obj.get("criteria") if isinstance(obj.get("criteria"), list) else []
obj["serious"] = any(c in CRITERIA for c in found)
obj["needs_human_review"] = True
print(json.dumps(obj, indent=2, ensure_ascii=False))
