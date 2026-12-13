# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

A mobile-first web app (FastAPI serving plain HTML, CSS and JavaScript from `static/`), used mostly on phones and also on desktops and tablets.

## Users

- **Primary: an elderly Kerala welfare pensioner and the family member helping them** (confirmed). The pensioner usually speaks Malayalam, often reads little, and often uses a son's or daughter's phone. The pensioner speaks; the family reads, types and follows the case, here or abroad.
- The family can see every letter and flag a mistake, but can never approve or send one.
- Later audiences (from the repo, not yet piloted): staff at local-body pension desks and Akshaya centres.

## Product Purpose

Pension Sahayi helps someone whose welfare pension has stopped, or is at risk:
- it finds out why;
- it writes the right letter, in Malayalam with an English version alongside, to the right office out of Kerala's 1,034 local bodies;
- it sends the letter only on the pensioner's own yes;
- it keeps chasing the case (a day-15 follow-up, then the appeal chain) until it is resolved.

It covers six situations: a stopped pension, mustering, doorstep delivery ending, a document due, checking whether the pension has come, and complaints.

Success means fewer repeat office visits, and cases that reach a resolution instead of stalling.

## Positioning

From the README and deck; the user did not choose a positioning in the interview. Portals such as Pension Thirachil and the CM portal check status or take a complaint. Akshaya helps with one visit. A general chatbot can invent an office or a rule. Pension Sahayi:
- finds the cause;
- writes to the correct office from a sourced, dated rules file;
- never lets the AI model act on its own;
- stays with the case until it is resolved.

## Operating Context

- Used at home on a family phone, often with the pensioner speaking and a helper holding the phone.
- Input is voice, tap or typing, in Malayalam, English or Manglish (Malayalam typed in English letters).
- Every answer is read back and confirmed.
- Replies are spoken aloud: Sarvam voice when available, otherwise an offline voice or the browser's voice.
- Demonstrated live to hackathon mentors and a jury, who use it off-script. Demo personas are Mary, Rahul, Lakshmi and a fresh user. There is a demo clock (fast-forward) and "Reset demo data".

## Capabilities and Constraints

**Binding scope for all design work (user, 13 Dec 2026): change the UI and UX only.**
- Do not change the system, the architecture, the conversation flows or the functionality.
- Visual and interaction design may change; what the app does, and in what order, may not.

These must be kept on every screen (confirmed):
- **Only the pensioner's own yes sends a letter.** A caregiver must tick "the pensioner agrees"; family can flag but never approve.
- **Honest labels.** Letters, case IDs and sends are marked as simulated or prototype, never passed off as official.
- **Built for elderly users:** large text sizes, light and dark themes, a tap-only path, and read-back confirmation.
- **Works without the AI model or any keys:** the word rules and the offline voice must carry every screen.

Terminology: Talk, Cases and Family tabs; Settings; Help; Review draft; Pension Thirachil; mustering; local body; K-SMART; Akshaya centre.

Language: Malayalam first, with English everywhere. Every on-screen string exists in both languages (`static/app.js` table `I`).

Technical constraints:
- plain JavaScript, no framework;
- a strict CSP (`script-src 'self'`, so no inline scripts);
- the page may not be framed (X-Frame-Options DENY).

## Brand Commitments

- The name is **പെൻഷൻ സഹായി · Pension Sahayi**, always shown in both scripts.
- The voice is plain, short and spoken-first: sentences written to be heard by an elderly listener.

## Evidence on Hand

- Demo: runs locally (`docker compose up --build`); there is no public site
- Screenshots: `docs/screenshots/` (home, phone, letter, cases, family)
- User guide: `docs/USER_GUIDE.md`; load test: `docs/LOADTEST.md`
- Accuracy: 63 of 72 held-out sentences understood with the model, about 2 in 3 with the word rules alone
- Sourced rules: `backend/policy.json` (21 rules, 18 tied to a government order)
- **Not tested with real pensioners yet.** Do not invent testimonials, usage numbers or official endorsements.

## Product Principles

1. The pensioner stays in control: nothing happens without their own yes.
2. Honest about what is real: simulated things say so.
3. Spoken first: every screen must work for someone who listens rather than reads.
4. It always works: no screen may depend on the AI model, a paid service or perfect speech.
5. Stay with the case until it is resolved.

## Accessibility & Inclusion

- **Users:** elderly, with low literacy and possibly weak eyesight or unsteady hands.
- **Language:** Malayalam script must render well.
- **Display:** many text sizes (14 to 40 px), light and dark themes, and layouts that hold from 310 px wide upward.
- **Interaction:** large tap targets, every answer read back, and a "Need help?" fallback with buttons after misheard answers.
