"""The government rules the app relies on (backend/policy.json), read once and checked at import time.

Why a file: when an order or circular changes, a rule is edited here and nowhere else. Each rule keeps its source, its date and a status
("sourced" or "to_verify"). The status is for the team and the review pack; no function here is used to put it on a screen."""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

PATH = Path(__file__).resolve().parent / "policy.json"
STATUSES = ("sourced", "to_verify")
REQUIRED = ("id", "topic", "value", "source", "as_of", "status")


@lru_cache(maxsize=1)
def _load() -> dict[str, dict]:
    raw = json.loads(PATH.read_text(encoding="utf8"))
    out: dict[str, dict] = {}
    for r in raw["rules"]:
        missing = [k for k in REQUIRED if k not in r]
        if missing or r["status"] not in STATUSES or r["id"] in out:
            raise ValueError(f"bad rule in policy.json: {r.get('id')} {missing}")
        out[r["id"]] = r
    return out


def rule(rule_id: str) -> dict:
    return _load()[rule_id]


def value(rule_id: str, key: str | None = None, default=None):
    """The value of a rule (or one key of it)."""
    v = rule(rule_id)["value"]
    return v if key is None else v.get(key, default)


def all_rules() -> list[dict]:
    return list(_load().values())


def to_verify() -> list[dict]:
    """Rules to confirm with an office (for the review pack, never for the screen)."""
    return [r for r in all_rules() if r["status"] == "to_verify"]


INTERNAL_PREFIX: str = value("internal_case_id", "prefix")


def is_internal_reference(ref: str | None) -> bool:
    return bool(ref) and str(ref).startswith(INTERNAL_PREFIX)
