// Desde la raíz, después de BLOOD_WS=audio bash scripts/blood.sh wasm hum_audio.root:audio
// node scripts/audio/render.mjs [frecuencia]
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { strict as assert } from 'node:assert'
import { performance } from 'node:perf_hooks'

const root = fileURLToPath(new URL('../../', import.meta.url))
const sr = Number(process.argv[2] || 48000)
assert(Number.isInteger(sr) && sr >= 8000 && sr <= 384000)
const dir = root + 'work/audio/' + (sr === 48000 ? '' : sr + '/')
mkdirSync(dir, { recursive: true })
const bytes = readFileSync(root + 'target/audio.wasm')
const module = new WebAssembly.Module(bytes)
assert.deepEqual(WebAssembly.Module.imports(module), [])
assert(bytes.length < 120000)
const w = new WebAssembly.Instance(module, {}).exports
w.__wasm_call_ctors?.()
const ptr = w.blood_alloc(2688, 16)
const quantum = 128
const timings = []
const suite = {}

function wav(file, data) {
  const h = Buffer.alloc(44)
  h.write('RIFF')
  h.writeUInt32LE(36 + data.byteLength, 4)
  h.write('WAVEfmt ', 8)
  h.writeUInt32LE(16, 16)
  h.writeUInt16LE(3, 20) // IEEE float, sin normalizar ni cuantizar.
  h.writeUInt16LE(2, 22)
  h.writeUInt32LE(sr, 24)
  h.writeUInt32LE(sr * 8, 28)
  h.writeUInt16LE(8, 32)
  h.writeUInt16LE(32, 34)
  h.write('data', 36)
  h.writeUInt32LE(data.byteLength, 40)
  writeFileSync(dir + file + '.wav', Buffer.concat([h, Buffer.from(data.buffer)]))
}

function take(name, seconds, controls, score = []) {
  const handle = w.blood_seq_open(sr)
  const buf = w.memory.buffer
  const f = new Float32Array(buf, ptr, 672)
  const state = new Int32Array(buf, ptr + 2624, 16)
  const data = new Float32Array(Math.round(sr * seconds) * 2)
  const send = (cmd, a = 0, b = 0) => w.blood_seq_cmd(handle, cmd, a, b)
  for (const [k, v] of Object.entries(controls)) send(16, Number(k), Math.round(v * 10000))
  send(3)
  score.sort((a, b) => a[0] - b[0])
  const beats = [], breaths = []
  let cursor = 0, peak = 0, delta = 0, boundary = 0, energy = 0, silent = 0
  for (let i = 0; i < data.length / 2; i += quantum) {
    while (cursor < score.length && i >= Math.round(score[cursor][0] * sr)) {
      const [, ...command] = score[cursor++]
      send(...command)
    }
    const frames = Math.min(quantum, data.length / 2 - i)
    const start = performance.now()
    const count = w.blood_seq_render_into(handle, frames, ptr, 2688)
    timings.push(performance.now() - start)
    assert.equal(w.memory.buffer, buf, 'Creció la memoria en pleno render')
    assert(count >= 0 && count <= 2)
    for (let k = 0; k < count; k++) {
      const pos = 528 + k * 16
      if (f[pos] === 1) {
        assert(f[pos + 1] >= 0 && f[pos + 1] < frames / sr)
        assert(f[pos + 2] >= 40 && f[pos + 2] <= 160)
        beats.push([i / sr + f[pos + 1], f[pos + 2]])
      } else {
        assert.equal(f[pos], 2)
        assert(f[pos + 1] > 2 && f[pos + 1] < 6)
        breaths.push([i / sr, f[pos + 1]])
      }
    }
    for (let m = 512; m < 517; m++) assert(f[m] >= 0 && f[m] <= 1)
    if (state[0] && f[512] === 0 && f[513] === 0) silent++
    for (let ch = 0; ch < 2; ch++) {
      let sum = 0
      for (let j = 0; j < frames; j++) {
        const v = f[j + 256 * ch], t = (i + j) * 2 + ch
        assert(Number.isFinite(v), name + ': muestra no finita')
        data[t] = v
        const step = Math.abs(v - (data[t - 2] || 0))
        delta = Math.max(delta, step)
        if (j === 0) boundary = Math.max(boundary, step)
        peak = Math.max(peak, Math.abs(v))
        sum += v * v
      }
      assert(Math.abs(f[512 + ch] - Math.sqrt(sum / frames)) < 1e-6)
      energy += sum
    }
  }
  assert.equal(cursor, score.length)
  assert(peak > 0.02 && peak < 10 ** (-1 / 20))
  assert.equal(silent, 0)
  assert(beats.length && breaths.length)
  for (let j = 1; j < beats.length; j++) {
    const [time, bpm] = beats[j - 1]
    assert(Math.abs(beats[j][0] - time - 60 / bpm) <= 1.1 / sr, name + " " + JSON.stringify(beats))
  }
  for (let j = 1; j < breaths.length; j++) {
    const [time, period] = breaths[j - 1]
    assert(Math.abs(breaths[j][0] - time - period) <= quantum / sr)
  }
  if (score.some(([, cmd]) => cmd === 1)) {
    assert.equal(state[0] + state[1], 0)
    assert(data.subarray(-128).every(v => v === 0))
  }
  send(0)
  assert.equal(w.blood_seq_close(handle), 1)
  wav(name, data)
  suite[name] = { peak, delta, boundary, rms: Math.sqrt(energy / data.length), silent, beats, breaths, score }
}

for (const [name, layer] of Object.entries({
  huesos: 0, vasos: 0.25, organos: 0.4, musculos: 0.65, piel: 0.9, cabello: 1
})) take(name, 12, { 0: layer })

take('corazon', 14, { 0: 0.4, 2: 0.64 }, [
  [2, 16, 1, 10000], [2, 16, 5, 10000], [5, 16, 4, 10000], [9, 16, 4, 0], [13.2, 1]
])
take('inicio', 12, {}, [[0, 17, 10, 0]])
take('contacto', 12, { 0: 0.25 }, Array.from({ length: 10 }, (_, i) => [1.65 + i, 17, 1, i]))
take('capas', 28, { 0: 0.6 }, Array.from({ length: 20 }, (_, i) => [1.6 + i * 1.27, 17, 2 + i % 2, i >> 1]))
take('gestos', 13, {}, [0, 4, 5, 6, 7, 8, 9, 11, 12].map((id, i) => [1.6 + i * 1.2, 17, id, 8000]))
take('microscopio', 21, { 0: 0.5, 1: 1, 10: 1 }, [
  [1.6, 17, 6], ...Array.from({ length: 5 }, (_, i) => [4.5 + 3 * i, 16, 11, (i + 1) * 2000]),
  [19.5, 17, 7], [19.5, 16, 10, 0], [19.5, 16, 1, 0]
])
take('recorrido', 18, { 0: 0.4, 1: 0.86, 6: 1, 9: 0 }, [
  [5, 16, 6, 0], [5, 16, 7, 10000], [5, 16, 9, 10000], [11, 16, 7, 0],
  [11, 16, 8, 10000], [11, 16, 2, 10000], [13, 16, 3, 10000], [15, 16, 3, 0]
])
take('estres', 9, { 1: 1, 5: 1, 6: 1, 8: 1, 10: 1 }, Array.from({ length: 240 }, (_, i) => [
  [0.2 + i / 30, 17, i % 2 ? 2 : 3, i % 10],
  [0.2 + i / 30, 16, i % 12, (i * 7187) % 10001]
]).flat())
w.blood_free(ptr, 2688)
timings.sort((a, b) => a - b)
const metrics = {
  sr, bytes: bytes.length, blocks: timings.length,
  mean_ms: timings.reduce((a, b) => a + b, 0) / timings.length,
  p99_ms: timings[Math.floor(timings.length * 0.99)]
}
console.table(Object.entries(suite).map(([name, { peak, delta, boundary, rms, beats, breaths }]) =>
  ({ name, peak, delta, boundary, rms, beats: beats.length, breaths: breaths.length })))
console.log(metrics)
writeFileSync(dir + 'score.json', JSON.stringify({ metrics, suite }, null, 2))
assert(metrics.mean_ms < 0.35 && metrics.p99_ms <= 1, 'Presupuesto de tiempo de audio excedido')
