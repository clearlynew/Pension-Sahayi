# Pension Sahayi helper (Chrome extension)

A side panel that reads a pension web page aloud in Malayalam or English, explains it, fills a form from the person's saved details (one
field at a time, only after "Fill" is tapped), and opens the matching problem in the Pension Sahayi app.

For now it works only on the local **Mock Pension Portal** (`/mock/portal`), a made-up site that ships with the app. It is not a copy of any
government site, and it is served only when the app is opened as `localhost`.

## Try it

1. Start the app on this computer (for example `docker compose up --build`) and open `http://localhost:8000`.
2. Sign in, or tap "Try the demo" and pick Mary.
3. In Chrome open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked** and choose this `extension` folder.
4. Open `http://localhost:8000/mock/portal/index.html?id=MOCK-0451` and click the extension's toolbar button. The helper opens beside the page.
5. **Read this page to me** → it explains the status and says it out loud. **Start this in Pension Sahayi** → the app opens on that problem.
6. Open **Name correction** on the portal, then **Fill the form with my details** → tap **Fill** for each detail. You press Submit yourself.

## What it never does

- It never submits a form or clicks a button on the page.
- It never fills passwords, OTPs, codes, check boxes or declarations.
- Page text is masked (saved names and places, every digit, e-mail addresses, links, other likely names) before it goes to the AI model.
  Known statuses are read by fixed rules, so it also works with the AI switched off.
- It runs only on `localhost` / `127.0.0.1`.

Other test records on the portal: `MOCK-0782` (mustering pending), `MOCK-0933` (paid, no problem).
