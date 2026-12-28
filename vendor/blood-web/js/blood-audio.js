// blood-audio.js — dependency-free BWAU v1 coarse-buffer PCM Web Audio applier.
// Mirrors pkg/web/audio.blood byte-for-byte. Registers window.__bw_caps.audio.

const MAGIC = 0x55415742; // "BWAU" LE

let ctx = null;
let master = null;
let masterGainValue = 1;
let muted = false;
let resumeAfterHidden = false;
let visibilityHooked = false;
let gestureHooked = false;

const buffers = new Map(); // sample id -> AudioBuffer
const voices = new Map(); // voice id -> { voiceId, id, src, gain, panner, retired }
const pendingUrls = new Map(); // sample id -> Promise (in-flight load_url fetch/decode)
const queuedPlays = new Map(); // sample id -> queued play requests awaiting decode
const td = new TextDecoder("utf-8");

let workletNode = null;
let workletGain = null;
let workletToken = 0;
let workletReleasePending = false;
let workletQueue = []; // raw commands (16 and up) sent before the node exists
const workletModules = new WeakMap(); // AudioContext -> Map<url, Promise>
const workletWasm = new Map(); // wasm url -> Promise<WebAssembly.Module>
const workletParams = new Map(); // last value of every raw command 16, replayed when the context is rebuilt
let workletSpec = null; // arguments of the running worklet

// Output buffer, in seconds. A bigger one survives a busy machine; the last step also halves the synthesis work.
// The steps only go up: a machine that dropped audio once will do it again.
const STEPS = [
  { latencyHint: 0.09 },
  { latencyHint: 0.17 },
  { latencyHint: 0.3, sampleRate: 24000 },
];
let step = 0;
let watchTimer = 0;
const FADE_S = 0.06;

function firstStep() {
  if (typeof navigator === "undefined") return 0;
  const small = (navigator.hardwareConcurrency || 8) <= 4 || (navigator.deviceMemory || 8) <= 4;
  const touch = typeof matchMedia === "function" && matchMedia("(pointer: coarse)").matches;
  return small || touch ? 1 : 0;
}

function fadeMaster(value, seconds = FADE_S) {
  if (!ctx || !master) return;
  const g = master.gain, now = ctx.currentTime;
  try {
    g.cancelScheduledValues(now);
    g.setValueAtTime(g.value, now);
    g.linearRampToValueAtTime(value, now + seconds);
  } catch { g.value = value; }
}

function audioCtor() {
  if (typeof window !== "undefined") {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (AC) return AC;
  }
  if (typeof globalThis !== "undefined") {
    const AC = globalThis.AudioContext || globalThis.webkitAudioContext;
    if (AC) return AC;
  }
  return null;
}

function hookVisibility() {
  if (visibilityHooked) return;
  if (typeof document === "undefined" || typeof document.addEventListener !== "function") return;
  visibilityHooked = true;
  document.addEventListener("visibilitychange", () => {
    const c = ctx;
    if (!c) return;
    if (document.visibilityState === "hidden") {
      if (c.state === "running" && typeof c.suspend === "function") {
        resumeAfterHidden = true;
        fadeMaster(0);
        // The output buffer still holds audio: stop only once it has faded.
        setTimeout(() => {
          if (resumeAfterHidden && ctx === c) c.suspend()?.catch?.(() => {});
        }, FADE_S * 1000 + (c.outputLatency || c.baseLatency || 0) * 1000 + 20);
      }
    } else if (resumeAfterHidden || c.state === "interrupted") {
      resumeAfterHidden = false;
      Promise.resolve(c.resume?.()).then(() => { if (ctx === c) fadeMaster(muted ? 0 : masterGainValue, 0.25); }, () => {});
    }
  });
}

// A rebuilt or interrupted context may need a gesture before it plays again.
function hookGesture() {
  if (gestureHooked || typeof document === "undefined" || typeof document.addEventListener !== "function") return;
  gestureHooked = true;
  document.addEventListener("pointerup", () => {
    if (workletNode && ctx && ctx.state !== "running" && !resumeAfterHidden) unlockAudio();
  }, { passive: true });
}

function newContext(AC) {
  // Safari resamples badly when the rate differs from the device's, so a refused or unknown option falls back.
  const { sampleRate, latencyHint } = STEPS[step];
  const safari = typeof window !== "undefined" && !!window.webkitAudioContext && !window.chrome;
  try { return new AC(sampleRate && !safari ? { latencyHint, sampleRate } : { latencyHint }); } catch { return new AC(); }
}

/** Seconds of audio lost since the last call: the browser's own figure when it has one, otherwise how far the audio clock fell behind. */
function dropoutMeter(c) {
  const known = () => (Number.isFinite(c.playbackStats?.underrunDuration) ? c.playbackStats.underrunDuration : null);
  let seen = known();
  let base = null;
  return {
    lost(lags) {
      const total = known();
      if (total !== null) {
        const cut = total - (seen ?? 0);
        seen = total;
        return cut;
      }
      // The clock moves one output buffer at a time, so a smaller shift says nothing.
      const lag = Math.min(...lags);
      const late = base === null ? 0 : lag - base;
      base = lag;
      return late > Math.max(0.012, (c.baseLatency || 0) * 0.6) ? late : 0;
    },
    skip() { base = null; seen = known(); },
  };
}

/** Two bad seconds out of the last ten, or one very bad second, move the sound a step up; past the last step it goes quiet. */
function watchDropouts(c, token) {
  clearInterval(watchTimer);
  const meter = dropoutMeter(c);
  const t0 = performance.now();
  let lags = [], bad = [], second = 0;
  watchTimer = setInterval(() => {
    if (token !== workletToken || ctx !== c) { clearInterval(watchTimer); return; }
    const now = performance.now();
    if (c.state !== "running" || document.visibilityState === "hidden" || now - t0 < 800) { lags = []; meter.skip(); return; }
    lags.push(now / 1000 - c.currentTime);
    if (lags.length < 40) return;
    second++;
    const lost = meter.lost(lags);
    lags = [];
    if (lost > 0) bad.push(second);
    bad = bad.filter((x) => second - x < 10);
    const hopeless = lost > 0.25;
    if (hopeless || bad.length >= 2) { clearInterval(watchTimer); stepUp(c, token, hopeless); }
  }, 25);
}

function stepUp(c, token, hopeless) {
  const spec = workletSpec;
  if (!spec) return;
  fadeMaster(0, 0.12);
  setTimeout(async () => {
    if (token !== workletToken || ctx !== c) return;
    if (step >= STEPS.length - 1) {
      stopWorklet();
      spec.onMsg?.("q");
      return;
    }
    step = hopeless ? STEPS.length - 1 : step + 1;
    stopWorklet();
    ctx = null;
    master = null;
    c.close?.()?.catch?.(() => {});
    startWorklet(...spec.args, spec.onMsg);
    for (const [a, b] of workletParams) workletQueue.push({ type: "raw", cmd: 16, a, b });
  }, 140 + (c.outputLatency || c.baseLatency || 0) * 1000);
}

function ensureContext() {
  if (ctx) return ctx;
  const AC = audioCtor();
  if (!AC) return null;
  try {
    if (!step) step = firstStep();
    ctx = newContext(AC);
    master = ctx.createGain();
    master.gain.value = muted ? 0 : masterGainValue;
    master.connect(ctx.destination);
    hookVisibility();
    hookGesture();
  } catch {
    ctx = null;
    master = null;
    return null;
  }
  return ctx;
}

function unlockAudio() {
  const c = ensureContext();
  if (!c) return;
  if (c.state !== "running" && typeof c.resume === "function") {
    const p = c.resume();
    if (p && typeof p.catch === "function") p.catch(() => {});
  }
}

function setMuted(m) {
  muted = !!m;
  fadeMaster(muted ? 0 : masterGainValue);
}

function setMasterGain(gain) {
  masterGainValue = Number.isFinite(gain) ? gain : 1;
  fadeMaster(muted ? 0 : masterGainValue);
}

function loadPcm(id, sampleRate, channels, sampleCount, dataOff, bytes, opsEnd, dv) {
  const ch = channels > 0 ? Math.min(32, channels) : 1;
  let sr = sampleRate > 0 ? sampleRate : 48000;
  if (sr < 8000) sr = 8000;
  else if (sr > 96000) sr = 96000;
  const base = opsEnd + dataOff;
  if (base > bytes.byteLength) return;
  const availSamples = Math.floor((bytes.byteLength - base) / 4);
  let frames = Math.floor(sampleCount / ch);
  const maxFrames = Math.floor(availSamples / ch);
  if (frames > maxFrames) frames = maxFrames;
  if (frames <= 0) return;
  const c = ensureContext();
  if (!c) return;
  let buf;
  try {
    buf = c.createBuffer(ch, frames, sr);
  } catch {
    return;
  }
  const absBase = bytes.byteOffset + base;
  if (ch === 1 && (absBase & 3) === 0) {
    buf.getChannelData(0).set(new Float32Array(bytes.buffer, absBase, frames));
  } else {
    for (let c0 = 0; c0 < ch; c0++) {
      const dst = buf.getChannelData(c0);
      for (let f = 0; f < frames; f++) {
        dst[f] = dv.getFloat32(base + (f * ch + c0) * 4, true);
      }
    }
  }
  buffers.set(id, buf);
}

function retireVoice(v) {
  if (!v || v.retired) return;
  v.retired = true;
  try { v.src.disconnect(); } catch {}
  try { v.gain.disconnect(); } catch {}
  try { v.panner?.disconnect(); } catch {}
  const cur = voices.get(v.voiceId);
  if (cur && cur.src === v.src) voices.delete(v.voiceId);
}

function setParam(param, value, rampS, now) {
  if (!param) return;
  if (Number.isFinite(rampS) && rampS > 0) {
    try {
      if (typeof param.cancelAndHoldAtTime === "function") {
        param.cancelAndHoldAtTime(now);
      } else if (typeof param.cancelScheduledValues === "function") {
        param.cancelScheduledValues(now);
        param.setValueAtTime(param.value, now);
      }
      param.linearRampToValueAtTime(value, now + rampS);
      return;
    } catch {}
  }
  try {
    if (typeof param.cancelScheduledValues === "function") param.cancelScheduledValues(now);
  } catch {}
  param.value = value;
}

function clampRate(rate) {
  if (!Number.isFinite(rate) || rate <= 0) return 1;
  return Math.max(0.01, Math.min(16, rate));
}

function stopVoice(voiceId, fadeS) {
  for (const [sid, q] of queuedPlays) {
    const next = q.filter((it) => it.voiceId !== voiceId);
    if (next.length === q.length) continue;
    if (next.length) queuedPlays.set(sid, next);
    else queuedPlays.delete(sid);
  }
  const v = voices.get(voiceId);
  if (!v) return;
  voices.delete(voiceId);
  const fade = Number.isFinite(fadeS) && fadeS > 0 ? fadeS : 0;
  const c = ctx;
  if (fade > 0.001 && c) {
    const now = c.currentTime;
    setParam(v.gain.gain, 0, fade, now);
    try {
      v.src.stop(now + fade + 0.02);
    } catch {
      retireVoice(v);
    }
  } else {
    try { v.src.stop(); } catch {}
    retireVoice(v);
  }
}

function playSound(id, voiceId, gain, rate, pan, loopOn, delayS) {
  if (pendingUrls.has(id) && !buffers.has(id)) {
    let q = queuedPlays.get(id);
    if (!q) q = [];
    q = q.filter((it) => it.voiceId !== voiceId);
    q.push({ voiceId, gain, rate, pan, loopOn, delayS });
    queuedPlays.set(id, q);
    return;
  }
  const c = ensureContext();
  if (!c) return;
  const buf = buffers.get(id);
  if (!buf) return;
  if (voices.has(voiceId)) stopVoice(voiceId, 0);
  const src = c.createBufferSource();
  src.buffer = buf;
  src.loop = !!loopOn;
  try { src.playbackRate.value = clampRate(rate); } catch {}
  const g = c.createGain();
  g.gain.value = Number.isFinite(gain) ? Math.max(0, gain) : 1;
  let panner = null;
  if (pan !== 0 && typeof c.createStereoPanner === "function") {
    panner = c.createStereoPanner();
    panner.pan.value = Math.max(-1, Math.min(1, Number.isFinite(pan) ? pan : 0));
  }
  src.connect(g);
  if (panner) {
    g.connect(panner);
    panner.connect(master);
  } else {
    g.connect(master);
  }
  const voice = { voiceId, id, src, gain: g, panner, retired: false };
  src.onended = () => retireVoice(voice);
  voices.set(voiceId, voice);
  const delay = Number.isFinite(delayS) && delayS > 0 ? delayS : 0;
  try {
    src.start(c.currentTime + delay);
  } catch {
    retireVoice(voice);
  }
}

function setVoiceGain(voiceId, gain, rampS) {
  const v = voices.get(voiceId);
  if (!v || !ctx) return;
  const g = Number.isFinite(gain) ? Math.max(0, gain) : 1;
  setParam(v.gain.gain, g, rampS, ctx.currentTime);
}

function setVoiceRate(voiceId, rate, rampS) {
  const v = voices.get(voiceId);
  if (!v || !ctx) return;
  setParam(v.src.playbackRate, clampRate(rate), rampS, ctx.currentTime);
}

function unloadSample(id) {
  buffers.delete(id);
  pendingUrls.delete(id);
  queuedPlays.delete(id);
  const victims = [];
  for (const [vid, v] of voices) {
    if (v.id === id) victims.push(vid);
  }
  for (const vid of victims) stopVoice(vid, 0);
}

function loadUrl(id, url) {
  if (!url) return;
  if (pendingUrls.has(id) || buffers.has(id)) return;
  const c = ensureContext();
  if (!c) return;
  const fetchFn = (typeof window !== "undefined" && window.fetch) || (typeof fetch !== "undefined" ? fetch : null);
  if (typeof fetchFn !== "function") return;
  let p;
  p = Promise.resolve(fetchFn(url))
    .then((res) => {
      if (!res || res.ok === false) throw new Error("audio fetch failed");
      return res.arrayBuffer();
    })
    .then((ab) => c.decodeAudioData(ab))
    .then((buf) => {
      if (pendingUrls.get(id) !== p) return;
      pendingUrls.delete(id);
      buffers.set(id, buf);
      const q = queuedPlays.get(id);
      queuedPlays.delete(id);
      if (q) {
        for (const it of q) playSound(id, it.voiceId, it.gain, it.rate, it.pan, it.loopOn, it.delayS);
      }
    })
    .catch(() => {
      if (pendingUrls.get(id) === p) {
        pendingUrls.delete(id);
        queuedPlays.delete(id);
      }
    });
  pendingUrls.set(id, p);
}

function cleanupWorkletNode(node) {
  if (workletNode === node) workletNode = null;
  if (node) {
    try { node.port.onmessage = null; } catch {}
    try { node.disconnect(); } catch {}
  }
  if (workletGain) {
    try { workletGain.disconnect(); } catch {}
    workletGain = null;
  }
}

function stopWorklet() {
  workletToken++;
  workletReleasePending = false;
  workletSpec = null;
  clearInterval(watchTimer);
  const n = workletNode, g = workletGain, c = ctx;
  workletNode = null;
  workletGain = null;
  if (!n) return;
  n.port.onmessage = null;
  // Cutting a sounding node clicks: let it fade before it goes.
  try { g?.gain.setTargetAtTime(0, c.currentTime, 0.012); } catch {}
  setTimeout(() => {
    try { n.port.postMessage({ type: "stop" }); } catch {}
    try { n.disconnect(); } catch {}
    try { g?.disconnect(); } catch {}
  }, 80);
}

function addWorkletModule(c, url) {
  let m = workletModules.get(c);
  if (!m) { m = new Map(); workletModules.set(c, m); }
  if (m.has(url)) return m.get(url);
  const p = Promise.resolve().then(() => c.audioWorklet.addModule(url)).catch((err) => {
    if (m.get(url) === p) m.delete(url);
    throw err;
  });
  m.set(url, p);
  return p;
}

function loadWorkletWasm(url) {
  if (workletWasm.has(url)) return workletWasm.get(url);
  const fetchFn = (typeof window !== "undefined" && window.fetch) || (typeof fetch !== "undefined" ? fetch : null);
  if (typeof fetchFn !== "function") return Promise.reject(new Error("fetch unavailable"));
  const p = Promise.resolve(fetchFn(url))
    .then((res) => {
      if (!res || res.ok === false) throw new Error("wasm fetch failed: " + url);
      return res.arrayBuffer();
    })
    .then((ab) => WebAssembly.compile(ab))
    .catch((err) => {
      if (workletWasm.get(url) === p) workletWasm.delete(url);
      throw err;
    });
  workletWasm.set(url, p);
  return p;
}

function startWorklet(workletUrl, wasmUrl, trackId, variantId, phaseId, gain, onMsg) {
  stopWorklet();
  const token = workletToken;
  const c = ensureContext();
  if (!c) { onMsg?.("x:no audio context"); return; }
  workletSpec = { args: [workletUrl, wasmUrl, trackId, variantId, phaseId, gain], onMsg };
  unlockAudio();
  (async () => {
    try {
      if (typeof c.audioWorklet?.addModule !== "function") throw new Error("AudioWorklet unavailable");
      const [, wasmModule] = await Promise.all([addWorkletModule(c, workletUrl), loadWorkletWasm(wasmUrl)]);
      if (token !== workletToken) return;
      const node = new AudioWorkletNode(c, "blood-wasm-seq", {
        numberOfInputs: 0,
        numberOfOutputs: 1,
        outputChannelCount: [2],
        processorOptions: { wasmModule, sampleRate: c.sampleRate, trackId, variantId, phaseId, autoStart: true },
      });
      const g = c.createGain();
      g.gain.value = Number.isFinite(gain) ? gain : 1;
      node.connect(g);
      g.connect(master);
      workletNode = node;
      workletGain = g;
      for (const m of workletQueue) { try { node.port.postMessage(m); } catch {} }
      workletQueue = [];
      fadeMaster(muted ? 0 : masterGainValue);
      watchDropouts(c, token);
      if (workletReleasePending) {
        workletReleasePending = false;
        try { node.port.postMessage({ type: "release" }); } catch {}
      }
      node.port.onmessage = (e) => {
        const msg = e.data;
        if (!msg || token !== workletToken) return;
        switch (msg.type) {
          case "events":
            onMsg?.("e:" + (msg.ev || []).join(",") + "|" + (msg.m || []).join(","));
            break;
          case "meters":
            onMsg?.("m:" + (msg.m || []).join(","));
            break;
          case "released":
            onMsg?.("r");
            cleanupWorkletNode(node);
            break;
          case "error":
            onMsg?.("x:" + (msg.message || "worklet error"));
            cleanupWorkletNode(node);
            break;
        }
      };
      node.onprocessorerror = () => {
        if (token !== workletToken) return;
        onMsg?.("x:worklet processor error");
        cleanupWorkletNode(node);
      };
    } catch (err) {
      if (token === workletToken) onMsg?.("x:" + String(err?.message || err));
    }
  })();
}

function workletCmd(cmd, a, b) {
  if (cmd === 0) { stopWorklet(); return; }
  if (cmd === 6) {
    if (workletGain) workletGain.gain.value = a / 1000;
    return;
  }
  if (cmd >= 16) {
    if (cmd === 16) workletParams.set(a, b);
    if (workletNode) {
      try { workletNode.port.postMessage({ type: "raw", cmd, a, b }); } catch {}
    } else if (workletQueue.length < 128) {
      workletQueue.push({ type: "raw", cmd, a, b });
    }
    return;
  }
  if (cmd === 1) {
    if (workletNode) {
      try { workletNode.port.postMessage({ type: "release" }); } catch {}
    } else {
      workletReleasePending = true;
    }
    return;
  }
  if (!workletNode) return;
  try {
    switch (cmd) {
      case 2: workletNode.port.postMessage({ type: "jump", phaseId: a }); break;
      case 3: workletNode.port.postMessage({ type: "start", trackId: a, phaseId: b }); break;
      case 4: workletNode.port.postMessage({ type: "setVariant", variantId: a }); break;
      case 5: workletNode.port.postMessage({ type: "stepLead" }); break;
    }
  } catch {}
}

export function applyAudio(bytes, onMsg) {
  if (!(bytes instanceof Uint8Array)) bytes = new Uint8Array(bytes);
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (bytes.byteLength < 16 || dv.getUint32(0, true) !== MAGIC) {
    throw new Error("blood-audio: bad BWAU header");
  }
  const ver = dv.getUint16(4, true);
  if (ver !== 1) throw new Error(`blood-audio: unsupported BWAU v${ver}`);
  const opsLen = dv.getUint32(8, true);
  const dataLen = dv.getUint32(12, true);
  const opsEnd = 16 + opsLen;
  if (opsEnd + dataLen > bytes.byteLength) throw new Error("blood-audio: truncated frame");

  let p = 16;
  const u = () => {
    let v = 0, s = 0, b;
    do { b = bytes[p++]; v |= (b & 127) << s; s += 7; } while (b & 128);
    return v >>> 0;
  };
  const f = () => { const v = dv.getFloat32(p, true); p += 4; return v; };
  const u8 = () => bytes[p++];
  const strAt = (off, len) => {
    const base = opsEnd + off;
    if (base + len > bytes.byteLength) return "";
    return td.decode(bytes.subarray(base, base + len));
  };

  let count = 0;
  while (p < opsEnd) {
    const op = bytes[p++];
    count++;
    switch (op) {
      case 1: // unlock
        unlockAudio();
        break;
      case 2: // set_muted
        setMuted(u8() !== 0);
        break;
      case 3: // set_master_gain
        setMasterGain(f());
        break;
      case 4: { // load_pcm_f32
        const id = u(), sr = u(), ch = u(), n = u(), off = u();
        loadPcm(id, sr, ch, n, off, bytes, opsEnd, dv);
        break;
      }
      case 5: { // play
        const id = u(), voiceId = u(), gain = f(), rate = f(), pan = f();
        const loopOn = u8() !== 0;
        const delay = f();
        playSound(id, voiceId, gain, rate, pan, loopOn, delay);
        break;
      }
      case 6: { // stop
        const voiceId = u(), fade = f();
        stopVoice(voiceId, fade);
        break;
      }
      case 7: { // set_voice_gain
        const voiceId = u(), gain = f(), ramp = f();
        setVoiceGain(voiceId, gain, ramp);
        break;
      }
      case 8: { // set_voice_rate
        const voiceId = u(), rate = f(), ramp = f();
        setVoiceRate(voiceId, rate, ramp);
        break;
      }
      case 9: // unload
        unloadSample(u());
        break;
      case 10: { // load_url
        const id = u(), off = u(), len = u();
        loadUrl(id, strAt(off, len));
        break;
      }
      case 11: { // worklet_start
        const off1 = u(), len1 = u(), off2 = u(), len2 = u();
        const trackId = dv.getUint32(p, true); p += 4;
        const variantId = dv.getUint32(p, true); p += 4;
        const phaseId = dv.getUint32(p, true); p += 4;
        const gain = f();
        startWorklet(strAt(off1, len1), strAt(off2, len2), trackId, variantId, phaseId, gain, onMsg);
        break;
      }
      case 12: { // worklet_cmd
        const cmd = u(), a = u(), b = u();
        workletCmd(cmd, a, b);
        break;
      }
      default:
        throw new Error("blood-audio: unknown BWAU op " + op);
    }
  }
  return count;
}

if (typeof window !== "undefined") {
  window.__bw_caps = window.__bw_caps || {};
  window.__bw_caps.audio = applyAudio;
}
