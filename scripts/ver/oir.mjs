// Renderiza el sintetizador sin navegador: picos, saltos entre muestras, graves y costo. node scripts/ver/oir.mjs [wasm] [prefijo para guardar .wav]
import { readFileSync, writeFileSync } from "node:fs";
const [f = "dist/w/audio.wasm", sal = ""] = process.argv.slice(2);
const sr = 48000, mod = new WebAssembly.Module(readFileSync(f));
const base = { 0: 0, 1: 0, 2: .5, 3: 0, 4: .2, 5: 0, 6: 0, 7: 0, 8: 0, 9: .5, 10: 0, 11: 0, 12: 1 };
const casos = {
  portada: [10, { 5: .35, 6: .3 }, []],
  armado: [12, { 5: .35, 6: .3 }, [[0.1, 10, 0]]],
  torax: [10, { 0: .6, 1: .5, 5: 1, 6: .9, 7: .5 }, []],
  musculo: [8, { 0: .65, 1: .9, 2: .5 }, []],
  micro_arteria: [8, { 1: 1, 10: 1, 11: .8, 5: .6 }, []],
  micro_nervio: [8, { 1: 1, 10: 1, 11: .6, 8: 1 }, []],
  toques: [8, { 0: .3, 1: .3, 5: .5, 6: .4 }, Array.from({ length: 24 }, (_, i) => [1 + i * .25, i % 3 ? 1 : 2, i % 10])],
  rafaga: [6, { 0: .3, 1: .3, 5: .5, 6: .4 }, Array.from({ length: 60 }, (_, i) => [1 + i * .05, [1, 6, 2, 12, 5][i % 5], i % 10])],
};
for (const [n, [seg, p, ev]] of Object.entries(casos)) {
  const W = new WebAssembly.Instance(mod, {}).exports; W.__wasm_call_ctors?.();
  const h = W.blood_seq_open(sr), b = W.blood_alloc(2688, 16) >>> 0;
  for (const [k, v] of Object.entries({ ...base, ...p })) W.blood_seq_cmd(h, 16, +k, Math.round(v * 1e4));
  W.blood_seq_cmd(h, 3, 0, 0);
  const N = Math.floor(seg * sr / 128), L = new Float32Array(N * 128), R = new Float32Array(N * 128); let k = 0, peor = 0; const t0 = performance.now();
  for (let q = 0; q < N; q++) { while (k < ev.length && ev[k][0] * sr <= q * 128) { W.blood_seq_cmd(h, 17, ev[k][1], ev[k][2]); k++; }
    const a = performance.now(); W.blood_seq_render_into(h, 128, b, 2688); peor = Math.max(peor, performance.now() - a);
    L.set(new Float32Array(W.memory.buffer, b, 128), q * 128); R.set(new Float32Array(W.memory.buffer, b + 1024, 128), q * 128); }
  const ms = performance.now() - t0; let pk = 0, e = 0, d = 0, d2 = 0, cap = 0;
  for (let i = sr * 2; i < L.length; i++) { const x = L[i]; pk = Math.max(pk, Math.abs(x), Math.abs(R[i])); e += x * x; d = Math.max(d, Math.abs(x - L[i - 1])); d2 = Math.max(d2, Math.abs(x - 2 * L[i - 1] + L[i - 2])); if (Math.abs(x) > .7) cap++; }
  // energía por debajo de 120 Hz (no la reproduce un portátil ni un teléfono)
  let lo = 0, g = 0; const al = 1 - Math.exp(-2 * Math.PI * 120 / sr); let g2 = 0; for (let i = sr * 2; i < L.length; i++) { g += al * (L[i] - g); g2 += al * (g - g2); lo += g2 * g2; }
  console.log(n.padEnd(14), "pico", pk.toFixed(3), "rms dB", (10 * Math.log10(e / (L.length - sr * 2))).toFixed(1), "salto", d.toFixed(3), "curv", d2.toFixed(3), ">0.7:", cap, "graves%", (100 * lo / e).toFixed(0), "CPU%", (ms / seg / 10).toFixed(2), "peor ms", peor.toFixed(2));
  if (sal) { const B = Buffer.alloc(44 + L.length * 4); B.write("RIFF", 0); B.writeUInt32LE(36 + L.length * 4, 4); B.write("WAVEfmt ", 8); B.writeUInt32LE(16, 16); B.writeUInt16LE(1, 20); B.writeUInt16LE(2, 22); B.writeUInt32LE(sr, 24); B.writeUInt32LE(sr * 4, 28); B.writeUInt16LE(4, 32); B.writeUInt16LE(16, 34); B.write("data", 36); B.writeUInt32LE(L.length * 4, 40);
    for (let i = 0; i < L.length; i++) { B.writeInt16LE(Math.max(-1, Math.min(1, L[i])) * 32767 | 0, 44 + i * 4); B.writeInt16LE(Math.max(-1, Math.min(1, R[i])) * 32767 | 0, 46 + i * 4); } writeFileSync(`${sal}_${n}.wav`, B); }
}
