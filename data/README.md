# Data

| Source | Train | Validation | Test | Who wrote the right answers |
|---|---:|---:|---:|---|
| Made-up patient messages | 430 | 40 | 80 | The script that wrote the message |
| ADE Corpus V2 journal sentences | 370 | 40 | 100 | The corpus annotators |
| **Total** | **800** | **80** | **180** | |

## Made-up patient messages (`synthetic/`, committed)

`src/synth.py` builds each message from phrase lists, so the right answer is always known. No real patient data is used. A fixed seed means the same messages come out every time, and a test checks this.

- **About 1 in 5 messages report no side effect,** such as a question about price. The right answer has empty lists.
- **About 1 in 4 are typed in a hurry:** no capitals, and sometimes "dr", "bcoz" or missing full stops.
- **Traps include** symptoms the patient did *not* have, other long-term medicines, and emergency visits without admission.

One line looks like this:

```json
{"task": "report", "source": "synthetic", "text": "I took ...", "answer": {"adverse_event": true, "...": "..."}}
```

### How the test differs from training

| | Training and validation | Test |
|---|---|---|
| Medicines | 14 | 9 different ones |
| Reaction wording | "I was light-headed" | "the room was going round and round" |
| Dates | "two weeks later" | "a fortnight after the first tablet" |
| Hospital stay | "I was admitted to hospital for two nights" | "They kept me on the ward for three days" |

![Training wording beside test wording](../docs/images/02_training_vs_test_wording.png)

### Known weaknesses

- **Validation shares the training wording,** so it cannot warn about new phrasing.
- **Some labels have too few phrasings.** All 13 life-threatening examples in training use one sentence: "The doctors said it was life-threatening". All 70 hospital stays use the word "hospital".
- **The messages are short and tidy** compared with what real people write.

## ADE Corpus V2 (downloaded, not committed)

Real sentences from medical case reports, with medicines and side effects marked. `./run.sh data` downloads two files to `data/raw/`, checks their SHA-256 fingerprints and builds `data/final/`.

Sentences are split by article, so no article appears in both training and test. Sentences that mention a test medicine are kept out of training and validation.

The licence is listed as unknown, so the text is not in this repo. To train without it, run `.venv/bin/python src/prepare_data.py --synthetic-only`.
