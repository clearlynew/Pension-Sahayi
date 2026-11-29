"""Regional Malayalam phrasebook: how real people say yes / no / "my pension stopped" in Malabar, Kochi and Travancore speech.

Why a file and not code: the people who know these phrases are native speakers, not programmers. They fill a spreadsheet
(made with `python -m backend.phrasebook export`), run `python -m backend.phrasebook import <file.csv>`, and the phrases take effect.

Safety rule: ONLY entries with status "verified" (confirmed by a native speaker, or built-in and already shipped) change what the app
understands. "template" rows (blank) and "draft" rows (filled but not yet confirmed) are stored but inert, so nothing unreviewed can
make the app mishear someone.

How the phrases are used:
  1. rules (no AI key): yes / no / change / keep / back / cancel, and the six pension situations, in textutil.py, llm.py and flow.py;
  2. the language model (with a key): verified phrases are listed in its instructions as examples, next to a short domain brief;
  3. tests: every verified phrase must be understood by the rules (`python -m backend.phrasebook check` shows which are not).

Commands:  python -m backend.phrasebook check | export [file.csv] | import file.csv | eval [file.csv] [--no-model]
"""
from __future__ import annotations

import csv
import json
import re
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
JSON_PATH, BRIEF_PATH = DATA / "phrasebook.json", DATA / "domain_brief.txt"      # the spreadsheet for reviewers is generated on demand (`export`), not stored here

REGIONS = ("standard", "malabar", "kochi", "travancore", "other")
STATUSES = ("template", "draft", "verified")
# intent -> (what it means, how the app uses it)
INTENTS = {
    "yes": ("agreement: yes, go ahead, that is right", "rules + model"),
    "no": ("refusal: no, not that, do not", "rules + model"),
    "change": ("wants to change or correct something", "rules + model"),
    "keep": ("wants NO change: leave it as it is", "rules + model"),
    "back": ("go back one step / undo", "rules + model"),
    "cancel": ("stop and start over", "rules + model"),
    "pension_stopped": ("my pension has stopped / is not coming", "rules + model"),
    "mustering_due": ("annual mustering / life-certificate verification is due", "rules + model"),
    "doorstep_ended": ("pension delivery at home has ended", "rules + model"),
    "document_due": ("a document (e.g. income certificate) must be submitted", "rules + model"),
    "pension_check": ("asking whether this month's pension has come", "rules + model"),
    "complaint": ("complaint about an office or official", "rules + model"),
}
CASE_INTENTS = ("pension_stopped", "mustering_due", "doorstep_ended", "document_due", "pension_check", "complaint")
_ML = re.compile(r"[ഀ-ൿ]")
_CHILLU = {"ര": "ർ", "ല": "ൽ", "ള": "ൾ", "ണ": "ൺ", "ന": "ൻ"}


def norm(s: str) -> str:
    """Comparison form: NFC, old-style chillu to modern, lower case, punctuation to spaces."""
    s = unicodedata.normalize("NFC", s or "")
    s = re.sub("([രലളണന])്‍", lambda m: _CHILLU[m[1]], s)
    s = re.sub("([രലളണന])്(?=\\s|$)", lambda m: _CHILLU[m[1]], s)
    s = s.replace("‍", "").replace("‌", "")
    return re.sub(r"\s+", " ", re.sub(r"[.,;:!?'\"()\-]", " ", s.casefold())).strip()


# Sound-alike matching: one entry should cover its spelling variants. Typed (Manglish) forms are compared by a key that ignores
# the usual wobble (th/t, doubled letters, w/v...), Malayalam by a form that ignores vowel length (ഒക്കെ / ഓക്കെ, അതെ / അതേ).
_VOWEL_FOLD = str.maketrans({"ഏ": "എ", "ഓ": "ഒ", "ഈ": "ഇ", "ഊ": "ഉ", "േ": "െ", "ോ": "ൊ", "ീ": "ി", "ൂ": "ു"})
_DIGRAPHS = (("zh", "l"), ("th", "t"), ("dh", "d"), ("kh", "k"), ("gh", "g"), ("bh", "b"), ("ph", "p"), ("sh", "s"), ("w", "v"))
FUZZY_TYPED, FUZZY_ML = 88, 90          # similarity (0-100) at which two typed words / Malayalam words count as the same word


def fold_ml(s: str) -> str:
    return norm(s).translate(_VOWEL_FOLD)


def key_typed(word: str) -> str:
    """'cheytho', 'cheythoo', 'cheytoo' -> 'cheyto'; 'cheythu' stays different ('cheytu')."""
    w = re.sub(r"[^a-z]", "", word.lower())
    for a, b in _DIGRAPHS:
        w = w.replace(a, b)
    return re.sub(r"(.)\1+", r"\1", w)


def _similar(a: str, b: str, threshold: int) -> bool:
    if a == b:
        return True
    if min(len(a), len(b)) < 5:                         # short words must match exactly: one slip would change their meaning
        return False
    from rapidfuzz import fuzz
    return fuzz.ratio(a, b) >= threshold


def _windows(tokens: list[str], n: int) -> list[str]:
    return [" ".join(tokens[i:i + n]) for i in range(0, max(0, len(tokens) - n + 1))]


# ------------------------------------------------------------------ loading and validation
def load_raw() -> dict:
    return json.loads(JSON_PATH.read_text(encoding="utf8"))


def validate(data: dict | None = None) -> list[str]:
    """Problems in the file, as readable sentences (empty list = fine)."""
    data, errs = data or load_raw(), []
    seen = set()
    for i, p in enumerate(data.get("phrases", []), 1):
        where = f"entry {i} ({p.get('intent')}/{p.get('region')}/{p.get('ml') or p.get('roman')!r})"
        if p.get("intent") not in INTENTS:
            errs.append(f"{where}: unknown intent")
        if p.get("region") not in REGIONS:
            errs.append(f"{where}: region must be one of {', '.join(REGIONS)}")
        if p.get("status") not in STATUSES:
            errs.append(f"{where}: status must be one of {', '.join(STATUSES)}")
        ml, roman = (p.get("ml") or "").strip(), (p.get("roman") or "").strip()
        if p.get("status") in ("draft", "verified"):
            if not ml and not roman:
                errs.append(f"{where}: needs a Malayalam phrase (ml) or a typed form (roman)")
            if ml and not _ML.search(ml):
                errs.append(f"{where}: 'ml' should be written in Malayalam script (put typed spellings in 'roman')")
            if len(norm(ml)) == 1:
                errs.append(f"{where}: a one-letter phrase would match far too much")
        key = (p.get("intent"), p.get("region"), norm(ml), norm(roman))
        if p.get("status") != "template" and key in seen:
            errs.append(f"{where}: duplicate")
        seen.add(key)
    return errs


@lru_cache(maxsize=1)
def _active() -> dict[str, list[tuple[str, bool, str]]]:
    """intent -> [(phrase, is_malayalam, region)] for VERIFIED entries only."""
    out: dict[str, list] = {k: [] for k in INTENTS}
    for p in load_raw().get("phrases", []):
        if p.get("status") != "verified" or p.get("intent") not in INTENTS or p.get("source") == "built-in":
            continue                                   # built-in entries are already in the code; counting them again would double-count
        for form in (p.get("ml") or "", p.get("roman") or ""):
            n = norm(form)
            if len(n) >= 2:
                out[p["intent"]].append((n, bool(_ML.search(n)), p.get("region", "other")))
    return out


def reload() -> None:
    _active.cache_clear()
    domain_brief.cache_clear()


def count(intent: str, text: str) -> int:
    """How many verified phrases of this intent occur in the text. Malayalam: anywhere in the words (so endings and dialect contractions
    still match), ignoring vowel length, with a small allowance for a slipped letter in longer words. Typed forms: whole words, compared
    by sound-alike key, so 'cheytho', 'cheythoo' and 'cheyto' are one phrase."""
    t = norm(text)
    if not t:
        return 0
    ft, tokens_ml = fold_ml(t), fold_ml(t).split()
    keys = [key_typed(w) for w in re.findall(r"[a-z]+", t)]
    n = 0
    for phrase, is_ml, _ in _active().get(intent, ()):
        if is_ml:
            fp = fold_ml(phrase)
            hit = fp in ft or any(_similar(w, " ".join(fp.split()), FUZZY_ML) for w in _windows(tokens_ml, max(1, len(fp.split()))))
        else:
            pk = [key_typed(w) for w in re.findall(r"[a-z]+", phrase)]
            hit = bool(pk) and any(_similar(w, " ".join(pk), FUZZY_TYPED) for w in _windows(keys, len(pk)))
        n += hit
    return n


def matches(intent: str, text: str) -> bool:
    return count(intent, text) > 0


# ------------------------------------------------------------------ for the language model
@lru_cache(maxsize=1)
def domain_brief() -> str:
    try:
        return BRIEF_PATH.read_text(encoding="utf8").strip()
    except OSError:
        return ""


def prompt_block(max_phrases: int = 60, with_brief: bool = True) -> str:
    """Extra instructions for the language model: the domain brief, and the verified regional phrases as examples of what people say."""
    lines = []
    if with_brief and domain_brief():
        lines.append("BACKGROUND (for understanding only; never give legal advice, never invent amounts, dates or rules):\n" + domain_brief())
    ex, per = [], max(2, max_phrases // len(INTENTS))
    for intent in INTENTS:
        regional = [(w, r) for w, _, r in _active()[intent] if r not in ("standard",)][:per]
        ex += [f"- {intent} ({r}): {w}" for w, r in regional]
    if ex:
        lines.append("Regional ways people say things (Malabar, Kochi/central and Travancore speech differ in words and verb endings; "
                     "judge by meaning, not exact words):\n" + "\n".join(ex[:max_phrases]))
    else:
        lines.append("Speech varies by region (Malabar, Kochi/central, Travancore): vocabulary, contractions and verb endings differ. "
                     "Judge by meaning, not exact words.")
    return "\n\n" + "\n\n".join(lines)


# ------------------------------------------------------------------ spreadsheet workflow
CSV_COLUMNS = ["intent", "region", "prompt", "phrase_ml", "typed_form", "example_sentence", "native_speaker_verified", "notes"]


def _prompt_for(intent: str, region: str) -> str:
    return f"How would someone from {region.upper()} say: \"{INTENTS[intent][0]}\"?"


def export_csv(path: Path, rows_per: int = 2) -> int:
    """A spreadsheet to fill in: existing entries first, then blank rows to complete for each region x situation."""
    rows = []
    have = set()
    for p in load_raw()["phrases"]:
        if p["status"] == "template":
            continue
        have.add((p["intent"], p["region"]))
        rows.append([p["intent"], p["region"], _prompt_for(p["intent"], p["region"]), p.get("ml", ""), p.get("roman", ""),
                     p.get("example", ""), "yes" if p["status"] == "verified" else "no", p.get("note", "")])
    for region in ("malabar", "kochi", "travancore"):
        for intent in INTENTS:
            for _ in range(rows_per):
                rows.append([intent, region, _prompt_for(intent, region), "", "", "", "", ""])
    with open(path, "w", newline="", encoding="utf-8-sig") as f:      # utf-8-sig so Excel/Sheets read Malayalam correctly
        w = csv.writer(f); w.writerow(CSV_COLUMNS); w.writerows(rows)
    return len(rows)


def import_csv(path: Path) -> tuple[int, int, list[str]]:
    """Merge a filled spreadsheet. -> (verified added, drafts added, problems). Blank phrase rows are ignored. A row is 'verified' only
    if native_speaker_verified is yes; otherwise it is stored as a draft (inert until someone confirms it)."""
    data, problems = load_raw(), []
    index = {(p["intent"], p["region"], norm(p.get("ml", "")), norm(p.get("roman", ""))): p for p in data["phrases"] if p["status"] != "template"}
    added_v = added_d = 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        for n, row in enumerate(csv.DictReader(f), 2):
            ml, roman = (row.get("phrase_ml") or "").strip(), (row.get("typed_form") or "").strip()
            if not ml and not roman:
                continue
            ok = (row.get("native_speaker_verified") or "").strip().lower() in ("yes", "y", "true", "1", "verified")
            entry = {"intent": (row.get("intent") or "").strip(), "region": (row.get("region") or "").strip().lower(), "ml": ml, "roman": roman,
                     "example": (row.get("example_sentence") or "").strip(), "status": "verified" if ok else "draft",
                     "source": "native speaker review" if ok else "spreadsheet (not yet verified)", "note": (row.get("notes") or "").strip()}
            probe = validate({"phrases": [entry]})
            if probe:
                problems += [f"row {n}: {p}" for p in probe]
                continue
            key = (entry["intent"], entry["region"], norm(ml), norm(roman))
            if key in index:
                index[key].update({k: v for k, v in entry.items() if v})
            else:
                data["phrases"].append(entry); index[key] = entry
            added_v += ok; added_d += not ok
    JSON_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    reload()
    return added_v, added_d, problems


# ------------------------------------------------------------------ the check a reviewer runs
def understood_by_rules(intent: str, text: str) -> bool:
    """Does the keyless rule layer take this phrase as that intent? (The same code the app runs.)"""
    from . import llm, textutil as tu
    if intent in ("yes", "no", "change", "keep"):
        return tu.yes_no(text) == intent
    if intent == "back":
        return tu.is_back(text)
    if intent == "cancel":
        return matches("cancel", text)
    r = llm.rule_classify(text)
    return r["case_type"] == intent and not r["unclear"]


def check() -> int:
    errs = validate()
    data = load_raw()
    by = {s: sum(1 for p in data["phrases"] if p["status"] == s) for s in STATUSES}
    print(f"Phrasebook: {len(data['phrases'])} entries  (verified {by['verified']}, draft {by['draft']}, blank template {by['template']})")
    for e in errs:
        print("  PROBLEM:", e)
    bad = 0
    for p in data["phrases"]:
        if p["status"] != "verified":
            continue
        for form in (p.get("ml"), p.get("roman"), p.get("example")):
            if form and not understood_by_rules(p["intent"], form):
                bad += 1
                print(f"  NOT UNDERSTOOD by the rules as '{p['intent']}': {form!r}  ({p['region']})")
    # a verified phrase of one intent hiding inside a phrase of another is a likely mix-up
    act = _active()
    for a, pa in act.items():
        for b, pb in act.items():
            if a >= b:
                continue
            for x, mlx, _ in pa:
                for y, mly, _ in pb:
                    if mlx and mly and x != y and (x in y or y in x) and min(len(x), len(y)) >= 2:
                        print(f"  OVERLAP: {a} phrase {x!r} and {b} phrase {y!r} contain each other, check they cannot be confused")
    print("OK" if not errs and not bad else f"{len(errs)} problem(s), {bad} phrase(s) not understood")
    return 0 if not errs and not bad else 1


def main(argv: list[str]) -> int:
    cmd = argv[0] if argv else "check"
    if cmd == "check":
        return check()
    if cmd == "export":
        path = Path(argv[1] if len(argv) > 1 else "phrasebook_to_fill.csv")
        print(f"wrote {export_csv(path)} rows to {path}")
        return 0
    if cmd == "eval":
        from . import phrase_eval
        return phrase_eval.run(argv[1:])
    if cmd == "import" and len(argv) > 1:
        v, d, problems = import_csv(Path(argv[1]))
        print(f"added {v} verified and {d} draft phrases")
        for p in problems:
            print("  PROBLEM:", p)
        return 1 if problems else 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
