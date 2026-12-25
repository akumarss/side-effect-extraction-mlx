# Training log

One full run on 25 December 2026, on a MacBook with an M2 chip and 16 GB of memory.

## Environment

| | |
|---|---|
| Base model | `mlx-community/Qwen3.5-2B-MLX-4bit` |
| MLX-LM | 0.32.2 |
| MLX | 0.33.0 |
| Python | 3.13 |

## Settings

The full file is [`config/lora_2b.yaml`](../config/lora_2b.yaml).

| Setting | Value | In plain words |
|---|---|---|
| `num_layers` | 16 | Add LoRA to the last 16 layers only |
| `rank` | 8 | Size of the adapter |
| `scale` | 20 | How strongly the adapter acts |
| `learning_rate` | 0.00001 | How big each correction is. With scale 20, a higher rate can make training collapse |
| `batch_size` | 1 | One example in memory at a time |
| `grad_accumulation_steps` | 4 | Collect feedback from 4 examples, then correct once |
| `iters` | 1,600 | Two passes over 800 examples |
| `mask_prompt` | true | Learn only the answer, not the prompt |
| `grad_checkpoint` | true | Less memory, a bit slower |
| `seed` | 7 | Same example order each time |

## What it cost

| | |
|---|---|
| Training time, including validation checks | about 2 hours (4.6 seconds per step) |
| Weight updates | 400 |
| Peak memory reported by MLX | 4.1 GB |
| Numbers trained | 5,606,400 |
| Adapter size | 22 MB |
| Scoring 180 test examples | about 3.5 minutes, including loading the model |

Times come from the file timestamps of the run.

## The loop

![Read, guess, compare, correct, repeat](images/03_training_loop.png)

## Loss

![Training and validation loss](images/07_loss_curve.png)

| Step | Validation loss | Patient messages right (of 20) | Journal sentences right (of 20) |
|---:|---:|---:|---:|
| 0 | 0.636 | 0 | 9 |
| 200 | 0.017 | 18 | 12 |
| 400 | 0.028 | 19 | 12 |
| 600 | 0.016 | 20 | 10 |
| 800 | 0.020 | 17 | 11 |
| 1,000 | 0.011 | 20 | 12 |
| 1,200 | 0.025 | 19 | 11 |
| 1,400 | 0.018 | 20 | 11 |
| 1,600 | 0.011 | 20 | 13 |

- Most of the drop came in the first 200 steps, about 16 minutes.
- After that the scores wobble. With 20 examples, one answer moves a score by 5 points.
- The final checkpoint was used for the test. The others were not tested, so we cannot say whether a shorter run would score the same.

Raw logs: [`losses.jsonl`](../results/2b/losses.jsonl) and [`curve.json`](../results/2b/curve.json).

## Will I get the same numbers?

The made-up data and the split are fixed by seeds, and answers are generated without randomness. Small differences are still possible with other chips or MLX versions.
