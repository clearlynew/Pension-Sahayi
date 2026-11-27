/* Wispr Flow streaming client.
 *
 * The browser streams 16 kHz mono 16-bit audio straight to Wispr Flow's WebSocket using a
 * short-lived client token minted by our backend (the API key never reaches the browser).
 * Languages are always ["ml","en"]; the pensioner's first name is sent as user_first_name.
 *
 * Protocol constants live here so they are easy to adjust against Wispr's current docs.
 * NOTE: written from Wispr's public API description and not testable without a key.
 */
const WisprFlow = (() => {
  const RATE = 16000, PACKET_SAMPLES = 8000; // 0.5 s packets

  function b64(u8) {
    let s = ""; const CH = 0x8000;
    for (let i = 0; i < u8.length; i += CH) s += String.fromCharCode.apply(null, u8.subarray(i, i + CH));
    return btoa(s);
  }
  function wav16(int16) {
    const n = int16.length * 2, buf = new ArrayBuffer(44 + n), v = new DataView(buf);
    const w = (o, s) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
    w(0, "RIFF"); v.setUint32(4, 36 + n, true); w(8, "WAVE"); w(12, "fmt ");
    v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
    v.setUint32(24, RATE, true); v.setUint32(28, RATE * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
    w(36, "data"); v.setUint32(40, n, true);
    new Int16Array(buf, 44).set(int16);
    return new Uint8Array(buf);
  }
  function downsample(f32, inRate) {
    if (inRate === RATE) return f32;
    const ratio = inRate / RATE, out = new Float32Array(Math.floor(f32.length / ratio));
    for (let i = 0; i < out.length; i++) {
      const p = i * ratio, i0 = Math.floor(p), i1 = Math.min(i0 + 1, f32.length - 1), f = p - i0;
      out[i] = f32[i0] * (1 - f) + f32[i1] * f;
    }
    return out;
  }

  /** Opens mic + Wispr socket. Returns a session with stop() -> Promise<string transcript>. */
  async function start({ token, wsUrl, firstName, onLevel, onError }) {
    const stream = await navigator.mediaDevices.getUserMedia({
      audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    const AC = window.AudioContext || window.webkitAudioContext;
    let ctx; try { ctx = new AC({ sampleRate: RATE }); } catch { ctx = new AC(); }
    const src = ctx.createMediaStreamSource(stream);
    const proc = ctx.createScriptProcessor(4096, 1, 1);
    const mute = ctx.createGain(); mute.gain.value = 0;
    src.connect(proc); proc.connect(mute); mute.connect(ctx.destination);

    const ws = new WebSocket(`${wsUrl}?client_key=Bearer%20${encodeURIComponent(token)}`);
    let authed = false, closed = false, packets = 0, pos = 0, text = "", final = false, doneResolve = null;
    const queue = []; let pend = [], pendLen = 0, pendVol = 0;

    const send = (o) => ws.readyState === 1 && ws.send(JSON.stringify(o));
    const flushQueue = () => { while (authed && queue.length) send(queue.shift()); };
    ws.onopen = () => send({
      type: "auth", access_token: token, language: ["ml", "en"],
      context: { app: { type: "other" }, dictionary_context: [], ...(firstName ? { user_first_name: firstName } : {}),
                 textbox_contents: { before_text: "", selected_text: "", after_text: "" } } });
    ws.onmessage = (ev) => {
      let m; try { m = JSON.parse(ev.data); } catch { return; }
      if (m.status === "auth" || m.status === "authenticated") { authed = true; flushQueue(); }
      else if (m.status === "text" && m.body && typeof m.body.text === "string") {
        text = m.body.text; if (m.final) { final = true; doneResolve && doneResolve(text); }
      } else if (m.status === "error" || m.error) { onError && onError(m); doneResolve && doneResolve(text); }
    };
    ws.onerror = () => { onError && onError({ error: "socket" }); doneResolve && doneResolve(text); };
    ws.onclose = () => { closed = true; doneResolve && doneResolve(text); };

    function pushPacket(i16, vol) {
      const msg = { type: "append", position: pos++, audio_packets: {
        packets: [b64(wav16(i16))], volumes: [vol], packet_duration: i16.length / RATE,
        audio_encoding: "wav", byte_encoding: "base64" } };
      packets++; authed ? send(msg) : queue.push(msg);
    }
    proc.onaudioprocess = (e) => {
      const f = downsample(new Float32Array(e.inputBuffer.getChannelData(0)), ctx.sampleRate);
      let sum = 0; for (let i = 0; i < f.length; i++) sum += f[i] * f[i];
      const rms = Math.sqrt(sum / f.length); onLevel && onLevel(rms);
      const i16 = new Int16Array(f.length);
      for (let i = 0; i < f.length; i++) i16[i] = Math.max(-1, Math.min(1, f[i])) * 0x7fff;
      pend.push(i16); pendLen += i16.length; pendVol = Math.max(pendVol, rms);
      while (pendLen >= PACKET_SAMPLES) {
        const all = new Int16Array(pendLen); let o = 0; pend.forEach(a => { all.set(a, o); o += a.length; });
        pushPacket(all.slice(0, PACKET_SAMPLES), pendVol);
        const rest = all.slice(PACKET_SAMPLES); pend = rest.length ? [rest] : []; pendLen = rest.length; pendVol = 0;
      }
    };
    function teardown() {
      try { proc.disconnect(); src.disconnect(); mute.disconnect(); } catch {}
      stream.getTracks().forEach(t => t.stop()); ctx.close().catch(() => {});
    }
    return {
      /** stop recording, commit, and wait (max 10 s) for Wispr's final text. */
      async stop() {
        teardown();
        if (pendLen) { const all = new Int16Array(pendLen); let o = 0; pend.forEach(a => { all.set(a, o); o += a.length; }); pushPacket(all, pendVol); }
        const waitAuth = Date.now() + 4000; while (!authed && !closed && Date.now() < waitAuth) await new Promise(r => setTimeout(r, 80));
        flushQueue(); send({ type: "commit", total_packets: packets });
        const out = await new Promise(res => { doneResolve = res; if (final || closed) res(text); setTimeout(() => res(text), 10000); });
        try { ws.close(); } catch {}
        return (out || "").trim();
      },
      abort() { teardown(); try { ws.close(); } catch {} },
    };
  }
  return { start };
})();
