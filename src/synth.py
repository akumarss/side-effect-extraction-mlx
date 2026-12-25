"""Writes made-up patient messages with known answers. No real patient data.

Each phrase bank has (training wording, test wording). Test messages use medicines
and wording that never appear in training, so a good score is not just memorising.
"""
import random, re
from common import TERMS

S, T = 0, 1  # training side, test side

# {S} = I/she/he, {P} = my/her/his. Past tense works for every person.
REACTIONS = {
    "nausea": (["{S} felt sick to the stomach", "{S} had constant nausea", "{S} felt queasy all day"], ["{S} felt like throwing up but nothing came out", "{S} could not even look at food without gagging"]),
    "vomiting": (["{S} threw up three times", "{S} was vomiting", "{S} could not keep any food down and vomited"], ["{S} brought up everything {S} ate", "{S} puked twice"]),
    "diarrhoea": (["{S} had loose motions", "{S} had diarrhoea", "{S} was running to the toilet with watery stools"], ["{S} had a badly upset stomach with liquid stools", "{S} passed watery motions six times"]),
    "constipation": (["{S} was constipated", "{S} could not pass stools for four days"], ["{P} bowels did not move for days"]),
    "abdominal pain": (["{S} had stomach cramps", "{S} had bad pain in the abdomen"], ["{P} belly hurt badly", "{S} had a sharp tummy ache"]),
    "dizziness": (["{S} felt dizzy on standing", "{S} was light-headed", "{P} head was spinning"], ["the room was going round and round when {S} got up", "{S} felt giddy"]),
    "headache": (["{S} had a pounding headache", "{P} head was aching"], ["{S} had a splitting pain in the head"]),
    "rash": (["red spots came up on {P} arms", "{S} broke out in a rash", "{P} skin came out in red patches"], ["{P} chest was covered in red bumps", "{S} noticed blotchy red skin on {P} back"]),
    "itching": (["{S} was itching all over", "{P} skin was very itchy"], ["{S} could not stop scratching"]),
    "facial swelling": (["{P} lips and face swelled up", "{P} face became swollen"], ["{P} eyelids and lips puffed up"]),
    "breathlessness": (["{S} was short of breath", "{S} had trouble breathing"], ["{S} was gasping for air", "{S} could not catch {P} breath"]),
    "cough": (["{S} had a dry cough that would not go", "{S} kept coughing"], ["{S} had a tickly cough all night"]),
    "palpitations": (["{P} heart was racing", "{S} had palpitations"], ["{P} heart was pounding and skipping beats"]),
    "fainting": (["{S} fainted", "{S} passed out in the bathroom"], ["{S} blacked out for a few seconds", "{S} collapsed and lost consciousness briefly"]),
    "muscle pain": (["{P} muscles were sore", "{S} had pain in the thigh muscles"], ["{P} calves and shoulders ached as if {S} had run a marathon"]),
    "leg swelling": (["{P} ankles were swollen", "{P} feet swelled up"], ["{P} shoes stopped fitting because of puffy feet"]),
    "drowsiness": (["{S} was sleepy all day", "{S} felt very drowsy"], ["{S} kept nodding off", "{S} could barely stay awake at lunch"]),
    "insomnia": (["{S} could not sleep at night", "{S} had insomnia"], ["{S} lay awake till 4 am every night"]),
    "low blood sugar": (["{P} sugar dropped to 52", "{S} had a low sugar episode"], ["{P} glucometer showed 48 and {S} was sweating"]),
    "gastrointestinal bleeding": (["{S} passed black stools and tests showed stomach bleeding", "{S} vomited blood"], ["{S} had blood in the stool from a bleeding ulcer"]),
    "jaundice": (["{P} eyes turned yellow", "{S} developed jaundice"], ["{P} skin and eyes had a yellow tinge"]),
    "seizure": (["{S} had a seizure", "{S} had a fit"], ["{S} had a convulsion"]),
    "blurred vision": (["{P} vision was blurry", "{S} could not see clearly"], ["everything looked hazy to {O}"]),
    "dry mouth": (["{P} mouth was very dry", "{S} had a dry mouth"], ["{P} mouth felt like cotton"]),
    "hair loss": (["{P} hair started falling out", "{S} was losing a lot of hair"], ["{S} found clumps of hair on the pillow"]),
    "nosebleed": (["{S} had a nosebleed", "{P} nose bled twice"], ["blood kept dripping from {P} nose"]),
}
assert set(REACTIONS) == set(TERMS)

# medicine: (strengths, used for, plausible reactions)
DRUGS = ({
    "metformin": (["500 mg", "1 g"], "diabetes", ["nausea", "diarrhoea", "abdominal pain", "vomiting"]),
    "glimepiride": (["1 mg", "2 mg"], "diabetes", ["low blood sugar", "dizziness", "nausea"]),
    "amlodipine": (["5 mg", "10 mg"], "high blood pressure", ["leg swelling", "headache", "palpitations", "dizziness"]),
    "ramipril": (["2.5 mg", "5 mg"], "high blood pressure", ["cough", "dizziness", "facial swelling", "fainting"]),
    "atorvastatin": (["10 mg", "40 mg"], "high cholesterol", ["muscle pain", "jaundice", "abdominal pain"]),
    "amoxicillin": (["500 mg", "250 mg"], "a throat infection", ["rash", "itching", "diarrhoea", "facial swelling", "breathlessness"]),
    "ibuprofen": (["400 mg", "200 mg"], "back pain", ["abdominal pain", "gastrointestinal bleeding", "leg swelling", "rash"]),
    "warfarin": (["2 mg", "5 mg"], "a clot in the leg", ["nosebleed", "gastrointestinal bleeding"]),
    "amitriptyline": (["10 mg", "25 mg"], "nerve pain", ["drowsiness", "dry mouth", "constipation", "blurred vision"]),
    "sertraline": (["50 mg", "100 mg"], "anxiety", ["nausea", "insomnia", "headache", "diarrhoea"]),
    "tramadol": (["50 mg", "100 mg"], "knee pain", ["vomiting", "constipation", "seizure", "drowsiness", "dizziness"]),
    "isoniazid": (["300 mg"], "tuberculosis", ["jaundice", "vomiting", "seizure"]),
    "methotrexate": (["7.5 mg", "10 mg"], "arthritis", ["nausea", "hair loss", "jaundice", "breathlessness"]),
    "salbutamol": (["100 mcg"], "asthma", ["palpitations", "headache"]),
}, {
    "gliclazide": (["40 mg", "80 mg"], "diabetes", ["low blood sugar", "dizziness"]),
    "telmisartan": (["40 mg", "80 mg"], "high blood pressure", ["dizziness", "fainting", "facial swelling"]),
    "rosuvastatin": (["10 mg", "20 mg"], "high cholesterol", ["muscle pain", "jaundice", "headache"]),
    "ciprofloxacin": (["500 mg"], "a urine infection", ["nausea", "rash", "seizure", "diarrhoea", "insomnia"]),
    "diclofenac": (["50 mg", "75 mg"], "back pain", ["abdominal pain", "gastrointestinal bleeding", "breathlessness", "rash"]),
    "rivaroxaban": (["15 mg", "20 mg"], "a clot in the leg", ["nosebleed", "gastrointestinal bleeding"]),
    "pregabalin": (["75 mg", "150 mg"], "nerve pain", ["drowsiness", "blurred vision", "leg swelling", "dry mouth"]),
    "nifedipine": (["10 mg", "20 mg"], "high blood pressure", ["headache", "palpitations", "leg swelling", "constipation"]),
    "leflunomide": (["10 mg", "20 mg"], "arthritis", ["hair loss", "diarrhoea", "itching", "cough", "vomiting"]),
})
OTHERS = (["paracetamol", "pantoprazole", "levothyroxine", "vitamin d", "calcium"], ["omeprazole", "folic acid", "cetirizine", "iron tablets"])

# Reactions bad enough for each seriousness level to be believable
SEVERE = {"facial swelling", "breathlessness", "gastrointestinal bleeding", "jaundice", "seizure", "low blood sugar", "fainting", "vomiting", "diarrhoea"}
DEADLY = {"breathlessness", "gastrointestinal bleeding", "jaundice", "low blood sugar"}
DISABLING = {"seizure", "fainting", "muscle pain", "blurred vision"}

ONSET = ([("{n} days after starting", None), ("the same evening", 0), ("the very next day", 1), ("after one week", 7), ("within hours of the first dose", 0), ("two weeks later", 14)],
         [("on day {n} of taking it", None), ("a fortnight after the first tablet", 14), ("the day after starting it", 1), ("less than an hour after the first dose", 0), ("after three weeks on it", 21)])
ACTION = ({"stopped": ["{S} stopped taking it", "The doctor stopped the medicine"], "reduced": ["The dose was cut to half", "The doctor lowered the dose"], "continued": ["{S} is still taking it", "The doctor said to carry on with it"]},
          {"stopped": ["{S} has not taken it since", "It was discontinued"], "reduced": ["{S} now takes a smaller dose on advice"], "continued": ["{S} did not miss any dose and is carrying on"]})
OUTCOME = ({"recovered": ["It has gone away completely", "All fine now"], "recovering": ["It is slowly getting better", "It is improving but not fully gone"], "not_recovered": ["It has not improved", "The problem is still there"]},
           {"recovered": ["Back to normal since then"], "recovering": ["Things are easing day by day, though some of it remains"], "not_recovered": ["There is no change at all, just as bad"]})
CRIT = ({"hospitalisation": ["{S} was admitted to hospital for two nights", "{S} had to stay in hospital"], "life_threatening": ["The doctors said it was life-threatening"], "disability": ["{S} has not been able to work or walk normally since", "It left {O} with a lasting disability"], "death": ["Sadly {S} died", "{S} passed away in the ICU"]},
        {"hospitalisation": ["They kept {O} on the ward for three days"], "life_threatening": ["The emergency team said {S} nearly died"], "disability": ["{S} now needs help to dress and has permanently lost {P} independence"], "death": ["{S} did not survive"]})
NOT_ADMITTED = (["{S} went to the emergency room but was sent home the same day", "{S} saw a doctor in the clinic"], ["The casualty doctor checked {O} and let {O} go after an hour"])
NEGATED = (["No {a} or {b}.", "There was no {a}."], ["{S} did not have any {a} or {b}."])
NEGATABLE = ["rash", "itching", "vomiting", "headache", "cough", "jaundice", "palpitations"]
OTHER_LINE = (["{S} also takes {o}, unchanged for years.", "Other medicine: {o}, for a long time."], ["{S} has been on {o} since long before this, with no trouble."])
NO_EVENT = (["Can I get a refill of {d} {m}? {S} takes it for {u} and is doing well.", "What time of day should {d} {m} be taken for {u}?", "{S} read that {d} can cause {a}. {S} has had no problems so far, just asking.",
             "{S} missed one dose of {d} {m} yesterday. Should it be doubled today?", "{S} started {d} {m} for {u} last week and feels much better. Thank you."],
            ["Is there a cheaper brand of {d} {m}?", "The leaflet for {d} lists {a}. {S} has not noticed anything like that. Is it still safe for {u}?", "{S} has taken {d} {m} for {u} for a month now without any issue. When is the next check-up?"])
WHO = {"patient": [("", "I", "my", "me")],
       "caregiver": [("Writing about my mother. ", "she", "her", "her"), ("This is about my father. ", "he", "his", "him"), ("My wife is the patient. ", "she", "her", "her"), ("Asking for my son. ", "he", "his", "him")],
       "health_professional": [("Clinic note, 58-year-old man. ", "he", "his", "him"), ("Pharmacist here, reporting for a female customer. ", "she", "her", "her"), ("I am the treating doctor. Female patient, 44. ", "she", "her", "her"), ("Ward nurse reporting, male, 71. ", "he", "his", "him")]}


def fix(s, person):
    """Fill the person in, correct 'I is/has', capitalise."""
    _, subj, poss, obj = person
    s = s.replace("{S}", subj).replace("{P}", poss).replace("{O}", obj)
    if subj == "I":
        for a, b in (("I is", "I am"), ("I has", "I have"), ("I takes", "I take"), ("I also takes", "I also take"), ("I now takes", "I now take"), ("I now needs", "I now need"), ("I feels", "I feel"),
                     ("and is doing", "and am doing"), ("and is carrying", "and am carrying"), ("and has permanently", "and have permanently"), ("and feels", "and feel")):
            s = s.replace(a, b)
    return re.sub(r"(^|[.?!] )([a-z])", lambda m: m[1] + m[2].upper(), s)


def dot(s):
    return s if s.endswith((".", "?", "!")) else s + "."


def make(rng, side):
    reporter = rng.choices(["patient", "caregiver", "health_professional"], [5, 3, 2])[0]
    person = rng.choice(WHO[reporter])
    f = lambda s: fix(s, person)
    drug = rng.choice(list(DRUGS[side]))
    strengths, use, can_cause = DRUGS[side][drug]
    strength = rng.choice(strengths)
    ans = {"adverse_event": False, "suspect_drugs": [], "other_drugs": [], "reactions": [], "criteria": [],
           "onset_days": None, "action": "unknown", "outcome": "unknown", "reporter": reporter}

    if rng.random() < 0.2:
        q = rng.choice(NO_EVENT[side]).format(S="{S}", d=drug, m=strength, u=use, a=rng.choice(NEGATABLE))
        ans["other_drugs"] = [drug]
        return person[0] + f(q), ans

    reactions = rng.sample(can_cause, min(rng.choices([1, 2, 3], [5, 4, 1])[0], len(can_cause)))
    clauses = [rng.choice(REACTIONS[r][side]) for r in reactions]
    ans.update(adverse_event=True, suspect_drugs=[drug], reactions=reactions)
    joined = clauses[0] if len(clauses) == 1 else ", ".join(clauses[:-1]) + " and " + clauses[-1]

    parts, onset = [], ""
    if rng.random() < 0.7:
        phrase, days = rng.choice(ONSET[side])
        if days is None:
            days = rng.randint(2, 12)
            phrase = phrase.format(n=days)
        ans["onset_days"], onset = days, phrase
    start = rng.choice([f"{{S}} was given {drug} {strength} for {use}", f"{{S}} started {drug} {strength} for {use}", f"{{S}} took {drug} {strength} for {use}"]
                       if side == S else [f"{drug} {strength} was prescribed to {{O}} for {use}", f"For {use}, {{S}} was put on {drug} {strength}"])
    if rng.random() < 0.7:
        parts.append(dot(f(start)))
        parts.append(dot(f(f"{onset}, {joined}" if onset else f"After that {joined}")))
    else:
        parts.append(dot(f(joined + (f", {onset}" if onset else ""))))
        parts.append(dot(f(f"This was from {drug} {strength}, given for {use}")))

    rs, crit = set(reactions), None
    roll = rng.random()
    if reporter != "patient" and rs & DEADLY and roll < 0.25:
        crit = "death"
    elif rs & SEVERE and roll < 0.55:
        crit = "hospitalisation" if roll < 0.45 else "life_threatening"
    elif rs & DISABLING and roll > 0.8:
        crit = "disability"
    tail = []
    if crit:
        ans["criteria"] = [crit]
        tail.append(dot(f(rng.choice(CRIT[side][crit]))))
    elif rng.random() < 0.3:
        tail.append(dot(f(rng.choice(NOT_ADMITTED[side]))))
    if crit == "death":
        ans["outcome"] = "fatal"
    else:
        if rng.random() < 0.65:
            ans["action"] = rng.choice(list(ACTION[side]))
            tail.append(dot(f(rng.choice(ACTION[side][ans["action"]]))))
        # a lasting disability cannot also be "all fine now"
        choices = ["not_recovered"] if crit == "disability" else list(OUTCOME[side])
        if rng.random() < 0.6:
            ans["outcome"] = rng.choice(choices)
            tail.append(dot(f(rng.choice(OUTCOME[side][ans["outcome"]]))))
        elif crit == "disability":
            ans["outcome"] = "not_recovered"
    parts += tail
    if rng.random() < 0.35:
        other = rng.choice(OTHERS[side])
        ans["other_drugs"] = [other]
        parts.append(f(rng.choice(OTHER_LINE[side]).replace("{o}", other)))
    if rng.random() < 0.25:
        a, b = rng.sample([x for x in NEGATABLE if x not in rs], 2)
        parts.append(f(rng.choice(NEGATED[side]).replace("{a}", a).replace("{b}", b)))
    text = person[0] + " ".join(parts)
    if rng.random() < 0.25:  # typed in a hurry
        text = text.lower().replace("milligram", "mg")
        if rng.random() < 0.5:
            text = text.replace(". ", " ").rstrip(".") if rng.random() < 0.3 else text.replace("doctor", "dr").replace("because", "bcoz")
    return text, ans


def build(n, side, seed, taken=()):
    rng, seen, rows = random.Random(seed), set(taken), []
    while len(rows) < n:
        text, ans = make(rng, side)
        if text not in seen:
            seen.add(text)
            rows.append({"task": "report", "source": "synthetic", "text": text, "answer": ans})
    return rows
