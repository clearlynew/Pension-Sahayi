"""The regional phrasebook: only verified phrases change behaviour, the spreadsheet workflow works, and the language model is given the
domain brief and the verified regional examples."""
import csv
import json
import shutil

import pytest

from backend import llm, phrasebook as pb, textutil as tu


@pytest.fixture()
def book(tmp_path, monkeypatch):
    """A private copy of the phrasebook, so tests never change the real file."""
    f = tmp_path / "phrasebook.json"
    shutil.copy(pb.JSON_PATH, f)
    monkeypatch.setattr(pb, "JSON_PATH", f)
    pb.reload()
    yield f
    monkeypatch.undo()
    pb.reload()


def fill(path, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=pb.CSV_COLUMNS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in pb.CSV_COLUMNS})


def test_the_shipped_phrasebook_is_valid_and_every_builtin_phrase_is_understood():
    assert pb.validate() == []
    data = pb.load_raw()
    assert len(data["phrases"]) >= 30 and all(p["status"] == "verified" for p in data["phrases"])
    for p in data["phrases"]:
        for form in (p["ml"], p["roman"]):
            if form:
                assert pb.understood_by_rules(p["intent"], form), (p["intent"], form)
    assert pb.check() == 0


def test_only_verified_phrases_change_what_the_app_understands(book, tmp_path):
    csv_path = tmp_path / "filled.csv"
    fill(csv_path, [
        {"intent": "yes", "region": "malabar", "phrase_ml": "ആന്നേ", "native_speaker_verified": "yes", "notes": "test"},
        {"intent": "pension_stopped", "region": "kochi", "phrase_ml": "കാശ് എത്തീല്ല", "typed_form": "kaash ethheela", "native_speaker_verified": "yes"},
        {"intent": "document_due", "region": "travancore", "phrase_ml": "കടലാസ് കൊടുക്കണം", "native_speaker_verified": "no"},    # unsure: stays a draft
        {"intent": "complaint", "region": "malabar", "phrase_ml": "", "typed_form": ""},                                       # blank row: ignored
    ])
    unsure = lambda: llm.rule_classify("കടലാസ് കൊടുക്കണം")["case_type"]
    assert tu.yes_no("ആന്നേ") is None and llm.rule_classify("കാശ് എത്തീല്ല")["case_type"] == "unsupported"       # not understood before the import
    v, d, problems = pb.import_csv(csv_path)
    assert (v, d, problems) == (2, 1, [])
    assert tu.yes_no("ആന്നേ") == "yes"                                                                        # verified: now understood
    r = llm.rule_classify("കാശ് എത്തീല്ല")
    assert r["case_type"] == "pension_stopped" and not r["unclear"]
    assert unsure() == "unsupported" and not pb.matches("document_due", "കടലാസ് കൊടുക്കണം")                    # the draft is stored but inert
    statuses = {(p["intent"], p["ml"]): p["status"] for p in json.loads(book.read_text(encoding="utf8"))["phrases"]}
    assert statuses[("yes", "ആന്നേ")] == "verified" and statuses[("document_due", "കടലാസ് കൊടുക്കണം")] == "draft"
    # confirming the draft later (same row, verified = yes) switches it on
    fill(csv_path, [{"intent": "document_due", "region": "travancore", "phrase_ml": "കടലാസ് കൊടുക്കണം", "native_speaker_verified": "yes"}])
    pb.import_csv(csv_path)
    assert llm.rule_classify("കടലാസ് കൊടുക്കണം")["case_type"] == "document_due"


def test_bad_rows_are_reported_and_not_imported(book, tmp_path):
    p = tmp_path / "bad.csv"
    fill(p, [{"intent": "yes", "region": "mars", "phrase_ml": "ശരി", "native_speaker_verified": "yes"},
             {"intent": "teleport", "region": "malabar", "phrase_ml": "ശരി", "native_speaker_verified": "yes"},
             {"intent": "yes", "region": "malabar", "phrase_ml": "only english", "native_speaker_verified": "yes"},
             {"intent": "yes", "region": "malabar", "phrase_ml": "അ", "native_speaker_verified": "yes"}])
    v, d, problems = pb.import_csv(p)
    assert v == d == 0 and len(problems) >= 4
    assert any("region" in x for x in problems) and any("unknown intent" in x for x in problems) and any("Malayalam script" in x for x in problems)
    assert pb.validate() == []                                                 # the real file was not damaged


def test_the_spreadsheet_template_round_trips(tmp_path):
    out = tmp_path / "t.csv"
    n = pb.export_csv(out)
    rows = list(csv.DictReader(open(out, encoding="utf-8-sig")))
    assert len(rows) == n and set(rows[0]) == set(pb.CSV_COLUMNS)
    blank = [r for r in rows if not r["phrase_ml"] and not r["typed_form"]]
    assert {r["region"] for r in blank} == {"malabar", "kochi", "travancore"} and {r["intent"] for r in blank} == set(pb.INTENTS)
    assert all("How would someone from" in r["prompt"] for r in rows)
    assert pb.TEMPLATE_PATH.exists()                                           # the file the reviewer receives is in the repo


def test_cheytho_style_regional_yes_is_understood_without_a_key():
    """A real report from the product owner: 'cheytho' (go ahead) is a way people say yes. Added through the phrasebook workflow."""
    for t in ("cheytho", "Cheytho?", "cheythoo", "cheyto", "ചെയ്തോ", "ശരി cheytho"):
        assert tu.yes_no(t) == "yes", t
    assert tu.yes_no("cheythu") is None                       # a different word (did) is not taken as yes


def test_the_language_model_gets_the_domain_brief_and_verified_regional_examples(book, tmp_path):
    for name in ("SYSTEM_PROMPT", "INTERP_PROMPT", "UNDERSTAND_PROMPT"):
        text = getattr(llm, name)
        assert "Mustering" in text and "Akshaya" in text and "First Appellate Authority" in text and "never give legal advice" in text
    assert "Mustering" not in llm.INTENT_PROMPT and len(llm.INTENT_PROMPT) < 1500                                # the short prompt stays short
    assert "Regional ways people say" in llm.INTENT_PROMPT or "Speech varies by region" in llm.INTENT_PROMPT
    fill(tmp_path / "f.csv", [{"intent": "yes", "region": "malabar", "phrase_ml": "ആന്നേ", "native_speaker_verified": "yes"},
                              {"intent": "no", "region": "kochi", "phrase_ml": "ഇല്ലെടാ", "native_speaker_verified": "no"}])
    pb.import_csv(tmp_path / "f.csv")
    block = pb.prompt_block()
    assert "yes (malabar): ആന്നേ" in block and "ഇല്ലെടാ" not in block                                     # verified appears, draft does not
    assert pb.domain_brief() and len(pb.domain_brief()) > 800


def test_sound_alike_matching_covers_spelling_variants_but_not_other_words():
    for t in ("cheytho", "cheythoo", "Cheytoo!", "cheyto", "cheythoooo", "ശരി cheythoo", "ചെയ്തോ", "ചെയ്തൊ", "ചെയ്‌തോ"):
        assert tu.yes_no(t) == "yes", t                                          # one entry ('cheytho' / 'ചെയ്തോ') covers all of these
    for t in ("cheythu", "cheytha", "chethu", "cheri", "cheytham"):
        assert tu.yes_no(t) != "yes", t                                          # a different word is not mistaken for it
    assert pb.key_typed("Cheythoo") == pb.key_typed("cheytho") == "cheyto" and pb.key_typed("cheythu") != pb.key_typed("cheytho")
    assert pb.fold_ml("ഓക്കെ") == pb.fold_ml("ഒക്കെ") and pb.fold_ml("അതേ") == pb.fold_ml("അതെ")


def test_short_words_must_match_exactly(book, tmp_path):
    fill(tmp_path / "f.csv", [{"intent": "no", "region": "malabar", "typed_form": "ila", "native_speaker_verified": "yes"}])
    pb.import_csv(tmp_path / "f.csv")
    assert tu.yes_no("ila") == "no" and not pb.matches("no", "ilo") and not pb.matches("no", "ela")     # 3-letter word: no fuzziness


# ------------------------------------------------------------------ the evaluation script
def _sheet(path):
    fill(path, [
        {"intent": "yes", "region": "malabar", "phrase_ml": "ആന്നേ", "typed_form": "cheyto", "example_sentence": "ഉവ്വ്, അയച്ചോ"},      # rules know the typed form and the example
        {"intent": "no", "region": "kochi", "phrase_ml": "ഇല്ലെടാ", "typed_form": "", "example_sentence": ""},
        {"intent": "pension_stopped", "region": "travancore", "phrase_ml": "കാശ് എത്തീല്ല", "typed_form": "kaash ethheela", "example_sentence": ""},   # rules do not know these
        {"intent": "complaint", "region": "malabar", "phrase_ml": "", "typed_form": "", "example_sentence": ""},                      # blank: skipped
    ])


def test_evaluation_counts_what_the_rules_understand_and_lists_what_to_add(tmp_path, monkeypatch, capsys):
    from backend import phrase_eval as ev
    sheet = tmp_path / "filled.csv"; _sheet(sheet)
    monkeypatch.setattr(llm, "provider", lambda: None)
    rows = ev.load_rows(str(sheet))
    assert len(rows) == 6 and {r["kind"] for r in rows} == {"phrase", "typed", "example"}
    res = ev.evaluate(rows, use_model=False)
    by = {r["text"]: r for r in res}
    assert by["cheyto"]["rules_ok"] and by["ഉവ്വ്, അയച്ചോ"]["rules_ok"]
    assert not by["കാശ് എത്തീല്ല"]["rules_ok"] and by["കാശ് എത്തീല്ല"]["rules_says"] == "not understood"
    text = ev.summarise(res)
    assert "NOT UNDERSTOOD by the rules" in text and "കാശ് എത്തീല്ല" in text and "BY REGION" in text and "BY MEANING" in text
    out = tmp_path / "res.csv"
    assert ev.run([str(sheet), "--no-model", "--out", str(out)]) == 0
    assert "Testing 6 phrases" in capsys.readouterr().out
    assert len(list(csv.DictReader(open(out, encoding="utf-8-sig")))) == 6


def test_evaluation_compares_rules_and_model_honestly(tmp_path, monkeypatch):
    from backend import phrase_eval as ev
    sheet = tmp_path / "filled.csv"; _sheet(sheet)
    # a pretend model: understands the colloquial 'no' and the pension phrase, misses the Malabar 'yes'
    know = {"ഇല്ലെടാ": "no", "കാശ് എത്തീല്ല": "pension_stopped", "kaash ethheela": "pension_stopped"}
    monkeypatch.setattr(llm, "provider", lambda: "fake")
    monkeypatch.setattr(llm, "understand", lambda text, brief, mem, recent: {"intent": know.get(text, "unclear")})
    monkeypatch.setattr(llm, "classify", lambda text: {"source": "fake", "unclear": text not in know, "case_type": know.get(text, "unsupported")})
    res = {r["text"]: r for r in ev.evaluate(ev.load_rows(str(sheet)), use_model=True)}
    assert res["ഇല്ലെടാ"]["model_ok"] is True and res["ഇല്ലെടാ"]["rules_ok"] is True              # 'ഇല്ല' stem already known to the rules
    assert res["കാശ് എത്തീല്ല"]["model_ok"] is True and res["കാശ് എത്തീല്ല"]["rules_ok"] is False and res["കാശ് എത്തീല്ല"]["either_ok"]
    assert res["ആന്നേ"]["model_ok"] is False and res["ആന്നേ"]["either_ok"] is False                   # neither layer knows it: this is the list to fix
    text = ev.summarise(list(res.values()))
    assert "UNDERSTOOD ONLY BY THE MODEL" in text and "ആന്നേ" in text and "either" in text
    # when the model call falls back to the app's own rules, that is NOT counted as the model understanding it
    monkeypatch.setattr(llm, "classify", lambda text: {"source": "rules", "unclear": False, "case_type": "pension_stopped"})
    r = ev.model_result("pension_stopped", "anything")
    assert r == ("no answer", None)
    monkeypatch.setattr(llm, "provider", lambda: None)
    assert ev.model_result("yes", "athe") == ("no model set", None)
