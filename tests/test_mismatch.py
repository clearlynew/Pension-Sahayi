from datetime import date

from backend.mismatch import check
from backend.textutil import ml_date, spoken_ref, sanitize, yes_no


def codes(a, b, d1=None, d2=None, **kw):
    return [f.code for f in check(a, b, d1, d2, **kw)]


def test_initial_matches_full_word_first_letter():
    assert codes("K. Mary", "Kunjumol Mary") == ["initial"]
    assert codes("കെ. മേരി", "Kunjumol Mary") == ["initial"]
    assert codes("K. Mary", "Kunjumol Thomas") == ["different"]   # initial alone is not enough


def test_reordered_words():
    assert codes("Mary Kunjumol", "Kunjumol Mary") == ["order"]


def test_spelling_variant_and_match_and_different():
    assert codes("Kunjumol Mary", "കുഞ്ഞുമോൾ മേരി") in (["spelling"], [])
    assert codes("Lakshmi", "ലക്ഷ്മി") == []
    assert codes("Sreedharan", "Sridharan") == []
    f = check("Ravi", "Suresh Kumar")[0]
    assert f.code == "different" and f.ask_same_person


def test_dob_gap_over_five_years():
    assert codes("Mary", "Mary", date(1950, 1, 1), date(1958, 1, 1)) == ["dob"]
    assert codes("Mary", "Mary", date(1950, 1, 1), date(1954, 6, 1)) == ["dob"]      # any difference is flagged, not only a big one
    assert codes("Mary", "Mary", date(1960, 4, 1), date(1959, 4, 1)) == ["dob"]
    assert codes("Mary", "Mary", date(1950, 4, 1), date(1950, 4, 1)) == []
    assert codes("Mary", "Mary", date(1950, 1, 1), date(1950, 1, 1), year_only=True) == []
    assert codes("Mary", "Mary", date(1950, 6, 1), date(1950, 1, 1), year_only=True) == []


def test_check_order_first_flag_is_initial():
    assert codes("K. Mary", "Kunjumol Mary", date(1950, 1, 1), date(1960, 1, 1)) == ["initial", "dob"]


def test_words_and_privacy():
    assert ml_date(date(2026, 11, 23)) == "രണ്ടായിരത്തി ഇരുപത്തിയാറ് നവംബർ ഇരുപത്തിമൂന്ന്"
    assert spoken_ref("PGRG-00002312-2023").endswith("രണ്ട് പൂജ്യം രണ്ട് മൂന്ന്") and spoken_ref("KSMART-2026-004812").endswith("പൂജ്യം പൂജ്യം നാല് എട്ട് ഒന്ന് രണ്ട്")
    assert sanitize("1234 5678 9012")[0] == "XXXX XXXX 9012"
    assert sanitize("OTP 4321")[0] == ""
    assert yes_no("ശരിയല്ല") == "no" and yes_no("Suresh") is None


def test_more_ways_to_say_yes():
    for w in ("സമ്മതമാണ്.", "സമ്മതം", "ayyicho", "അയച്ചോ", "ശരിയാണ്", "ആവാം"):
        assert yes_no(w) == "yes", w
