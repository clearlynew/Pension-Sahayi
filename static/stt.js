/* Sarvam speech-to-text: record 16 kHz mono PCM in the browser, then send one WAV to /api/stt
 * when the user taps stop (or the silence rule stops it). Same interface as WisprFlow.start(). */
const SarvamSTT = (() => {
  const RATE = 16000, MAX_SECONDS = 28;
  function wav16(chunks) {
    const len = chunks.reduce((n, c) => n + c.length, 0), buf = new ArrayBuffer(44 + len * 2), v = new DataView(buf);
    const w = (o, s) => [...s].forEach((c, i) => v.setUint8(o + i, c.charCodeAt(0)));
    w(0, "RIFF"); v.setUint32(4, 36 + len * 2, true); w(8, "WAVE"); w(12, "fmt ");
    v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true);
    v.setUint32(24, RATE, true); v.setUint32(28, RATE * 2, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
    w(36, "data"); v.setUint32(40, len * 2, true);
    let o = 44; for (const c of chunks) for (let i = 0; i < c.length; i++, o += 2) v.setInt16(o, Math.max(-1, Math.min(1, c[i])) * 0x7fff, true);
    return buf;
  }
  function down(f, inRate) {
    if (inRate === RATE) return f;
    const r = inRate / RATE, out = new Float32Array(Math.floor(f.length / r));
    for (let i = 0; i < out.length; i++) { const p = i * r, a = Math.floor(p), b = Math.min(a + 1, f.length - 1); out[i] = f[a] * (1 - (p - a)) + f[b] * (p - a); }
    return out;
  }
  async function start({ onLevel, sessionId = "", token = "", lang = "ml", login = false }) {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true, autoGainControl: true } });
    const AC = window.AudioContext || window.webkitAudioContext;
    let ctx; try { ctx = new AC({ sampleRate: RATE }); } catch { ctx = new AC(); }
    const src = ctx.createMediaStreamSource(stream), proc = ctx.createScriptProcessor(4096, 1, 1), mute = ctx.createGain();
    mute.gain.value = 0; src.connect(proc); proc.connect(mute); mute.connect(ctx.destination);
    const chunks = []; let samples = 0, stopped = false;
    proc.onaudioprocess = (e) => {
      if (stopped) return;
      const f = down(new Float32Array(e.inputBuffer.getChannelData(0)), ctx.sampleRate);
      let s = 0; for (let i = 0; i < f.length; i++) s += f[i] * f[i];
      onLevel && onLevel(Math.sqrt(s / f.length));
      if (samples < RATE * MAX_SECONDS) { chunks.push(f); samples += f.length; }
    };
    const teardown = () => { stopped = true; try { proc.disconnect(); src.disconnect(); mute.disconnect(); } catch {} stream.getTracks().forEach(t => t.stop()); ctx.close().catch(() => {}); };
    const self = {
      failed: false,
      async stop() {
        teardown();
        if (samples < RATE * 0.3) return "";
        try {
          const r = await fetch("/api/stt?lang=" + lang + "&sid=" + encodeURIComponent(sessionId) + (login && !token ? "&login=1" : ""), { method: "POST", headers: { "Content-Type": "audio/wav", ...(token ? { Authorization: "Bearer " + token } : {}) }, body: wav16(chunks) });
          if (!r.ok) throw new Error("stt " + r.status);
          return ((await r.json()).text || "").trim();
        } catch { self.failed = true; return ""; }
      },
      abort: teardown,
    };
    return self;
  }
  return { start };
})();
