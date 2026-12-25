# Results

A patient report counts as correct only when all nine fields are right. A journal answer counts only when both lists match the annotators. Order and capital letters do not matter.

An untuned answer is still scored if its JSON is wrapped in extra text. If the JSON cannot be read at all, the answer counts as wrong.

## Patient messages: 1 to 36 of 80

Tuning fixed 35 messages and broke none.

| Field | Untuned | Tuned |
|---|---:|---:|
| Who is reporting | 34 | 80 |
| Medicine blamed | 72 | 80 |
| Side effect: yes or no | 78 | 80 |
| Days until it started | 52 | 78 |
| How it ended | 50 | 76 |
| What was done | 39 | 75 |
| Other medicines | 52 | 70 |
| How serious | 52 | 67 |
| Reactions | 24 | 55 |

### What it learned

- **"After three weeks" means 21 days.** Right in 0 of 11 messages before, 10 of 11 after. The untuned model usually answered 3.
- **A question is not a side effect.** All 14 messages without a side effect are fully right, up from none.
- **Stop copying the menu.** Four untuned answers listed all 26 allowed reactions. No tuned answer does.

## Journal sentences: 52 to 61 of 100

Tuning fixed 14 sentences and broke 5. With 100 sentences, part of this gain could be luck.

Matching is strict: "nonproductive cough" is wrong if the annotators marked "cough". If overlapping words were accepted, the scores would be 66 before and 76 after.

## What still fails

![Serious messages given the right label](images/06_serious_reports.png)

| Failure | How often | Likely cause |
|---|---|---|
| "Kept on the ward for three days" is not seen as a hospital stay | 8 of 12 missed. Untuned missed 6 | Every hospital stay in training used the word "hospital" |
| "Nearly died" is labelled `death` | 5 of 5 | Training had one life-threatening sentence, and it contained the label |
| "The room was going round and round" becomes a seizure or breathlessness | 5 of 5 | The wording was new, and tuning taught the model to always pick a term |
| Swollen eyelids and lips get an extra, wrong symptom | 8 of 8 | The wording was new. Facial swelling itself was always found |
| "Iron tablets" becomes "iron" | 10 of 10. Untuned got 5 right | Mostly strict scoring. Accepting "iron" would give 43 of 80 |

The tuned model flags 15 of 23 serious messages. All 8 it misses are hospital stays.

Every remaining error, with the message and both answers: [`error_analysis.md`](../results/2b/error_analysis.md).

## Why validation said 100%

![Validation reaches 100% while the test on new wording scores 45%](images/04_validation_vs_test.png)

Validation messages are new, but they are built from the same phrases as training. They ask, "Can you handle phrases you have studied?" The test asks, "Can you handle a new way of saying it?" Only the second question matters in real use.

## What this does not show

- How the model does on real patient messages, which are longer and messier.
- Whether fine-tuning beats a larger model, forced JSON output, or a few examples in the prompt. We did not compare them.
- Precise rates for rare cases. Only 2 to 12 test messages cover each seriousness criterion.

## Files

| File | What it holds |
|---|---|
| [`summary.json`](../results/2b/summary.json) | The counts on this page |
| [`error_analysis.md`](../results/2b/error_analysis.md) | Every patient message still wrong |
| [`before.public.json`](../results/2b/before.public.json), [`after.public.json`](../results/2b/after.public.json) | All 80 patient messages with raw answers, and scores only for journal sentences |
| [`report.html`](../results/2b/report.html) | Interactive report. Download it and open it in a browser |
