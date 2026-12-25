# Model card: side-effect extraction adapter

| | |
|---|---|
| Type | LoRA adapter, 5,606,400 numbers, 22 MB |
| Base model | `mlx-community/Qwen3.5-2B-MLX-4bit`, a 4-bit version of Qwen3.5-2B (Apache 2.0) |
| Location | [`adapters/2b/`](../adapters/2b) |
| Runs with | MLX-LM on Apple Silicon |
| Language | English |

## Use it for

Learning how fine-tuning changes a small model, and trying ideas for structured extraction.

## Do not use it for

- Deciding whether a real case is serious, or closing a case without a person.
- Medical advice, or reports to a regulator.
- Real patient messages that have not been de-identified and approved for this use.

## Use it from Python

Use the prompt from `src/common.py`. The adapter was trained with that exact text, and another prompt may give worse answers.

```python
import sys
sys.path.insert(0, "src")
from mlx_lm import load
from common import parse
from evaluate import ask

model, tok = load("mlx-community/Qwen3.5-2B-MLX-4bit", adapter_path="adapters/2b")
report, clean = parse(ask(model, tok, "report", "I started ramipril 5 mg and got a dry cough."))
print(report)   # None if the answer was not valid JSON
```

## Trained on

430 made-up patient messages and 370 journal sentences from ADE Corpus V2, whose licence is listed as unknown. See [data](../data/README.md).

## Scores

36 of 80 patient messages and 61 of 100 journal sentences fully right. See [results](RESULTS.md).

## Known risks

- **Misses hospital stays** described without the word "hospital": 8 of 12.
- **Labels "nearly died" as a death:** 5 of 5.
- **Sounds sure when it is wrong.** It picks an allowed term even for wording it has not seen, so errors look tidy.
- **Narrow seriousness check.** It covers four criteria. Real drug safety work also counts birth defects and other medically important events.
