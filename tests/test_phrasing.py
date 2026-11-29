"""The phrasing corpus: how people really say things, and the answer each should get (see tests/phrasing_corpus.py).
Everything in it is understood with NO language model. When someone finds a new misread phrasing, add it to the corpus (one line) and fix the technique."""
from tests import phrasing_report as R


def test_every_change_request_in_the_generated_corpus_is_understood():
    fails, total = R.check_change()
    assert not fails, {g: f[:5] for g, f in fails.items()}
    assert sum(total.values()) > 450


def test_sentences_that_are_not_a_replacement_are_kept_as_notes():
    assert R.check_not_changes() == []


def test_yes_no_and_change_answers():
    fails, n = R.check_yes_no()
    assert not fails and n >= 80, fails


def test_the_six_situations():
    fails, n = R.check_situations()
    assert not fails and n >= 50, fails


def test_every_unseen_round_that_was_later_fixed_stays_fixed():
    for rnd, kind, n, miss in R.check_sets():
        assert not miss, (rnd, kind, miss)


def test_the_letter_grounded_reader_uses_the_letters_own_values():
    from backend import edits
    known = ["Mary Thomas", "Thrissur Corporation pension section"]
    r = edits.parse("I want my full name at the end of the letter instead of just Mary Thomas I want it to be Mary Thomas Joseph.", known)
    assert r["x"] == "Mary Thomas" and r["y"] == "Mary Thomas Joseph" and r["at_end"]
    assert edits.parse("please reply before the festival", known) is None
