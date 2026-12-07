#!/usr/bin/env python3
"""Review the sentences the app could not understand (only from people who turned on "Help improve the app").

    python scripts/misreads.py                 # newest first, as a table
    python scripts/misreads.py --csv > m.csv   # for a spreadsheet
    # on the server (as the app user, so the database files stay its own):
    #   docker compose exec -u app pension-sahayi python scripts/misreads.py

Sentences are already scrubbed (digits, saved names and places, capitalised words), but read them before sharing: a Malayalam-script
name the person never saved can remain. Never shows who said what. Entries older than 90 days are deleted when this runs.
To use one: add it, rewritten in your own words, to tests/tuning_corpus.py (never to the frozen hold-out), then fix the rules."""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend import db, misreads  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", action="store_true", help="write CSV to standard output")
    a = ap.parse_args(argv)
    with db.conn() as c:
        rows = misreads.review(c)
    if a.csv:
        w = csv.DictWriter(sys.stdout, fieldnames=["created", "stage", "field", "lang", "text"])
        w.writeheader()
        w.writerows(rows)
        return 0
    for r in rows:
        print(f"{r['created'][:10]}  {r['stage']:<16} {(r['field'] or '-'):<14} {r['lang']}  {r['text']}")
    print(f"{len(rows)} misread sentence(s) kept")
    return 0


if __name__ == "__main__":
    sys.exit(main())
