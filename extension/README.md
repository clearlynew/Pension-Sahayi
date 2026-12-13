# Pension Sahayi helper (Chrome extension)

A side panel that reads a pension web page aloud in Malayalam or English, explains it, fills a form from the person's saved details (one
field at a time, only after "Fill" is tapped), and opens the matching problem in the Pension Sahayi app.

For now it works only on the local **Mock Pension Portal** (`/mock/portal`), a made-up site that ships with the app. It is not a copy of any
government site, and it is served only when the app is opened as `localhost`.

## Try it

1. Start the app on this computer (for example `docker compose up --build`) and open `http://localhost:8000`.
2. Sign in, or tap "Try the demo" and pick Mary. Use the microphone in the app once, so Chrome allows it for this site.
3. In Chrome open `chrome://extensions`, turn on **Developer mode**, click **Load unpacked** and choose this `extension` folder.
4. Open `http://localhost:8000/mock/portal/index.html?id=MOCK-0451` and click the extension's toolbar button. The helper opens beside the page.
5. Tap **Guide me, step by step**. The first time, the helper asks you to allow the microphone once (a small page opens; tap Allow).

## The guided journey (what to demo)

The helper speaks each step, highlights the box on the page, and listens for your answer (or tap the buttons, or type).

1. **Status:** it explains why Mary's pension is suspended and asks "Shall I open the name correction request?" Say **yes**.
2. **Form:** for each box it offers a saved detail ("Name on Aadhaar: Mary Joseph. Shall I fill it in?"). Say **yes**, or **no** and say the
   right value: it reads back what it heard ("9 8 4 7…, is that right?") and fills only after a yes. It writes the reason from her saved
   names. The Aadhaar copy, the declaration tick and the **Continue** button are left to you.
3. **Check:** it reads your details back. Press **Confirm and send code**.
4. **Code:** you type the code yourself (practice code 246810). If you say it aloud, the helper refuses to take it.
5. **Received:** it reads the reference number and offers to follow it up in Pension Sahayi. Back on the status page, it now says
   "under review". **Reset practice data** (page footer) starts the journey again.

The app's **Portal** tab runs the same guided journey inside the app, for phones (which cannot run extensions).

## What it never does

- It never submits a form or presses a button on the page. It opens a plain link only after you say yes.
- It never fills passwords, OTPs, codes, check boxes or declarations.
- Page text is masked (saved names and places, every digit, e-mail addresses, links, other likely names) before it goes to the AI model.
  Known statuses are read by fixed rules, so it also works with the AI switched off.
- It runs only on `localhost` / `127.0.0.1`.

Other test records on the portal: `MOCK-0782` (mustering pending), `MOCK-0933` (paid, no problem).
