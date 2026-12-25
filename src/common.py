"""Shared prompts, JSON parsing and scoring."""
import json, re

TERMS = ["nausea", "vomiting", "diarrhoea", "constipation", "abdominal pain", "dizziness", "headache",
         "rash", "itching", "facial swelling", "breathlessness", "cough", "palpitations", "fainting",
         "muscle pain", "leg swelling", "drowsiness", "insomnia", "low blood sugar", "gastrointestinal bleeding",
         "jaundice", "seizure", "blurred vision", "dry mouth", "hair loss", "nosebleed"]
CRITERIA = ["death", "life_threatening", "hospitalisation", "disability"]

# The SAME prompt is used before and after tuning, so the comparison is fair.
REPORT_PROMPT = f"""Extract a drug side-effect report from the message. Reply with one JSON object only, with these keys in this order:
"adverse_event": true or false
"suspect_drugs": medicines blamed for the side effect, lowercase names without dose
"other_drugs": any other medicines mentioned, lowercase names without dose
"reactions": side effects that happened, in order of mention, using only these terms: {", ".join(TERMS)}
"criteria": any of {", ".join(CRITERIA)}. hospitalisation means admitted, not an emergency visit and sent home
"onset_days": whole days from starting the medicine to the reaction, 0 for the same day, null if not stated
"action": what was done with the suspect medicine: stopped, reduced, continued or unknown
"outcome": recovered, recovering, not_recovered, fatal or unknown. A lasting disability is not_recovered
"reporter": patient, caregiver or health_professional
If no side effect is reported, suspect_drugs, reactions and criteria are empty lists. Never guess."""

SENTENCE_PROMPT = """Extract drug side effects from this sentence from a medical journal. Reply with one JSON object only:
{"drugs": [medicines that caused a side effect], "effects": [the side effects they caused]}
Copy the exact words from the sentence. If it reports no drug side effect, both lists are empty."""

PROMPTS = {"report": REPORT_PROMPT, "sentence": SENTENCE_PROMPT}
LIST_FIELDS = {"report": ["suspect_drugs", "other_drugs", "reactions", "criteria"], "sentence": ["drugs", "effects"]}
VALUE_FIELDS = {"report": ["adverse_event", "onset_days", "action", "outcome", "reporter"], "sentence": []}


def messages(task, text):
    return [{"role": "system", "content": PROMPTS[task]}, {"role": "user", "content": text}]


def dumps(obj):
    return json.dumps(obj, ensure_ascii=False)


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(dumps(r) + "\n" for r in rows)


def parse(raw):
    """Return (object or None, clean). Lenient, so an untuned model is not failed for ``` fences or chatter."""
    raw = raw.split("</think>")[-1].strip()
    try:
        obj = json.loads(raw)
        return (obj, True) if isinstance(obj, dict) else (None, False)
    except json.JSONDecodeError:
        pass
    start = raw.find("{")
    if start >= 0:
        try:
            obj, _ = json.JSONDecoder().raw_decode(raw[start:])
            return (obj, False) if isinstance(obj, dict) else (None, False)
        except json.JSONDecodeError:
            pass
    return None, False


def as_set(v):
    if not isinstance(v, list):
        v = [] if v in (None, "") else [v]
    return {re.sub(r"\s+", " ", str(x)).strip(" .,;").casefold() for x in v} - {""}


def same_value(a, b):
    if isinstance(a, bool) or isinstance(b, bool) or a is None or b is None:
        return a is b
    return str(a).strip().casefold() == str(b).strip().casefold()


def score(task, rows):
    """rows: [{"gold": dict, "pred": dict|None, "clean": bool}] -> metrics, each 0..1."""
    n = max(len(rows), 1)
    out = {"clean_json": sum(r["clean"] for r in rows) / n}
    for f in LIST_FIELDS[task]:
        tp = fp = fn = 0
        for r in rows:
            g, p = as_set(r["gold"][f]), as_set((r["pred"] or {}).get(f))
            tp += len(g & p); fp += len(p - g); fn += len(g - p)
        out[f + "_precision"] = tp / (tp + fp) if tp + fp else 0.0
        out[f + "_recall"] = tp / (tp + fn) if tp + fn else 0.0
        out[f] = 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else 1.0
    for f in VALUE_FIELDS[task]:
        out[f] = sum(r["pred"] is not None and f in r["pred"] and same_value(r["gold"][f], r["pred"][f]) for r in rows) / n
    out["all_correct"] = sum(is_correct(task, r) for r in rows) / n
    return out


def is_correct(task, r):
    p, g = r["pred"], r["gold"]
    return (p is not None and all(f in p for f in g)
            and all(as_set(g[f]) == as_set(p[f]) for f in LIST_FIELDS[task])
            and all(same_value(g[f], p[f]) for f in VALUE_FIELDS[task]))
