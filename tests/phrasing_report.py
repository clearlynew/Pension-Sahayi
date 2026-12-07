"""Run the phrasing corpus and print every sentence the rules misread:   python -m tests.phrasing_report"""
from __future__ import annotations

import os
import sys

os.environ.setdefault("PS_DB", "/tmp/phrasing_report.db")
os.environ["PS_NO_DOTENV"] = "1"                 # never the local .env
for k in ("ANTHROPIC_API_KEY", "GROQ_API_KEY", "BEDROCK_MODEL_ID", "LLM_PROVIDER", "SARVAM_API_KEY", "WISPR_API_KEY"):
    os.environ.pop(k, None)

from backend import edits, llm, textutil as tu   # noqa: E402
from tests import phrasing_corpus as C            # noqa: E402

KNOWN = ["Mary", "Mary Thomas", "Kunjamma", "three months", "late", "Thrissur", "the panchayat office"]


def check_change(known=None):
    fails, total = {}, {}
    for group, text, x, at_end, y in C.change_cases():
        total[group] = total.get(group, 0) + 1
        r = edits.parse(text, known if known is not None else KNOWN)
        bare = lambda v: v.strip().lower().removeprefix("the ").strip()          # "the panchayat office" and "panchayat office" are the same thing
        ok = bool(r) and bare(r["y"]) == bare(y) and (x is None or bare(r["x"]) == bare(x) or (x == "" and not r["x"])) \
            and (at_end is None or bool(r["at_end"]) == at_end)
        if not ok:
            fails.setdefault(group, []).append((text, r))
    return fails, total


def check_not_changes():
    return [t for t in C.NOT_CHANGE if (edits.parse(t, KNOWN) or {}).get("x") and not (edits.parse(t, KNOWN) or {}).get("loose")]


def check_yes_no():
    fails = []
    for want, items in (("yes", C.YES), ("no", C.NO), ("change", C.CHANGE)):
        for t in items:
            got = tu.yes_no(t)
            if got != want:
                fails.append((want, t, got))
    return fails, len(C.YES) + len(C.NO) + len(C.CHANGE)


def check_situations():
    fails, n = [], 0
    for want, items in C.SITUATIONS.items():
        for t in items:
            n += 1
            got = llm.rule_classify(t)["case_type"]
            if got != want:
                fails.append((want, t, got))
    return fails, n


def check_sets():
    """The held-out / unseen / fresh rounds: (round, kind, total, misses). Each was unseen when written, then fixed at the technique level and kept."""
    out = []
    for rnd in ("HELD", "UNSEEN", "FRESH"):
        ch = getattr(C, f"{rnd}_CHANGE")
        miss = []
        for t, x, y in ch:
            r = edits.parse(t, KNOWN)
            bare = lambda v: v.strip().lower().removeprefix("the ").strip()
            if not (r and bare(r["y"]) == bare(y) and (x == "" or bare(r["x"]) == bare(x))):
                miss.append((t, r))
        out.append((rnd, "change", len(ch), miss))
        yes, no = getattr(C, f"{rnd}_YES"), getattr(C, f"{rnd}_NO")
        miss = [(t, tu.yes_no(t)) for t in yes if tu.yes_no(t) != "yes"] + [(t, tu.yes_no(t)) for t in no if tu.yes_no(t) != "no"]
        out.append((rnd, "yes/no", len(yes) + len(no), miss))
        sit = getattr(C, f"{rnd}_SITUATIONS")
        miss = [(t, llm.rule_classify(t)["case_type"]) for w, items in sit.items() for t in items if llm.rule_classify(t)["case_type"] != w]
        out.append((rnd, "situations", sum(len(v) for v in sit.values()), miss))
    return out


def main() -> int:
    bad = 0
    f, tot = check_change()
    print("== change requests")
    for g in tot:
        n = len(f.get(g, []))
        print(f"  {g:16s} {tot[g] - n}/{tot[g]}")
        for text, r in f.get(g, [])[:12]:
            print(f"      MISS  {text!r}  ->  {r}")
        bad += n
    nc = check_not_changes()
    print(f"== not a change (kept as a note): {len(C.NOT_CHANGE) - len(nc)}/{len(C.NOT_CHANGE)}")
    for t in nc:
        print("      WRONG ", t)
    bad += len(nc)
    yf, yn = check_yes_no()
    print(f"== yes / no / change: {yn - len(yf)}/{yn}")
    for w, t, g in yf:
        print(f"      MISS  {t!r}: wanted {w}, got {g}")
    bad += len(yf)
    sf, sn = check_situations()
    print(f"== situations: {sn - len(sf)}/{sn}")
    for w, t, g in sf:
        print(f"      MISS  {t!r}: wanted {w}, got {g}")
    bad += len(sf)
    for rnd, kind, n, miss in check_sets():
        print(f"== {rnd.lower()} round, {kind}: {n - len(miss)}/{n}")
        for t, got in miss:
            print(f"      MISS  {t!r} -> {got}")
        bad += len(miss)
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
