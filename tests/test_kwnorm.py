"""Keyword normalisation (backend/kwnorm.py) and its tuning set (tests/tuning_corpus.py)."""
from backend import kwnorm, llm
from tests import tuning_report


def test_typed_malayalam_is_matched_however_it_is_spelled():
    assert kwnorm.fold("kittunnilla") == kwnorm.fold("kitunila") == kwnorm.fold("kittunilla")
    for typed in ("pension kittunnilla", "pension kitunila", "penshan kittunilla"):
        assert "കിട്ടുന്നില്ല" in kwnorm.additions(typed), typed


def test_has_not_happened_reads_as_not_done():
    assert "not credited" in kwnorm.additions("pension credit aayilla")
    assert "not transferred" in kwnorm.additions("pension transfer cheythittilla")
    assert "not credited" in kwnorm.additions("പെൻഷൻ ക്രെഡിറ്റ് ആയിട്ടില്ല")
    assert "not credited" in kwnorm.additions("പെൻഷൻ ക്രെഡിറ്റായില്ല")              # the ending glued on
    assert "credited?" in kwnorm.additions("pension credit aayo") and "credited?" in kwnorm.additions("പെൻഷൻ ക്രെഡിറ്റായോ")


def test_loanwords_in_malayalam_script_become_english_and_two_word_ones_stay_together():
    assert "fingerprint" in kwnorm.additions("ഫിംഗർപ്രിന്റ് വേണം")
    adds = kwnorm.additions("ലൈഫ് സർട്ടിഫിക്കറ്റ് കൊടുക്കണം")
    assert "life certificate" in adds and adds.count("certificate") == 1


def test_word_endings_are_stripped():
    assert "അക്കൗണ്ട" in kwnorm.additions("അക്കൗണ്ടിൽ വന്നിട്ടില്ല") or "account" in kwnorm.additions("അക്കൗണ്ടിൽ വന്നിട്ടില്ല")
    assert "ഓഫീസ" in kwnorm.additions("ഓഫീസിൽ പോയി")


def test_from_the_office_is_not_it_stopped():
    assert "നിന്നു" not in kwnorm.additions("officil ninnu marupadi illa")
    assert "നിന്നു" in kwnorm.additions("pension ninnu")


def test_nothing_is_added_to_plain_english_or_unknown_words():
    assert kwnorm.additions("my grandson is visiting") == ""
    assert kwnorm.normalise("hello there") == "hello there"


def test_it_can_be_switched_off():
    kwnorm.ENABLED = False
    try:
        assert kwnorm.additions("pension kittunnilla") == ""
    finally:
        kwnorm.ENABLED = True


def test_one_word_is_not_counted_twice():
    # "kittunnilla" matches a typed-Malayalam rule AND, as കിട്ടുന്നില്ല, a Malayalam one: still one point, so home delivery wins here
    assert llm.rule_classify("pension veettil kittunnilla")["case_type"] == "doorstep_ended"


def test_the_tuning_set_score_does_not_get_worse():
    hits, total, misses = tuning_report.run(True)
    assert hits >= 56, misses                                       # 56/58 on 8 Dec 2026 (28/58 before this work)
    assert not [m for m in misses if m[1] == "unsupported"]         # never invents a situation
    assert tuning_report.run(False)[0] < hits
