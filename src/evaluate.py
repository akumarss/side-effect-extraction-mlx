"""Scores a model. The untuned and tuned models get exactly the same prompts.

python src/evaluate.py --config config/lora_2b.yaml --tag before
python src/evaluate.py --config config/lora_2b.yaml --tag after --tuned
python src/evaluate.py --config config/lora_2b.yaml --curve      (every checkpoint, on validation data)
"""
import argparse, json, shutil, tempfile, time, yaml
from pathlib import Path
import mlx.core as mx
from mlx_lm import generate, load
from common import messages, parse, read_jsonl, score


def ask(model, tok, task, text):
    prompt = tok.apply_chat_template(messages(task, text), add_generation_prompt=True, enable_thinking=False, return_dict=False)
    return generate(model, tok, prompt=prompt, max_tokens=300)  # greedy, so repeatable


def run(model, tok, rows, label):
    out, t0 = [], time.time()
    for i, r in enumerate(rows, 1):
        raw = ask(model, tok, r["task"], r["text"])
        pred, clean = parse(raw)
        out.append({"task": r["task"], "text": r["text"], "gold": r["answer"], "pred": pred, "clean": clean, "raw": raw})
        if i % 20 == 0 or i == len(rows):
            mx.clear_cache()
            print(f"  {label}: {i}/{len(rows)} ({time.time() - t0:.0f}s)", flush=True)
    return out


def by_task(rows):
    return {t: score(t, [r for r in rows if r["task"] == t]) for t in ("report", "sentence") if any(r["task"] == t for r in rows)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--tag")
    ap.add_argument("--tuned", action="store_true")
    ap.add_argument("--curve", action="store_true")
    ap.add_argument("--limit", type=int, help="examples per task")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    adapters = Path(cfg["adapter_path"])
    results = Path("results") / adapters.name
    results.mkdir(parents=True, exist_ok=True)

    def rows(split, limit):
        data = read_jsonl(Path(cfg["data"]) / f"{split}.jsonl")
        return [r for t in ("report", "sentence") for r in [x for x in data if x["task"] == t][:limit]]

    if a.curve:
        data, curve = rows("valid", a.limit or 20), []
        for ck in [None] + sorted(adapters.glob("0*_adapters.safetensors")):
            step = int(ck.name.split("_")[0]) if ck else 0
            with tempfile.TemporaryDirectory() as tmp:
                if ck:
                    shutil.copy(ck, Path(tmp) / "adapters.safetensors")
                    shutil.copy(adapters / "adapter_config.json", tmp)
                model, tok = load(cfg["model"], adapter_path=tmp if ck else None)
                mx.eval(model.parameters())
            curve.append({"step": step, **{t: m["all_correct"] for t, m in by_task(run(model, tok, data, f"step {step}")).items()}})
            del model
            mx.clear_cache()
        (results / "curve.json").write_text(json.dumps(curve, indent=1))
        return

    if not a.tag:
        ap.error("--tag is needed unless --curve is used")
    model, tok = load(cfg["model"], adapter_path=str(adapters) if a.tuned else None)
    out = run(model, tok, rows("test", a.limit), a.tag)
    metrics = by_task(out)
    (results / f"{a.tag}.json").write_text(json.dumps({"model": cfg["model"], "tuned": a.tuned, "metrics": metrics, "rows": out}, ensure_ascii=False, indent=1))
    for t, m in metrics.items():
        print(f"{a.tag} / {t}: " + ", ".join(f"{k} {v:.0%}" for k, v in m.items() if not k.endswith(("_precision", "_recall"))))


if __name__ == "__main__":
    main()
