#!/usr/bin/env python3
"""Warn when a government rule in backend/policy.json has not been confirmed for more than six months, and list the rules still marked
'to_verify'. Runs in CI as warnings (the build still passes); --strict makes a stale rule fail it.

    python scripts/rules_freshness.py [--months 6] [--today YYYY-MM-DD] [--strict]

To clear a warning, check the rule against the current order or circular, then add "checked": "YYYY-MM-DD" to it (or update the
rule, its source and as_of if it changed)."""
from __future__ import annotations

import argparse
import os
import sys
from datetime import date
from pathlib import Path

os.environ["PS_NO_DOTENV"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend import policy  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--months", type=int, default=6)
    ap.add_argument("--today", type=date.fromisoformat, default=date.today())
    ap.add_argument("--strict", action="store_true", help="exit 1 when a rule is stale")
    a = ap.parse_args(argv)
    gh = bool(os.environ.get("GITHUB_ACTIONS"))
    old = policy.stale(a.today, a.months)
    for r in old:
        msg = f"rule '{r['id']}' ({r['topic']}) last confirmed {policy.last_checked(r)}: check it is still in force, then add \"checked\""
        print(f"::warning file=backend/policy.json,title=Rule not checked for {a.months}+ months::{msg}" if gh else f"STALE   {msg}")
    for r in policy.to_verify():
        msg = f"rule '{r['id']}' ({r['topic']}) is still 'to_verify': confirm it with the office"
        print(f"::notice file=backend/policy.json,title=Rule to verify::{msg}" if gh else f"VERIFY  {msg}")
    print(f"{len(policy.all_rules())} rules: {len(old)} not confirmed for {a.months}+ months, {len(policy.to_verify())} to verify")
    return 1 if a.strict and old else 0


if __name__ == "__main__":
    sys.exit(main())
