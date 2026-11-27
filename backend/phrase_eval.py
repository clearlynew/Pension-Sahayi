"""Measure how well the app understands a list of real phrases, with and without the language model.

Use it AFTER a native speaker has filled in the phrasebook spreadsheet, and BEFORE importing it: it tells you which of their phrases the
app already understands (so you know the real coverage), which only the model understands, and which neither does (those are the ones to
add to the phrasebook).

    python -m backend.phrasebook eval filled_phrasebook.csv            # rules, plus the model if a key is set
    python -m backend.phrasebook eval filled_phrasebook.csv --no-model # rules only (free, instant, offline)
    python -m backend.phrasebook eval                                  # the phrases already in the phrasebook

Input: the same CSV as the phrasebook spreadsheet (columns intent, region, phrase_ml, typed_form, example_sentence). Every filled-in
phrase, typed form and example sentence is tested against the intent on its row. Output: a summary on screen and `eval_results.csv`.

The model is asked the same question the app asks it: for yes / no / change / keep / back / cancel, "Shall I send this letter?"; for the
six situations, the opening "what is the problem?" classification. The model's answer is only counted when the model really answered
(not when the app fell back to its rules), so the two columns are an honest comparison.
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import phrasebook as pb

ANSWER_INTENTS = ("yes", "no", "change", "keep", "back", "cancel")      # the person is answering a question the app just asked
BRIEF = {"assistant_question": "Shall I send this letter? Say 'yes', 'change' or 'no'.", "expecting": {"type": "yes / no / change"}}


def load_rows(path: str | None) -> list[dict]:
    """[{intent, region, kind, text}] for every filled-in phrase."""
    out: list[dict] = []
    if path is None:
        for p in pb.load_raw()["phrases"]:
            for kind, key in (("phrase", "ml"), ("typed", "roman"), ("example", "example")):
                if (p.get(key) or "").strip():
                    out.append({"intent": p["intent"], "region": p["region"], "kind": kind, "text": p[key].strip()})
        return out
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            for kind, key in (("phrase", "phrase_ml"), ("typed", "typed_form"), ("example", "example_sentence")):
                text = (row.get(key) or "").strip()
                if text and (row.get("intent") or "").strip() in pb.INTENTS:
                    out.append({"intent": row["intent"].strip(), "region": (row.get("region") or "other").strip().lower() or "other", "kind": kind, "text": text})
    return out


def rules_result(intent: str, text: str) -> tuple[str, bool]:
    """What the keyless rules make of it, and whether that is the intended meaning."""
    from . import flow, llm, textutil as tu
    if intent in ("yes", "no", "change", "keep"):
        got = tu.yes_no(text) or "not understood"
    elif intent == "back":
        got = "back" if tu.is_back(text) else "not understood"
    elif intent == "cancel":
        got = "cancel" if (flow._RE_CANCEL.search(text) or pb.matches("cancel", text)) else "not understood"
    else:
        r = llm.rule_classify(text)
        got = r["case_type"] if not r["unclear"] and r["case_type"] != "unsupported" else "not understood"
    return got, got == intent


def model_result(intent: str, text: str) -> tuple[str, bool | None]:
    """What the language model makes of it. ok is None when no model answered (no key, or the call failed)."""
    from . import llm
    if not llm.provider():
        return "no model set", None
    try:
        if intent in ANSWER_INTENTS:
            out = llm.understand(text, BRIEF, [], [])
            if not out:
                return "no answer", None
            got = out.get("intent") or "not understood"
        else:
            out = llm.classify(text)
            if out.get("source") == "rules":
                return "no answer", None
            got = "not understood" if out.get("unclear") or out["case_type"] == "unsupported" else out["case_type"]
    except Exception as e:                                       # a network error must not stop the whole run
        return f"error: {type(e).__name__}", None
    return got, got == intent


def evaluate(rows: list[dict], use_model: bool = True, workers: int = 4) -> list[dict]:
    def one(r: dict) -> dict:
        rg, rok = rules_result(r["intent"], r["text"])
        mg, mok = model_result(r["intent"], r["text"]) if use_model else ("not run", None)
        return {**r, "rules_says": rg, "rules_ok": rok, "model_says": mg, "model_ok": mok, "either_ok": bool(rok or mok)}
    if use_model:
        with ThreadPoolExecutor(workers) as ex:
            return list(ex.map(one, rows))
    return [one(r) for r in rows]


def _pct(ok: int, n: int) -> str:
    return f"{100 * ok // n:3d}%" if n else "  - "


def summarise(results: list[dict]) -> str:
    """Tables by meaning and by region: what share of phrases each layer understood."""
    if not results:
        return "No phrases to test."
    has_model = any(r["model_ok"] is not None for r in results)
    lines = []
    for title, key in (("BY MEANING", "intent"), ("BY REGION", "region")):
        lines += ["", f"{title:<22}{'phrases':>8}{'rules':>8}" + (f"{'model':>8}{'either':>8}" if has_model else "")]
        groups: dict[str, list] = defaultdict(list)
        for r in results:
            groups[r[key]].append(r)
        for g, rs in sorted(groups.items()):
            n, ro = len(rs), sum(r["rules_ok"] for r in rs)
            line = f"{g:<22}{n:>8}{_pct(ro, n):>8}"
            if has_model:
                answered = [r for r in rs if r["model_ok"] is not None]
                line += f"{_pct(sum(r['model_ok'] for r in answered), len(answered)):>8}{_pct(sum(r['either_ok'] for r in rs), n):>8}"
            lines.append(line)
    n = len(results)
    lines += ["", f"ALL {n} phrases: rules understand {_pct(sum(r['rules_ok'] for r in results), n).strip()}"
              + (f", model {_pct(sum(bool(r['model_ok']) for r in results if r['model_ok'] is not None), sum(r['model_ok'] is not None for r in results)).strip()}"
                 f", either {_pct(sum(r['either_ok'] for r in results), n).strip()}" if has_model else " (no model was run)")]
    missed = [r for r in results if not r["either_ok"]]
    if missed:
        lines += ["", f"NOT UNDERSTOOD by {'either layer' if has_model else 'the rules'} ({len(missed)}): add these to the phrasebook"]
        lines += [f"  {r['intent']:<16} {r['region']:<10} {r['text']!r}  (rules: {r['rules_says']}" + (f"; model: {r['model_says']})" if has_model else ")") for r in missed[:40]]
        if len(missed) > 40:
            lines.append(f"  ... and {len(missed) - 40} more (see the CSV)")
    only_model = [r for r in results if r["model_ok"] and not r["rules_ok"]]
    if only_model:
        lines += ["", f"UNDERSTOOD ONLY BY THE MODEL ({len(only_model)}): fine with a key, but a keyless user would miss these; consider adding them"]
        lines += [f"  {r['intent']:<16} {r['text']!r}" for r in only_model[:20]]
    return "\n".join(lines)


def run(argv: list[str]) -> int:
    use_model = "--no-model" not in argv
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else Path("eval_results.csv")
    skip = {argv[argv.index("--out") + 1]} if "--out" in argv else set()
    paths = [a for a in argv if not a.startswith("--") and a not in skip]
    rows = load_rows(paths[0] if paths else None)
    if not rows:
        print("No filled-in phrases found. Fill the spreadsheet first (phrase_ml / typed_form / example_sentence).")
        return 2
    from . import llm
    print(f"Testing {len(rows)} phrases" + (f" with the model ({llm.provider()})" if use_model and llm.provider() else " with the rules only"
          + (" (no model key is set; set one in .env to compare)" if use_model else "")) + " ...")
    results = evaluate(rows, use_model)
    with open(out, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["intent", "region", "kind", "text", "rules_says", "rules_ok", "model_says", "model_ok", "either_ok"])
        for r in results:
            w.writerow([r["intent"], r["region"], r["kind"], r["text"], r["rules_says"], r["rules_ok"], r["model_says"], r["model_ok"], r["either_ok"]])
    print(summarise(results))
    print(f"\nFull results: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
