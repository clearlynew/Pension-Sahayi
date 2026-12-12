"""The rules freshness check (scripts/rules_freshness.py, run in CI): a rule not confirmed for six months is flagged."""
import runpy
from datetime import date
from pathlib import Path

from backend import policy

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "rules_freshness.py"


def test_a_later_checked_date_counts():
    r = {"as_of": "2023-01-01"}
    assert policy.last_checked(r) == date(2023, 1, 1)
    assert policy.last_checked({**r, "checked": "2026-11-30"}) == date(2026, 11, 30)


def test_six_months_to_the_day(monkeypatch):
    rules = [{"id": "a", "as_of": "2026-01-10"}, {"id": "b", "as_of": "2025-06-01"}, {"id": "c", "as_of": "2023-01-01", "checked": "2026-12-01"}]
    monkeypatch.setattr(policy, "all_rules", lambda: rules)
    assert [r["id"] for r in policy.stale(date(2026, 7, 9))] == ["b"]            # a: one day short of six months
    assert [r["id"] for r in policy.stale(date(2026, 7, 10))] == ["b", "a"]      # oldest first
    assert policy.stale(date(2027, 5, 31)) == [rules[1], rules[0]]               # c was checked in Dec 2026


def test_every_real_rule_has_a_readable_date():
    for r in policy.all_rules():
        assert policy.last_checked(r) <= date(2027, 1, 1), r["id"]


def test_the_script_warns_and_only_strict_fails(capsys, monkeypatch):
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)    # CI sets it, which switches the output to GitHub's warning format
    main = runpy.run_path(str(SCRIPT))["main"]
    assert main(["--today", "2100-01-01"]) == 0
    out = capsys.readouterr().out
    assert "STALE" in out and "to verify" in out
    assert main(["--today", "2100-01-01", "--strict"]) == 1
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    main(["--today", "2100-01-01"])
    assert "::warning file=backend/policy.json" in capsys.readouterr().out
    first = min(policy.last_checked(r) for r in policy.all_rules())
    assert main(["--today", first.isoformat(), "--strict"]) == 0           # nothing old yet: strict passes
