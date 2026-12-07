"""Score the keyword rules on the tuning set (tests/tuning_corpus.py), with and without keyword normalisation.

    python -m tests.tuning_report"""
from __future__ import annotations

import os

os.environ.setdefault("PS_DB", "/tmp/tuning.db")
os.environ["PS_NO_DOTENV"] = "1"                 # never the local .env
for _k in ("ANTHROPIC_API_KEY", "GROQ_API_KEY", "BEDROCK_MODEL_ID", "LLM_PROVIDER", "SARVAM_API_KEY", "WISPR_API_KEY"):
    os.environ.pop(_k, None)

from backend import kwnorm, llm                  # noqa: E402
from tests import tuning_corpus as T             # noqa: E402


def run(normalise: bool = True) -> tuple[int, int, list]:
    old = kwnorm.ENABLED
    kwnorm.ENABLED = normalise
    try:
        hits = total = 0
        misses = []
        for want, items in [*T.SITUATIONS.items(), *(("unsupported", [t]) for t in T.UNSUPPORTED)]:
            for t in items:
                total += 1
                got = llm.rule_classify(t)["case_type"]
                hits += got == want
                if got != want:
                    misses.append((t, want, got))
        return hits, total, misses
    finally:
        kwnorm.ENABLED = old


if __name__ == "__main__":
    for flag in (False, True):
        h, n, m = run(flag)
        print(f"{'with' if flag else 'without'} normalisation: {h}/{n} ({100 * h / n:.0f}%)")
        for t, want, got in m:
            print(f"   {t!r}: wanted {want}, got {got}")
