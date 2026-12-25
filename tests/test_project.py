"""Fast checks that need no model, no Mac and no downloads.

python3 -m unittest discover tests
"""
import json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import synth
from common import CRITERIA, TERMS, is_correct, parse, read_jsonl, same_value


class Scoring(unittest.TestCase):
    def test_parse_accepts_wrapped_json_but_marks_it_unclean(self):
        self.assertEqual(parse('{"a": 1}'), ({"a": 1}, True))
        self.assertEqual(parse('Sure!\n```json\n{"a": 1}\n```'), ({"a": 1}, False))
        self.assertEqual(parse('{"drugs": [aspirin]}'), (None, False))

    def test_zero_is_not_false(self):
        self.assertFalse(same_value(0, False))
        self.assertFalse(same_value(0, None))

    def test_one_wrong_field_fails_the_report(self):
        gold = synth.build(1, synth.T, seed=3)[0]["answer"]
        self.assertTrue(is_correct("report", {"gold": gold, "pred": dict(gold)}))
        self.assertFalse(is_correct("report", {"gold": gold, "pred": {**gold, "reporter": "nobody"}}))


class Data(unittest.TestCase):
    def setUp(self):
        self.rows = {k: read_jsonl(ROOT / f"data/synthetic/{k}.jsonl") for k in ("train", "valid", "test")}

    def test_generator_reproduces_the_committed_data(self):
        train = synth.build(430, synth.S, seed=1)
        self.assertEqual(train, self.rows["train"])
        self.assertEqual(synth.build(40, synth.S, seed=2, taken={r["text"] for r in train}), self.rows["valid"])
        self.assertEqual(synth.build(80, synth.T, seed=3), self.rows["test"])

    def test_test_medicines_never_appear_in_training(self):
        text = " ".join(r["text"].lower() for r in self.rows["train"])
        for drug in synth.DRUGS[synth.T]:
            self.assertNotIn(drug, text)

    def test_answers_use_only_allowed_terms(self):
        for rows in self.rows.values():
            for r in rows:
                self.assertLessEqual(set(r["answer"]["reactions"]), set(TERMS))
                self.assertLessEqual(set(r["answer"]["criteria"]), set(CRITERIA))


class PublishedResults(unittest.TestCase):
    def test_scores_match_and_no_journal_text_is_published(self):
        for tag, want in (("before", (1, 52)), ("after", (36, 61))):
            rows = json.loads((ROOT / f"results/2b/{tag}.public.json").read_text(encoding="utf-8"))["rows"]
            got = tuple(sum(r["correct"] for r in rows if r["task"] == t) for t in ("report", "sentence"))
            self.assertEqual(got, want)
            for r in rows:
                if r["task"] == "sentence":
                    self.assertTrue(r["text"].startswith("[not published"))
                    self.assertFalse({"gold", "pred", "raw"} & set(r))


if __name__ == "__main__":
    unittest.main()
