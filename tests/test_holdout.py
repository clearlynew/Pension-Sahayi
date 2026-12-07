"""Score the keyword rules (no language model) on the frozen hold-out set in tests/holdout_corpus.py.

    python -m tests.test_holdout      # prints the score and every miss

This is the honest accuracy number. The test below only guards against the score getting WORSE; never tune the rules to these sentences."""
from __future__ import annotations

import os

os.environ.setdefault("PS_DB", "/tmp/holdout.db")
os.environ["PS_NO_DOTENV"] = "1"                 # never the local .env
for _k in ("ANTHROPIC_API_KEY", "GROQ_API_KEY", "BEDROCK_MODEL_ID", "LLM_PROVIDER", "SARVAM_API_KEY", "WISPR_API_KEY"):
    os.environ.pop(_k, None)

from backend import edits, llm, textutil as tu   # noqa: E402
from tests import holdout_corpus as H            # noqa: E402

KNOWN = ["Mary", "Mary Thomas", "Kunjamma", "three months", "late", "Thrissur", "the panchayat office"]


def run() -> tuple[dict, list]:
    """-> ({kind: (hits, total)}, misses)"""
    score, misses = {}, []

    hits = total = 0
    for want, items in H.SITUATIONS.items():
        for t in items:
            total += 1
            got = llm.rule_classify(t)["case_type"]
            hits += got == want
            if got != want:
                misses.append(("situation", t, want, got))
    score["situations"] = (hits, total)

    hits = total = 0
    for want, items in (("yes", H.YES), ("no", H.NO), ("change", H.CHANGE)):
        for t in items:
            total += 1
            got = tu.yes_no(t)
            hits += got == want
            if got != want:
                misses.append(("yes/no/change", t, want, got))
    score["yes/no/change"] = (hits, total)

    bare = lambda v: v.strip().lower().removeprefix("the ").strip()
    hits = total = 0
    for t, x, y in H.CHANGES:
        total += 1
        r = edits.parse(t, KNOWN)
        ok = bool(r) and bare(r["y"]) == bare(y) and (x == "" or bare(r["x"]) == bare(x))
        hits += ok
        if not ok:
            misses.append(("change", t, f"{x!r} -> {y!r}", r))
    score["change requests"] = (hits, total)
    return score, misses


def test_the_hold_out_score_does_not_get_worse():
    score, _ = run()
    hits = sum(h for h, _ in score.values())
    total = sum(n for _, n in score.values())
    assert total >= 80
    assert hits / total >= BASELINE, f"hold-out accuracy fell to {hits}/{total}"


BASELINE = 0.91    # 74/84 (88%) when written; 77/84 (92%) on 8 Dec 2026 after keyword normalisation (not fully blind: the three sentences
                   # it newly gets were already listed as misses in the hand-over notes). This only guards against it getting worse.


if __name__ == "__main__":
    score, misses = run()
    for kind, (h, n) in score.items():
        print(f"{kind:16} {h}/{n}  ({100 * h / n:.0f}%)")
    th, tn = sum(h for h, _ in score.values()), sum(n for _, n in score.values())
    print(f"{'TOTAL':16} {th}/{tn}  ({100 * th / tn:.0f}%)")
    for m in misses:
        print("MISS", m)
