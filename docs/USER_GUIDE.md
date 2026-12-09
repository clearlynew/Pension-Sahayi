# Pension Sahayi: full guide

The complete walkthrough: how to run it, every user story to try, what is real and what is simulated, and the design and privacy details.
For the short version, see the [README](../README.md).

## Run it (about a minute)

```bash
docker compose up --build
```

When the terminal says `Application startup complete`, open **http://localhost:8000** in **Chrome or Edge**. (The first build downloads about
1 GB, mostly the offline voices, so allow a few minutes.) Browsers block sound until you touch the page, so **tap anywhere once** and the first
screen is read aloud.

**Browser note:** use **Chrome or Edge**. The app speaks in any browser, but **listening (the microphone) only works in Chrome and Edge** unless a Sarvam key is set, because it relies on their built-in speech recognition. In Firefox or Safari, typing always works.

| To... | Command |
|---|---|
| Stop | `Ctrl+C` (or `docker compose down` if you used `-d`) |
| Start again, no rebuild | `docker compose up` |
| Another port | change `"8000:8000"` to e.g. `"9000:8000"` in `docker-compose.yml` |
| Without Docker (Python 3.11+) | `pip install -r requirements.txt`, `python scripts/fetch_voices.py` (offline voices, about 240 MB), then `uvicorn backend.main:app --port 8000` |

The terminal prints what is and is not available when it starts (voices, language model, database).

## What to try: the user stories

On the home screen pick one of the four **demo cards** (no sign-in). Each card gives you your **own private copy**, so nothing you do affects anyone else. Cards are
the quickest route; the normal phone-number sign-in is described at the end of this section.

### 1. A pensioner's pension has stopped (card: **Example · Mary**)

Mary, a fisheries-pension holder in Kodungallur, has stopped receiving her pension.

1. Tap the **My pension stopped** card, or say or type it ("my pension has stopped", "പെൻഷൻ നിന്നുപോയി", "pension kittunnilla").
2. The app asks one thing at a time and reads each answer back as a chip. Say or tap **Yes**, or tap ✎ to correct. Where the answer is one of a few common choices (office, issue, what you want, pension type) it shows a **pick-list, five at a time**: *None of these* shows the next five and *Other* comes last. Try: pension **fisheries**,
   Aadhaar name **K. Mary**, passbook name **Kunjumol Mary**, month **2 months ago**, birth date **don't know** (say it to skip).
3. **Notice:** the name check finds that one record uses an initial and the other the full name, explains this in plain words, says how it is really fixed (for fisheries: take the corrected Aadhaar card and the passbook to the nearest Fisheries Department office), and offers to
   write to the Fisheries Board.
4. Say **yes**. It reads the Malayalam letter aloud, line by line, and asks "ഇത് അയയ്ക്കട്ടെ?". Say **ശരി** (or **yes**, **ayyicho**).
5. The letter is "sent" (simulated). The app gives the case its own **case ID** (`APP-LOCAL-…`), shown on screen and labelled as not a government reference. In *Guided* mode you submit on the real portal yourself and enter the acknowledgement number it gives; that is stored exactly as entered and quoted in later letters.

### 2. Weeks later: the case is chased, not forgotten (card: **Mary**)

Mary's letter was sent 19 days ago and no reply came.

- On opening, the app already offers the **day-15 follow-up letter**. Say yes, then yes again to send it.
- Open **Cases** (in Malayalam: *എന്റെ ആവശ്യങ്ങൾ*): each case shows a **progress bar** (Started, Sent, Waiting, Escalated, Resolved), a dated timeline, and **what happens next and
  when**. A 🔔 banner shows when something needs the person. The buttons fit the situation: *A reply came*, *Remind the office (follow-up letter)*,
  *File the first appeal* (once its time has come), *Next steps*, and a closing button that says what happened (*Pension received*, *Mustering done*, *Document submitted*, *Problem fixed*).
- Open **⚙ Settings → Demo tools → Move time forward** and press **15 days later** and then **30 days later**. Mary's is a **fisheries** pension, paid by a Welfare Fund Board, which has its own rules: so after the follow-up letter the app offers no local-body appeal and no appeal date. Its **Next steps** say why and list the **Chief Minister's grievance system**, **RTI** and **legal help**. For a local-body pension (old age, widow, disability; or a complaint to a panchayat, like **Lakshmi**'s), at day 15 it offers the follow-up letter, and at day 40 (the notified service time) the **formal first appeal**, addressed to the Deputy Director, Office of the District Joint Director, LSGD, under the Kerala Right to Public Service Act, 2025. After the first appeal's 30-day decision time the second appeal is offered, then a revision petition to the Kerala State Right to Service Commission. A **Next steps** button is always on a chased case. For a local-body pension it lists what applies: the formal appeal once its time has come, **Application rejected? Appeal to the District Collector**, **File a grievance** (the K-SMART steps, and the Chief Minister's grievance system), **Request official information (RTI)** (writes an RTI application with the five standard questions, as a case of its own, with the fee and appeal times), and **Get legal assistance** (Vayonanma and the national helpline). It reminds that a grievance or RTI does not extend a formal appeal's deadline. The authorities and time limits come from `backend/policy.json`.
- Open **Family**: this is what Mary's son or daughter received, drawn as a phone with a simulated WhatsApp chat (the letter arrives as an attachment card). They can 👍 or flag a mistake, but only Mary's own yes
  sends a letter.

### 3. A caregiver helps a parent (card: **Rahul**)

Rahul looks after his mother Kunjamma in Thrissur. A complaint letter is waiting as a draft.

- Tap **Cases → Review draft**; the letter appears first with the buttons below it. Because Rahul is not the pensioner, he must tick **"The pensioner agrees"** before the letter can be sent.
- Say or type **"change Kunjamma to Kunjamma Devi, the name at the end"** (the example the app shows uses the person's own name). The letter is actually edited (typos, words typed without spaces, Malayalam and typed Malayalam work too),
  and both language versions update, and the letter stays on screen while you reply. Anything that is not a replacement ("I am 75 years old") is added as a note.
- In **Family**, tap **⚠ Flag a mistake** on the draft: a 🔔 notice appears in the chat; tap it and the letter reopens with the family's note,
  ready for changes. (If the letter is already open, the note appears in the chat straight away.)

### 4. A complaint taken all the way (card: **Lakshmi**)

A late-paid pension complaint went letter, follow-up, **appeal**, status *Escalated*; an older widow-pension case is *Resolved*. Open **Cases** to see
the full history and the three letters, and try **⚙ Settings → Demo tools → ↺ Reset demo data** to put the account back as it started.

### 5. The other situations

From **Example · Mary** tap the cards (or speak):
- **Mustering is due.** If you can reach an Akshaya centre, it explains the fingerprint mustering, the usual fee and the 2026 drive dates. If you cannot (health problems), it writes a request to the Secretary to verify eligibility and arrange mustering at home through Akshaya, then tells you to book it.
- **Home delivery ended.** It explains the 27 July 2026 order (pension now goes to the Aadhaar-linked bank account; only completely bedridden people are exempt) and asks whether the account is linked and whether the person is bedridden. Bedridden: ask the pension section. Not linked: the bank-visit steps, walked through one at a time, and a reminder.
- **A document is due.** Reminders 14 and 3 days before the deadline. For the income certificate it gives the real steps (Village Office, Akshaya centre, then check on the portal) and says what to do if the pension has already stopped.
- **Has my pension come?** The five portal steps (Pension Thirachil, Aadhaar number and code), then what to do if it is not paid.
- **My pension stopped** starts by saying that stoppages are often statewide funding delays, and a name mismatch comes with how it is really fixed (Aadhaar first, then the bank; for fisheries, in person at the Fisheries office).

### 6. When things go wrong

| Try | What happens |
|---|---|
| Say something unrelated ("have you eaten?") | A fixed, polite redirect; it never invents an answer |
| Say nothing / mumble | It asks if you are still there, then offers to type; the chat shows what it heard |
| Answer yes or no in your own words ("ayyicho", "yeah that's fine", "ezhuthoo", "venda") | Understood, including typed-Malayalam spellings, with no AI key |
| **Back**, **undo**, **start over** (button or voice) | Available on every screen |
| Type a name with a spelling mistake in the local body ("kodungalloor") | Matched to the official name; typing shows autocomplete |
| Deny the microphone, or go offline | A clear message says what is wrong, and typing always works |

### 7. Someone who cannot read Malayalam, or reads little

- **Family number.** At sign-up, if the person wants family kept updated, the app asks for one family member's mobile number: first the country code (for example 91, or just the country name, since families are often abroad), then the number without it (ten digits for India). Both are optional and can be skipped or changed later from the chips. They are stored with the other details and erased by "Delete my data", and the consent message says what the number is for: keeping that person updated about the letters. In this prototype the family WhatsApp view is simulated on screen; a real deployment would send the updates to that number.
- **Real updates on Telegram.** If the server has a bot token (`TELEGRAM_BOT_TOKEN` in `.env`, from @BotFather), the Family tab shows *Real updates for family on Telegram*. Tap *Show the code*: a QR code and an *Open in Telegram* link appear, valid once for 15 minutes. The family member scans it and presses Start; the card then says how many people are linked. From then on every family update (draft ready, letter filed, case resolved) also goes to their Telegram in English and Malayalam, a draft with the full letter and a *Flag a mistake* button. Tapping it asks what should change; their reply (or /skip) flags the letter, which waits for the pensioner as news and never takes over their screen. They cannot approve or send. It stops with *Stop Telegram updates* in the app, /stop in Telegram, turning family updates off, or *Delete my data*; only the Telegram chat id is stored. The app uses long polling, so it needs no public address, but only one running copy (laptop or server) may use a token at a time.
- **Family updates off.** If the person did not agree to keep family updated, the Family tab does not show the simulated WhatsApp at all. It says updates are off and offers a *Turn on family updates* button, which then asks for the country code and number.
- **Letters stay available.** Saying "No, don't send" keeps the letter as a draft (a *Review draft* button on its case card, and *Discard draft* if you do not want it). Every letter of a case, sent or draft, can be read again from the case card or the Letters list on the Cases page, with read-aloud, print and WhatsApp.
- **Step-by-step guides.** Filing a grievance on K-SMART is walked through one step at a time, asking "Done?" after each, like the status check, not a tick list. The chatbot also reads out the options on the screen.
- **English mode** (⚙ or the language button): the interface, the voice and the letter explanation switch to English, and the microphone listens for English only. In Malayalam mode it listens for Malayalam (typed Malayalam in English letters is also understood). **Names are always kept in English letters**, even when said in Malayalam, and appear that way in both versions of every letter.
- **Every letter has an English version** next to the Malayalam original (the letter itself must stay Malayalam because it goes to a Kerala
  office). Each version is entirely in its own language, except names. It is read aloud in English mode.
- **Reading aloud:** the line being read lights up; **Read again** and **Read slowly** are on the letter card.
- **Take the letter with you:** **🖨 Print / save as PDF** (Malayalam first, English meaning on a second page) and **💬 Send on WhatsApp**
  (opens your own WhatsApp with the text; nothing is sent by the app).
- **Tap-only path:** the six situations are big cards, so nobody has to know what to say. Every button you tap appears as your own message in the chat. Large text (A+), light/dark mode, male/female voice
  are under ⚙ and the header. **Log out, Delete my data and the demo tools** are also in ⚙ Settings.

### Signing in with a phone number (the regular door)

It looks like a mobile number and SMS-code screen, but this is a **prototype: no SMS is sent and any 6 digits are accepted** (production would send
a real one-time code). A new 10-digit number starts a new, empty account; the same number opens the same account later with its history. The
numbers **9000000001**, **9000000002** and **9000000003** open persistent versions of Mary, Rahul and Lakshmi. **Delete my data** (say it or
tap it, in ⚙ Settings) erases an account permanently. Logging out wipes the chat and details from the browser, so the next person never sees them.

## Where the rules come from

The government rules the app relies on (who handles a pension, appeal steps and time limits, mustering, grievance and RTI routes, the pension amount) live in one file,
`backend/policy.json`, not in the code. Each rule records its source, the date of that source and a status (*sourced* or *to be verified*). They were assembled from public
sources (Government notifications, the Kerala Right to Public Service Act 2025, local-body notices and news reports) and **need official verification before a real launch**; when an
order changes, the rule is edited in that one file. The app is not connected to any Kerala Government system.

## What is real, and what is simulated

| Real | Simulated (and labelled in the app) |
|---|---|
| Speech in and out, the name check, letters (Malayalam and English), the case timeline, reminders, day-15 follow-up and day-40 formal appeal logic, the database, privacy controls, printing and WhatsApp sharing | Submission to K-SMART (the app never invents a government-looking number; it uses its own `APP-LOCAL-…` case ID) |
| The Kerala place list (941 grama panchayats, 87 municipalities, 6 corporations) | The family's WhatsApp feed (drawn as a phone) |
| Family updates on Telegram, when a bot token is set | |
| | The passing of time (the **Move time forward** buttons) |
| | The SMS sign-in code (any 6 digits) |

## Works with no API keys

Everything above works offline except listening, which needs the internet in Chrome/Edge. Keys only make it better (put them in `.env`, see `.env.example`):

| Feature | Without keys | With a key |
|---|---|---|
| Spoken replies | Offline **Piper** voices in `voices/`: Malayalam (female, male) and English (female, male) | `SARVAM_API_KEY`: Sarvam's natural Malayalam and English voice |
| Listening | The browser's speech recognition (sends audio to Google; needs internet and microphone permission), or typing | `SARVAM_API_KEY`: Sarvam speech-to-text |
| Understanding sentences | Keyword rules for the six situations in Malayalam, English and typed Malayalam (92% on a frozen hold-out of 84 sentences, see below; typed Malayalam, English words in Malayalam script and word endings are normalised first; when unsure it asks or shows the six cards; names, dates and numbers are confirmed, and every answer stays editable as a chip) | An LLM (AWS Bedrock, Groq or Anthropic): long or unusual sentences, questions, references to earlier work |

If a service fails or a key is missing, the terminal says so and the app falls back (Sarvam, then Piper, then the browser voice, then text). It never crashes.

**To try it with keys:** copy `.env.example` to `.env` next to `docker-compose.yml` and fill in `SARVAM_API_KEY` and, for the language model,
`BEDROCK_MODEL_ID` (+ `AWS_REGION` and either `AWS_BEARER_TOKEN_BEDROCK` or `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` / `AWS_SESSION_TOKEN`; a login made in your own terminal is not visible inside Docker) or `GROQ_API_KEY` / `ANTHROPIC_API_KEY`. Models that think before answering (e.g. `gpt-oss` on Bedrock) need `LLM_MAX_TOKENS=1500`. Then `docker compose down && docker compose up -d`.
`docker compose logs` shows which keys were found, and `curl "localhost:8000/api/health?deep=1"` makes one real call to the model so a wrong model
ID shows up at once (it only answers from your own machine or network).

## How it works

```
 voice / tap / text ─►  FastAPI  ─►  state machine (backend/flow.py)  ─►  SQLite
                          │              │  performs EVERY action
                          │              └─ asks the LLM only to interpret what was said (backend/llm.py)
                          └─►  voice chain (Sarvam → Piper → browser → text)
```

- **The language model never acts.** It only turns a sentence into a case type and details; the server-side state machine decides and performs
  every step, and anything that sends or changes data needs the person's own confirmation.
- **The name check is plain code** (`backend/mismatch.py`): initial vs full word, reordered words, fuzzy similarity, birth dates more than five years apart.
- **Letters are fixed templates** (`backend/letters.py`) filled from confirmed details, in Malayalam and English, so wording is predictable.
- **The place picker** (`backend/places.py`) matches what you say or type to Kerala's official local-body names (spelling-tolerant, English or
  Malayalam, old names like Trivandrum and Cochin, same-name panchayats told apart by district), so the letter is addressed to the right office.
- **Regional Malayalam:** accents and word choice differ across Malabar, Kochi and Travancore. Speech recognition carries most of that; on top of it
  the app has a **phrasebook** (`backend/phrasebook.py`, `backend/data/`) that native speakers fill in through a spreadsheet, and a short **domain brief**
  (Kerala pension terms) that is given to the language model. Only phrases a native speaker has marked *verified* take effect, so unreviewed
  entries can never make the app mishear anyone. Matching is sound-alike ("cheytho", "cheythoo", "cheyto" are one phrase). `python -m backend.phrasebook check` tests every phrase against the rules, and `eval` measures how well the rules and the model each understand a list of real phrases.
- **Front end:** plain JavaScript in `static/`, no build step.

## Privacy and safety

- Only confirmed details are stored. **No audio and no transcripts are stored**; the one exception is the opt-in "help improve the app" setting
  below, which keeps only misheard sentences, as text, with names and numbers removed. A full Aadhaar number is never requested or kept (masked to the
  last four digits); spoken OTPs and passwords are dropped. Phone numbers are kept only as a keyed hash plus the last three digits.
- **Delete my data** erases everything, including the account.
- The family can see and flag, never approve. A caregiver must tick the pensioner's agreement.
- Web hardening is tested: strict Content-Security-Policy, no HTML injection path, no CORS, every session call checks its owner, request size and
  rate limits, no keys in the repo or the browser, dependencies pinned and scanned. Details are in `tests/test_security.py`.
- The full privacy notice, in Malayalam and English, is in the app at **`/privacy`** (linked from the home screen and the consent step).
- "Help improve the app" (Settings, off unless turned on) keeps only sentences the app could not understand, with numbers and the person's
  saved names and places removed, for 90 days; turning it off or "Delete my data" erases them. Review them with `scripts/misreads.py`.
- The metrics page (`/metrics`, JSON at `/api/metrics`) shows totals only: request counts and times, which path understood each sentence,
  which voice spoke, and how many cases and letters are stored. No names, numbers or sentences.

## If this were going to production

| Prototype | Production |
|---|---|
| Any 6 digits sign in; anyone who knows a number can open it | Real one-time SMS codes through an SMS provider, limited tries |
| Simulated K-SMART submission | Integration with the K-SMART portal, or a guided hand-off |
| SQLite file with a daily copy on the disk and a daily AWS snapshot of the whole disk (7 of each kept); the container runs as a normal user | Managed Postgres with point-in-time recovery, encrypted storage, HTTPS at the edge |
| Offline Piper voices; browser speech recognition | Sarvam for speech in both directions (key kept on the server) |
| Wikidata place list | The Local Self Government Department's official list |

**Do not enter real personal details in the prototype.**

## Tests and project map

```bash
pip install -r requirements-dev.txt
python scripts/fetch_voices.py   # once: the voice tests use the offline voices
pytest -q                        # no keys needed: the tests never read .env (tests/conftest.py)
```

About 6,800 lines of Python in `backend/`, 2,050 lines of front end in `static/`, and 3,200 lines of tests (December 2026). The tests drive whole journeys through the
real endpoints (every case type, both roles, both languages), plus voice fallbacks, security, and the matching rules. A GitHub Actions workflow
runs them and builds the image on every push.

`python -m tests.phrasing_report` runs about 500 ways people say things (changes, yes and no, the six situations) through the keyword rules, with no model. It scores 100% because every sentence in it was added after the rules misread it, so it only protects against regressions: when someone finds a new misread phrasing, add one line to `tests/phrasing_corpus.py`, fix the technique, and the test keeps it fixed. The honest accuracy number comes from `python -m tests.test_holdout`, a frozen set of 84 sentences that were never used to tune the rules (88% when it was written: 85% on the six situations, 88% on yes, no and change, 100% on change requests). On 8 Dec 2026, after keyword normalisation (`backend/kwnorm.py`), it was scored once more: 77/84 (92%), with 92% on the six situations. That rescore is not fully blind: the three sentences it newly gets were already listed as misses in the hand-over notes before the work began, although the rules were written for a separate tuning set (`tests/tuning_corpus.py`, `python -m tests.tuning_report`: 28/58 before, 56/58 after). Do not tune the rules to the hold-out; write a new set to measure again.

Other checks, each runnable on its own:

- `scripts/smoke.sh` (CI job `smoke`): a headless Chromium walks the main path at 310 px and 1280 px (demo, a typed turn, Help, Cases, a filing
  pack) and fails on any overflow or console error.
- `scripts/loadtest.py`: many simulated people talking at once, with p50/p95/p99 times and the error rate per endpoint. Measured numbers are in
  [LOADTEST.md](LOADTEST.md).
- `scripts/rules_freshness.py` (run in CI): every rule in `backend/policy.json` not confirmed for six months shows as a warning on the run, and
  rules still marked `to_verify` are listed. After checking a rule against the current order, add `"checked": "YYYY-MM-DD"` to it.

`backend/` flow, letters, edits, mismatch, places, voice, speech, llm, auth, seed (demo people) · `static/` the app · `voices/` offline voices ·
`tests/` · `Dockerfile`, `docker-compose.yml`

## Limits and licences

- The offline Piper voices (`voices/`) are an offline fallback for the prototype only. Piper itself is MIT-licensed, but the voices carry their training-data
  licences: three of the four are fine-tuned from the Blizzard-2013-based "lessac" voice (research use only), and `hfc_male` is CC BY-NC-SA (non-commercial).
  They must be replaced (Sarvam's licensed voice, or a CC BY voice) before any commercial use; details in `voices/README.md`. The Malayalam voice is
  understandable but not natural; Sarvam is the natural option.
- The fonts in `static/fonts/` (Noto Sans Malayalam and Atkinson Hyperlegible) are under the SIL Open Font License 1.1 and are served from the app itself, so the screen looks the same offline.
- A native Malayalam speaker reviewed the app's wording in December 2026, including the text added later (the Help sheet, the first-run questions and
  tour, the filing pack, the opt-in setting and the word lists in `backend/kwnorm.py`). The name dictionary (`backend/translit_ml.py`) has not been
  checked name by name, and nothing has yet been tried with older users themselves.
- The place list comes from Wikidata (CC0) plus six corporations added by hand (`backend/data/README.md`); check it against the official list.
- Voice input without a Sarvam key works only in Chrome and Edge (their built-in speech recognition, which needs the internet); in other browsers use typing. Real microphone behaviour varies by browser and device.
- **The app can only do so much, and the government has to reply.** Pension Sahayi prepares the letters, reminds, and keeps chasing, but it files nothing itself and is not connected to any government system, so it cannot see a decision or make an office act. Whether a pension is restored depends on the department actually replying and acting. What the app changes is that the pensioner knows what to send, to whom, and when to push again.
