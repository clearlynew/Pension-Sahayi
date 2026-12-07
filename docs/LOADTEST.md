# Load test (8 Dec 2026)

Measured with `scripts/loadtest.py` against the production image (`docker build .`), run in a container limited to **2 CPUs and 2 GB**,
the size of the t3.small the app is deployed on. No API keys, so sentences are understood by the keyword rules and spoken by the offline
Piper voice.

Each simulated person taps the one-tap demo, says one of five pension problems, then answers whatever is on the screen (the first
option, yes, approve the letter) until that problem is finished, pausing about 2 seconds between turns. A conversation is 8 turns on
average. Rate limits were switched off for the test (`RL_TURN=0 RL_SIGNUP=0`), because every simulated person comes from one machine.

## Conversation only (no voice)

| People at once | Requests/s | Turn p50 | Turn p95 | Turn p99 | Demo sign-in p95 | Errors | Conversations finished |
|---|---|---|---|---|---|---|---|
| 20 | 11 | 19 ms | 26 ms | 42 ms | 0.6 s | 0 | 64 of 64 (16 with a letter) |
| 50 | 28 | 17 ms | 34 ms | 98 ms | 1.7 s | 0 | 145 of 145 (55 with a letter) |
| 100 | 55 | 17 ms | 71 ms | 615 ms | 2.1 s | 0 | 298 of 298 (102 with a letter) |
| 200 | 105 | 20 ms | 748 ms | 1.5 s | 2.4 s | 0 | 560 of 560 (188 with a letter) |

12,000 requests, **0 errors**, memory under 410 MB. Turns stay fast up to about 100 people talking at once; at 200 the slowest
5% wait about three quarters of a second.

## With voice (every answer spoken by Piper)

Started on a fresh server, so the voice cache was empty.

| People at once | Turn p95 | Voice p50 | Voice p95 | Voice max | Errors |
|---|---|---|---|---|---|
| 5 (cache empty) | 174 ms | 95 ms | 6.4 s | 9.2 s | 0 |
| 10 | 97 ms | 14 ms | 190 ms | 4.0 s | 0 |
| 25 | 29 ms | 14 ms | 69 ms | 90 ms | 0 |

**The offline voice is the bottleneck.** Making a new Malayalam sentence with Piper takes seconds of CPU, and several at once queue
behind each other: with an empty cache and only 5 people, the slowest answers took 6 to 9 seconds to start speaking. Once a sentence
is cached (the last 64 sentences of up to 400 characters) it comes back in milliseconds, which is why the 10- and 25-person runs look
fast. Those runs flatter real use: every simulated person was the same demo pensioner, so the same sentences repeated. Real people
have different names, places and dates, so more sentences are new. Sarvam (with a key) moves this work off the server.

## What these numbers do not show

- **A t3.small is slower than this test machine.** The test ran on 2 cores of an AMD Ryzen 7 6800HS. A t3.small has 2 burstable
  vCPUs with a 20% baseline each: it runs at full speed until its CPU credits run out, then much slower. Expect lower numbers under
  long, heavy load.
- **No language model.** With Bedrock, Groq or Anthropic configured, each turn that needs the model waits about 1 to 2 seconds for it.
  That wait is network time, not server CPU, so it adds to every turn's time but does not lower capacity much.
- **Demo sign-in is the slowest call** (p50 about 20 ms, but p95 0.6 to 2.4 s under load): each tap creates a private copy of the
  demo person in SQLite, and these writes queue up.
- One machine generated the load, over the local network: no internet latency, TLS or CloudFront.

## Run it again

```bash
docker build -t ps-load .
docker run -d --name ps-load --cpus=2 --memory=2g -p 127.0.0.1:8020:8000 -e RL_TURN=0 -e RL_SIGNUP=0 ps-load
python scripts/loadtest.py --url http://127.0.0.1:8020 --users 50 --duration 60            # add --voice to speak every answer
docker rm -f ps-load
```

Only point it at a server you run yourself. While it runs, `/metrics` on the server shows the same p50/p95/p99 from the server's side.
