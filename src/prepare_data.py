"""Builds data/final from (1) synthetic messages and (2) the public ADE Corpus V2.

Run: python src/prepare_data.py [--synthetic-only]
"""
import argparse, collections, hashlib, random, re, subprocess
from pathlib import Path
import synth
from common import dumps, messages, write_jsonl

BASE = "https://raw.githubusercontent.com/trunghlt/AdverseDrugReaction/master/ADE-Corpus-V2/"
FILES = {"DRUG-AE.rel": "542cdc483ccc94927762eaf2c9a8ecac49a6c10037dda2895be6a6e20160f75a", "ADE-NEG.txt": "8f506c159042ce354fbf26981dc39971dde8f09b1158d94106eab1e516e53fcf"}
ROOT = Path(__file__).resolve().parent.parent


def fetch():
    raw = ROOT / "data/raw"
    raw.mkdir(parents=True, exist_ok=True)
    for name, want in FILES.items():
        path = raw / name
        if not path.exists():
            print("Downloading", name)
            subprocess.run(["curl", "-fsSL", "-o", str(path), BASE + name], check=True)
        got = hashlib.sha256(path.read_bytes()).hexdigest()
        if got != want:
            raise SystemExit(f"{name} differs from the version this project was tested with. Delete {path} and retry, or use --synthetic-only.")
    return raw


def public_rows(raw, rng):
    """Group by article (PubMed ID) so no article is in both training and test."""
    pos = collections.OrderedDict()
    for line in (raw / "DRUG-AE.rel").read_text(encoding="utf-8").splitlines():
        pmid, text, effect, _, _, drug, _, _ = line.split("|")
        d = pos.setdefault((pmid, text), {"drugs": [], "effects": []})
        for key, val in (("drugs", drug), ("effects", effect)):
            if val.casefold() not in [x.casefold() for x in d[key]]:
                d[key].append(val)
    rows, seen = [], set()
    for (pmid, text), d in pos.items():
        if 40 <= len(text) <= 400 and text not in seen:
            seen.add(text)
            low = text.casefold()
            ans = {k: sorted(v, key=lambda x: low.find(x.casefold())) for k, v in d.items()}
            if all(low.find(x.casefold()) >= 0 for v in ans.values() for x in v):
                rows.append((pmid, True, text, ans))
    for line in (raw / "ADE-NEG.txt").read_text(encoding="utf-8").splitlines():
        pmid, _, text = line.split(" ", 2)
        text = text.strip()
        if 40 <= len(text) <= 400 and text not in seen:
            seen.add(text)
            rows.append((pmid, False, text, {"drugs": [], "effects": []}))
    pmids = sorted({r[0] for r in rows})
    rng.shuffle(pmids)
    a, b = int(len(pmids) * .8), int(len(pmids) * .85)
    part = {p: "train" if i < a else "valid" if i < b else "test" for i, p in enumerate(pmids)}
    held_out = re.compile("|".join(synth.DRUGS[synth.T]), re.I)  # keep test medicines out of training
    pools = collections.defaultdict(list)
    for pmid, positive, text, ans in rows:
        if part[pmid] == "test" or not held_out.search(text):
            pools[part[pmid], positive].append({"task": "sentence", "source": "ade_corpus_v2", "id": pmid, "text": text, "answer": ans})
    out = {}
    for split, (n_pos, n_neg) in {"train": (290, 80), "valid": (30, 10), "test": (75, 25)}.items():
        out[split] = rng.sample(pools[split, True], n_pos) + rng.sample(pools[split, False], n_neg)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--synthetic-only", action="store_true")
    args = ap.parse_args()
    rng = random.Random(7)
    train = synth.build(430, synth.S, seed=1)
    valid = synth.build(40, synth.S, seed=2, taken={r["text"] for r in train})
    test = synth.build(80, synth.T, seed=3)
    splits = {"train": train, "valid": valid, "test": test}
    for k, rows in splits.items():
        (ROOT / "data/synthetic").mkdir(parents=True, exist_ok=True)
        write_jsonl(ROOT / f"data/synthetic/{k}.jsonl", rows)
    if not args.synthetic_only:
        for k, rows in public_rows(fetch(), rng).items():
            splits[k] = splits[k] + rows
    final = ROOT / "data/final"
    final.mkdir(parents=True, exist_ok=True)
    for k, rows in splits.items():
        rng.shuffle(rows)
        write_jsonl(final / f"{k}.jsonl", [{"messages": messages(r["task"], r["text"]) + [{"role": "assistant", "content": dumps(r["answer"])}],
                                            "task": r["task"], "text": r["text"], "answer": r["answer"]} for r in rows])
        print(f"{k:6}{len(rows):5} examples ", dict(collections.Counter(r["source"] for r in rows)))


if __name__ == "__main__":
    main()
