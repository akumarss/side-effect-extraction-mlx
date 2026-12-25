"""Runs MLX-LM's own LoRA trainer and also saves loss and peak memory for the report."""
import argparse, json, types, yaml
from pathlib import Path
import mlx_lm.lora as lora
from mlx_lm.tuner.callbacks import TrainingCallback


class SaveLosses(TrainingCallback):
    def __init__(self, path):
        self.path = path
        path.write_text("")

    def write(self, kind, loss, info):
        with self.path.open("a") as f:
            f.write(json.dumps({"kind": kind, "step": info["iteration"], "loss": float(loss), "peak_gb": info.get("peak_memory")}) + "\n")

    def on_train_loss_report(self, info):
        self.write("train", info["train_loss"], info)
        print(f"      peak memory so far: {info['peak_memory']:.1f} GB")

    def on_val_loss_report(self, info):
        self.write("valid", info["val_loss"], info)


ap = argparse.ArgumentParser()
ap.add_argument("--config", required=True)
cfg = yaml.safe_load(open(ap.parse_args().config))
out = Path("results") / Path(cfg["adapter_path"]).name
out.mkdir(parents=True, exist_ok=True)
callback = SaveLosses(out / "losses.jsonl")
lora.get_reporting_callbacks = lambda *a, **k: callback
lora.run(types.SimpleNamespace(**{**lora.CONFIG_DEFAULTS, **cfg}))
