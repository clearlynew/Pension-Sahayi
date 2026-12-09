# പെൻഷൻ സഹായി · Pension Sahayi

[![CI](https://github.com/clearlynew/pension-sahayi/actions/workflows/ci.yml/badge.svg)](https://github.com/clearlynew/pension-sahayi/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

**A voice-first Malayalam assistant that helps elderly Kerala welfare pensioners fix a stopped pension: it finds out what went wrong,
writes the right letter to the right office, and keeps chasing the case until it is resolved.**

**[Live demo](https://d2auc3vethiljy.cloudfront.net)** · **Run it locally:** `docker compose up --build`, then open http://localhost:8000 (no API keys needed) · **[Full guide](docs/USER_GUIDE.md)**

<p>
  <img src="docs/screenshots/home.webp" alt="Home screen in Malayalam with a start button and a demo button" width="66%">
  <img src="docs/screenshots/phone.webp" alt="The same home screen on a phone" width="22%">
</p>

## The problem

Kerala's welfare pensions stop for reasons the pensioner cannot see: a name spelled one way on Aadhaar and another in the bank passbook, a
missed annual mustering, doorstep delivery that quietly ended. The person is elderly, often reads little, and does not know which office to
write to or what to say. Even after a complaint is filed, nobody follows up, so it stalls.

## What it does

- **Talk, tap or type** in Malayalam, English or Malayalam typed in English letters ("pension kittunnilla"). Every answer is read back and confirmed.
- **Finds the cause.** A rule-based name and date check spots mismatches such as an initial on one record and the full name on another, and says how they are really fixed.
- **Writes the letter** in Malayalam (with an English version alongside), addressed to the right office out of 1,034 Kerala local bodies, and **sends it only after the pensioner's own "yes"**.
- **Keeps chasing.** Each case has a timeline: a follow-up letter at day 15, then the formal appeal chain under the Kerala Right to Public Service Act once the 40-day service time has passed.
- **Keeps family in the loop.** A family member sees every letter and can flag a mistake, but can never approve one. With a Telegram bot token set,
  they get the updates for real on Telegram: scan a QR code in the Family tab, press Start, and drafts arrive with a *Flag a mistake* button.

| Writes the letter | Tracks every case | Keeps family informed |
|---|---|---|
| ![A Malayalam follow-up letter with its English version beside it](docs/screenshots/letter.webp) | ![Case cards with a progress bar, reminders and letters](docs/screenshots/cases.webp) | ![A simulated WhatsApp chat with the family](docs/screenshots/family.webp) |

## How it works

```mermaid
flowchart LR
    U["Pensioner<br/>voice, tap or text"] --> API["FastAPI server"]
    API --> SM["State machine<br/>backend/flow.py"]
    SM -->|"interpret a sentence only"| LLM["LLM (optional)<br/>Bedrock, Groq or Claude"]
    SM -->|"fallback, no key"| KW["Keyword rules and<br/>native-speaker phrasebook"]
    SM --> L["Letter templates<br/>Malayalam and English"]
    SM --> P["policy.json<br/>authorities and deadlines"]
    SM --> DB[("SQLite")]
    API --> V["Voice chain<br/>Sarvam, then Piper offline,<br/>then browser, then text"]
```

Design decisions worth knowing:

- **The language model never acts.** It only turns a sentence into a case type and details. A server-side state machine decides and performs every step, and anything that sends or changes data needs the person's confirmation. This keeps a model mistake from ever sending a letter.
- **It works with no API keys and degrades gracefully.** Without a model it falls back to keyword rules (92% on a frozen hold-out of 84 sentences, see `tests/holdout_corpus.py`: 88% when it was written, 92% after keyword normalisation was added, a rescore that was not fully blind because the three sentences it newly gets were already known misses; the language model covers the long tail); without a speech service it uses offline Piper voices, then the browser's voice, then text. It never crashes because a service is missing.
- **Government rules live in data, not code.** Who handles each pension, appeal levels and time limits are in `backend/policy.json`, each rule with its source and date, so a changed order is a one-line edit.
- **Letters are fixed templates** filled from confirmed details, so the wording sent to a government office is predictable and reviewable.
- **Privacy by default.** No audio is ever stored and no transcripts are kept (only if the person opts in, misheard sentences are kept as text with names and numbers removed, for 90 days); Aadhaar is masked to four digits, phone numbers are stored as a keyed hash, and "Delete my data" erases the account.

## Tech stack

**Backend:** Python 3.12, FastAPI, SQLite, RapidFuzz (spelling-tolerant matching), indic-transliteration · **Speech:** Sarvam AI (optional), Piper offline TTS, Web Speech API · **LLM (optional):** AWS Bedrock, Groq or Anthropic · **Frontend:** plain JavaScript, HTML and CSS with no build step · **Ops:** Docker, GitHub Actions (lint, rules freshness, tests with coverage, image build and start-up check, browser smoke test), deployed behind CloudFront.

## Quality

- **Hundreds of tests, about 90% line coverage (CI fails below 85%), no keys or network needed for the app logic.** The tests drive whole user journeys through the real HTTP endpoints (every case type, both roles, both languages), plus voice fallbacks, security and the matching rules.
- **The running app is checked too:** a browser smoke test in CI (`scripts/smoke.sh`), a load test with measured p95 times and error rates
  ([docs/LOADTEST.md](docs/LOADTEST.md)), a metrics page at `/metrics` (totals only), and a CI warning for any government rule not confirmed
  in six months (`scripts/rules_freshness.py`).
- **Security is tested:** strict Content-Security-Policy, no HTML-injection path, owner checks on every session call, request-size and rate limits (`tests/test_security.py`).
- **Language quality is measured, two ways.** `python -m tests.phrasing_report` runs about 500 phrasings through the rules; it scores 100% because every sentence in it was added after the rules once misread it, so it only guards against regressions. `python -m tests.test_holdout` runs a **frozen hold-out of 84 unseen sentences** (never used to tune the rules) and lists every miss: that is the honest number. `tests/fresh_corpus.py` is a second frozen set (90 sentences, mostly Malayalam and typed Malayalam, plus off-topic requests): the keyword rules alone understand 48 of its 72 pension problems, Amazon Nova Pro 58, and Nova Pro with the keyword rules asked next when it is unsure (what the app does) 63, with no off-topic sentence taken as a pension problem.

```bash
pip install -r requirements-dev.txt
python scripts/fetch_voices.py     # once: offline voices for the voice tests (about 240 MB)
pytest -q --cov                    # tests with coverage
ruff check backend tests           # lint
```

## Project layout

```
backend/   FastAPI app: flow (state machine), letters, mismatch (name check), places, voice, speech, llm, auth, policy.json
static/    the web app (no build step)
tests/     journey, security, voice and language tests
scripts/   test.sh, smoke.sh, loadtest.py, rules_freshness.py, fetch_voices.py (offline voices), deploy.sh
docs/      full guide and screenshots
```

## Status and limits

This is a working prototype built for a hackathon. Submission to the government portal, the family's WhatsApp feed and the SMS sign-in code
are **simulated and labelled as such** in the app; it is not connected to any Kerala Government system. The rules in `policy.json` were
assembled from public sources and need official verification. The offline voices are for research and prototype use only
(see `voices/README.md`). The privacy notice is at `/privacy` in the app. **Do not enter real personal details.** What would change for production is listed in the
[full guide](docs/USER_GUIDE.md#if-this-were-going-to-production).

## Credits and licence

Built by **Hima Prasobh**. Pitch and presentation with Rohit S.

The code is under the [MIT licence](LICENSE). The offline voices and fonts keep their own licences (`voices/README.md`, `static/fonts/`).
