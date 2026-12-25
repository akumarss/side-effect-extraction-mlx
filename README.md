# Side-effect report extraction: fine-tuning Qwen3.5-2B on a MacBook

Fine-tunes a small open model to turn a patient's message into a structured side-effect report. Everything runs locally on an Apple Silicon Mac: data, training, scoring and the finished model.

![A made-up patient message and the nine-field JSON report the tuned model returns](docs/images/01_message_to_report.png)

> **This is a learning demo, not a medical or regulatory tool.** The tuned model missed 8 of 23 serious reports in our test. A person must review every result.

## Results

One full run on 25 December 2026. Both models got the same prompts and the same unseen test data.

| Test | Untuned | Tuned |
|---|---:|---:|
| Patient messages with all nine fields right | 1 of 80 | **36 of 80** |
| Journal sentences fully right | 52 of 100 | **61 of 100** |
| Valid JSON with no extra text, patient messages | 79 of 80 | **80 of 80** |
| Valid JSON with no extra text, journal sentences | 92 of 100 | **100 of 100** |
| Serious messages flagged as serious | 12 of 23 | **15 of 23** |
| False alarms for serious | 5 | **0** |

![Nine fields before and after tuning](docs/images/05_fields_before_after.png)

**What to know before trusting these numbers**

- **Validation scored 100%, the final test 45%.** The validation messages reuse the training wording. The test uses new wording. See [why](docs/RESULTS.md#why-validation-said-100).
- **Hospital stays got worse,** from 6 to 4 found out of 12.
- **"Nearly died" was labelled as a death** in all 5 test messages.
- **The patient messages are made up.** Nothing here shows how the model does on real ones.

Full details: [results](docs/RESULTS.md) · [every remaining error](results/2b/error_analysis.md) · [training](docs/TRAINING.md) · [data](data/README.md) · [model card](docs/MODEL_CARD.md)

## Quick start

You need an Apple Silicon Mac, Python 3.10 or newer, and a few GB of free disk. The project was run on an M2 with 16 GB.

### Use the trained adapter (no training)

The adapter is in this repo, so this works straight after cloning. The first run downloads the base model.

```bash
./run.sh setup
.venv/bin/python src/extract.py "My father took ibuprofen and vomited blood. He was admitted."
```

Add `--base` to see what the untuned model says to the same message.

### Repeat the whole experiment

```bash
QUICK=1 ./run.sh all            # short trial: 200 steps, 20 test examples
caffeinate -i ./run.sh all      # full run: 1,600 steps, 180 test examples
open results/2b/report.html
```

The full training took about 2 hours. Keep the Mac plugged in. A new run moves the current adapter to `adapters/2b-old-<date>`, so nothing is lost.

### Run the checks (any computer, no model needed)

```bash
python3 -m unittest discover tests
```

## The output

| Field | Meaning | Values |
|---|---|---|
| `adverse_event` | Was a side effect reported? | `true`, `false` |
| `suspect_drugs` | Medicines blamed | Names without the dose |
| `other_drugs` | Other medicines mentioned | Names without the dose |
| `reactions` | What happened | 26 allowed terms, listed in `src/common.py` |
| `criteria` | Why it is serious | `death`, `life_threatening`, `hospitalisation`, `disability` |
| `onset_days` | Days from first dose to reaction | Whole number or `null` |
| `action` | What was done with the medicine | `stopped`, `reduced`, `continued`, `unknown` |
| `outcome` | How it ended | `recovered`, `recovering`, `not_recovered`, `fatal`, `unknown` |
| `reporter` | Who is reporting | `patient`, `caregiver`, `health_professional` |

`src/extract.py` then adds two fields in plain code: `serious`, which is true when any criterion is found, and `needs_human_review`, which is always true.

## How it works

```mermaid
flowchart LR
    A[synth.py<br/>made-up messages] --> C[prepare_data.py]
    B[ADE Corpus V2<br/>journal sentences] --> C
    C --> D[evaluate.py<br/>score untuned model]
    C --> E[train.py<br/>LoRA with MLX-LM]
    D --> G[report.py and analyze.py]
    E --> F[evaluate.py<br/>score tuned model]
    F --> G
```

| Step | Command | What it does |
|---|---|---|
| 1 | `./run.sh setup` | Creates `.venv` and installs MLX-LM |
| 2 | `./run.sh data` | Builds the messages, downloads the corpus, checks its fingerprint |
| 3 | `./run.sh check` | Checks the Mac, the prompt format and example lengths |
| 4 | `./run.sh before` | Scores the untuned model |
| 5 | `./run.sh train` | Trains the adapter |
| 6 | `./run.sh after` | Scores the tuned model on the same examples |
| 7 | `./run.sh curve` | Scores every checkpoint on validation data |
| 8 | `./run.sh report` | Builds the HTML report |
| 9 | `./run.sh analyze` | Builds the publishable results and error list |

## What is in the repo

```text
config/              LoRA settings for the 2B and 4B models
src/                 data generator, training, scoring, reports, command-line tool
tests/               checks that run without a model
data/synthetic/      all 550 made-up messages with their right answers
adapters/2b/         the trained adapter (22 MB) and its settings
results/2b/          scores, losses, answers, HTML report, error analysis
docs/                training log, results, model card, images
run.sh               runs any step, or all of them
```

**Left out on purpose:** the ADE Corpus and raw answers that quote it, because its licence is listed as unknown. `./run.sh data` downloads it to your Mac. The base model and in-between checkpoints are also left out.

## Troubleshooting

- **Out of memory:** in `config/lora_2b.yaml`, set `num_layers` to 8, then 4.
- **Try the larger model:** `MODEL=4b ./run.sh all`. It is tight on 16 GB, and we have not run it.
- **"differs from the version this project was tested with":** the corpus download changed or was cut short. Delete the named file and retry, or run `.venv/bin/python src/prepare_data.py --synthetic-only`.
- **Validation loss rises while training loss falls:** the model is memorising. Lower `iters`.

## Next steps

1. Write many more phrasings for each label, starting with hospital stays and life-threatening events.
2. Give validation its own wording, different from both training and test.
3. Write a new final test. This one has been studied, so it can no longer surprise us.
4. Compare with a few examples in the prompt, forced JSON output, and the 4B model.

## Credits and licences

- **Base model:** [Qwen3.5-2B](https://huggingface.co/Qwen/Qwen3.5-2B), Apache 2.0, in a 4-bit version from `mlx-community`.
- **Training:** [MLX-LM](https://github.com/ml-explore/mlx-lm), using [LoRA](https://arxiv.org/abs/2106.09685) (Hu et al., 2021).
- **Journal sentences:** [ADE Corpus V2](https://huggingface.co/datasets/ade-benchmark-corpus/ade_corpus_v2), licence unknown. Please cite Gurulingappa et al., *Development of a benchmark corpus to support the automatic extraction of drug-related adverse effects from medical case reports*, Journal of Biomedical Informatics 45(5), 885–892, 2012.

The adapter was partly trained on that corpus. Check the corpus terms before any commercial use.
