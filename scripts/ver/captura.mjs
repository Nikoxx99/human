// Captura y maneja la página en Chrome sin ventana; deja las fotos en work/cap. INY inyecta un script antes de cargar; RED=20 limita la red a 20 Mb/s.
// URL_=http://127.0.0.1:4317/ node scripts/ver/captura.mjs <ancho> <alto> <dpr> pasos...   pasos: espera:ms | foto:nombre | tira:n,ms | clic:x,y | texto:"botón" | rueda:x,y,dy,n | arrastra:x,y,x2,y2 | mueve:x,y | ev:js | tecla:k | escribe:txt
import { spawn } from "node:child_process"; import { mkdtempSync, writeFileSync, rmSync, mkdirSync } from "node:fs"; import { tmpdir } from "node:os"; import { join } from "node:path";
const [w, h, dpr, ...pasos] = process.argv.slice(2); const url = process.env.URL_ || "http://127.0.0.1:4317/";
const dir = mkdtempSync(join(tmpdir(), "hum-")); mkdirSync("work/cap", { recursive: true }); const sl = (ms) => new Promise((r) => setTimeout(r, ms));
const cr = spawn("C:/Program Files/Google/Chrome/Application/chrome.exe", ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${dir}`, `--window-size=${w},${h}`, "--hide-scrollbars", "--no-first-run", "--enable-gpu", "--ignore-gpu-blocklist", "--use-angle=d3d11", "--autoplay-policy=no-user-gesture-required", "--mute-audio", ...(process.env.FLAGS || "").split(" ").filter(Boolean), "about:blank"], { stdio: ["ignore", "ignore", "pipe"] });
const ws = await new Promise((ok) => { let b = ""; cr.stderr.on("data", (d) => { b += d; const m = b.match(/ws:\/\/[^\s]+/); if (m) ok(m[0]); }); });
const port = new URL(ws).port; const t = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: "PUT" })).json();
const s = new WebSocket(t.webSocketDebuggerUrl); await new Promise((r) => (s.onopen = r)); let n = 0; const esp = new Map(); const t0 = Date.now(); const vistos = new Map();
s.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) { esp.get(m.id)?.(m); esp.delete(m.id); } else if (m.method === "Runtime.consoleAPICalled" || m.method === "Runtime.exceptionThrown" || m.method === "Log.entryAdded") { const x = m.params; const tx = (x.args?.map((a) => a.value ?? a.description).join(" ") ?? x.exceptionDetails?.exception?.description ?? x.exceptionDetails?.text ?? x.entry?.text + " " + (x.entry?.url || "")).slice(0, 1800); const c = (vistos.get(tx) || 0) + 1; vistos.set(tx, c); if (c < 3) console.log(`[${((Date.now() - t0) / 1000).toFixed(1)}]`, tx); } };
const c = (method, params = {}) => new Promise((r) => { const id = ++n; esp.set(id, r); s.send(JSON.stringify({ id, method, params })); });
const ev = async (x) => { const r = await c("Runtime.evaluate", { expression: x, returnByValue: true, awaitPromise: true }); return r.result?.result?.value ?? r.result?.exceptionDetails?.exception?.description; };
await c("Runtime.enable"); await c("Log.enable"); await c("Page.enable"); const movil = +w < 700;
await c("Emulation.setDeviceMetricsOverride", { width: +w, height: +h, deviceScaleFactor: +dpr, mobile: movil }); if (movil) await c("Emulation.setTouchEmulationEnabled", { enabled: true });
if (process.env.INY) await c("Page.addScriptToEvaluateOnNewDocument", { source: (await import("node:fs")).readFileSync(process.env.INY, "utf8") });
if (process.env.RED) { await c("Network.enable"); await c("Network.emulateNetworkConditions", { offline: false, latency: 60, downloadThroughput: +process.env.RED * 125000, uploadThroughput: 1e6 }); }
await c("Page.navigate", { url }); const raton = (type, x, y, o = {}) => c("Input.dispatchMouseEvent", { type, x, y, button: "none", ...o });
try { for (const p of pasos) { const i = p.indexOf(":"), k = i < 0 ? p : p.slice(0, i), a = i < 0 ? "" : p.slice(i + 1), v = a.split(",").map(Number);
  if (k === "espera") await sl(+a);
  else if (k === "foto") { const r = await c("Page.captureScreenshot", { format: "png" }); writeFileSync(`work/cap/${a}.png`, Buffer.from(r.result.data, "base64")); console.log("foto", a, ((Date.now() - t0) / 1000).toFixed(1)); }
  else if (k === "tira") { for (let q = 0; q < v[0]; q++) { const r = await c("Page.captureScreenshot", { format: "jpeg", quality: 70 }); if (!r.result) { console.log(JSON.stringify(r.error)); q--; await sl(100); continue; } writeFileSync(`work/cap/tira${String(q).padStart(2, "0")}.jpg`, Buffer.from(r.result.data, "base64")); console.log("tira", q, ((Date.now() - t0) / 1000).toFixed(1)); await sl(v[1]); } }
  else if (k === "clic") { await raton("mouseMoved", v[0], v[1]); await raton("mousePressed", v[0], v[1], { button: "left", buttons: 1, clickCount: 1 }); await raton("mouseReleased", v[0], v[1], { button: "left", clickCount: 1 }); }
  else if (k === "texto") { const r = await ev(`(()=>{const b=[...document.querySelectorAll('button')].find(b=>b.textContent.trim()===${JSON.stringify(a)}||b.getAttribute('aria-label')===${JSON.stringify(a)});if(!b)return 'NO HAY '+${JSON.stringify(a)};b.click();return 'ok'})()`); if (r !== "ok") console.log(r); }
  else if (k === "rueda") { await raton("mouseMoved", v[0], v[1]); await sl(60); for (let q = 0; q < v[3]; q++) { await raton("mouseWheel", v[0], v[1], { deltaX: 0, deltaY: v[2] }); await sl(70); } }
  else if (k === "arrastra") { await raton("mouseMoved", v[0], v[1]); await raton("mousePressed", v[0], v[1], { button: "left", buttons: 1, clickCount: 1 }); for (let q = 1; q <= 20; q++) { await raton("mouseMoved", v[0] + ((v[2] - v[0]) * q) / 20, v[1] + ((v[3] - v[1]) * q) / 20, { button: "left", buttons: 1 }); await sl(16); } await sl(200); await raton("mouseReleased", v[2], v[3], { button: "left", clickCount: 1 }); }
  else if (k === "gira") { await raton("mousePressed", v[0], v[1], { button: "left", buttons: 1, clickCount: 1 }); for (let q = 1; q <= v[2]; q++) { await raton("mouseMoved", v[0] + q * v[3], v[1], { button: "left", buttons: 1 }); await sl(16); } }
  else if (k === "suelta") await raton("mouseReleased", v[0], v[1], { button: "left", clickCount: 1 });
  else if (k === "mueve") await raton("mouseMoved", v[0], v[1]);
  else if (k === "ev") console.log("=>", await ev(a));
  else if (k === "tecla") { await c("Input.dispatchKeyEvent", { type: "keyDown", key: a, code: a }); await c("Input.dispatchKeyEvent", { type: "keyUp", key: a, code: a }); }
  else if (k === "escribe") await c("Input.insertText", { text: a });
} } finally { for (const [k, q] of vistos) if (q > 2) console.log("x" + q, k.slice(0, 200)); s.close(); cr.kill(); await sl(400); try { rmSync(dir, { recursive: true, force: true }); } catch {} }
