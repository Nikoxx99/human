# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy>=2", "matplotlib>=3.9"]
# ///
"""uv run scripts/audio/measure.py [frecuencia] después de render.mjs."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

folder = Path(__file__).resolve().parents[2] / "work/audio"
if len(sys.argv) > 1 and sys.argv[1] != "48000":
    folder /= sys.argv[1]
report = json.loads((folder / "score.json").read_text())
sr = report["metrics"]["sr"]
summary = {}


def measure(name):
    path = folder / f"{name}.wav"
    proc = subprocess.run([
        "ffmpeg", "-hide_banner", "-nostats", "-threads", "1", "-filter_threads", "1",
        "-i", str(path), "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"
    ], capture_output=True, text=True, check=True)
    lufs = float(re.search(r"I:\s+([-\d.]+) LUFS", proc.stderr)[1])
    peak = float(re.search(r"Peak:\s+([-\d.]+) dBFS", proc.stderr)[1])
    data = np.fromfile(path, dtype="<f4", offset=44).reshape(-1, 2)
    assert np.isfinite(data).all()
    dc = np.abs(data.mean(axis=0, dtype=np.float64)).max()
    delta = np.abs(np.diff(data, axis=0))
    jump = delta.max()
    # Un pico aislado en el borde de un bloque indica un salto de estado.
    edge_ratio = np.sqrt(np.mean(delta[127::128] ** 2) / np.mean(delta ** 2))
    audio = data.mean(axis=1)
    rms = np.sqrt((audio ** 2).mean())
    fft = np.abs(np.fft.rfft(audio[:len(audio) // sr * sr].reshape(-1, sr))) ** 2
    psd = fft.mean(axis=0) * (2.0 / sr ** 2)
    bands = [round(float(10 * np.log10(1e-15 + psd[a:b].sum())), 2)
             for a, b in [(20, 40), (40, 120), (120, 500), (500, 2000), (2000, 8000)]]
    print(f"{name:14} {lufs:5.1f} {peak:5.1f} {dc:7.2g} {jump:6.4f} {edge_ratio:5.2f}  {bands}")
    assert dc < 0.001 and peak < -1 and 0.7 < edge_ratio < 1.3 and rms > 0.005
    if sr == 48000:
        assert jump < 0.18
    if name == "cabello":
        assert -26 <= lufs <= -22
    summary[name] = dict(lufs=lufs, peak_db=peak, dc=float(dc), jump=float(jump),
                         edge_ratio=float(edge_ratio), bands_db=bands)
    return audio


def plot(ax, samples, length, top, title):
    step = max(1, len(samples) // 1100)
    blocks = np.lib.stride_tricks.sliding_window_view(samples, length)[::step]
    bins = min(length // 2, int(top * length / sr))
    window = np.hanning(length)
    spec = np.abs(np.fft.rfft(blocks * window, axis=1)[:, :bins]) * 2 / window.sum()
    ax.imshow(20 * np.log10(1e-9 + spec.T), extent=(0, len(samples) / sr, 0, top),
              aspect="auto", origin="lower", vmin=-88, vmax=-23, cmap="magma")
    ax.set_title(title, loc="left", fontsize=10)
    ax.set_ylabel("Hz")
    ax.set_xlabel("s")


print("Toma           LUFS   dBTP  DC      salto   borde  Bandas dBFS 20/40/120/500/2k/8k Hz")
tracks = {name: measure(name) for name in report["suite"]}
# Misma semilla y posición de cámara. Al restar el ambiente quedan las
# diferencias de cada contacto, incluso el paso casi inaudible del cursor.
for take, reference in [("contacto", "vasos"), ("gestos", "cabello")]:
    levels = []
    for seconds, _, event, _ in report["suite"][take]["score"]:
        start = int(np.ceil(seconds * sr / 128)) * 128
        span = slice(start, start + sr // 10)
        diff = tracks[take][span] - tracks[reference][span]
        level = float(10 * np.log10(1e-15 + np.mean(diff ** 2)))
        assert level > -70 and (event != 0 or level < -40)
        levels.append(round(level, 2))
    summary[take]["effects_db"] = levels
assert summary["huesos"]["bands_db"][-1] > summary["cabello"]["bands_db"][-1] + 6
(folder / "metrics.json").write_text(json.dumps(summary, indent=2))
fig, axes = plt.subplots(4, 2, figsize=(15, 10), layout="constrained")
for ax, (name, title, hz) in zip(axes.flat, [
    ("cabello", "Reposo exterior", 1100), ("huesos", "Reposo interior", 1100),
    ("corazon", "S1 y S2 / 60 → 160 → 40 lpm", 280), ("microscopio", "Seis tejidos", 3500),
    ("contacto", "Diez materiales", 4200), ("capas", "Retirar y reponer", 4200),
    ("inicio", "Armado", 3200), ("recorrido", "Pulmón, abdomen, cabeza y giro", 3200)
]):
    plot(ax, tracks[name], 4096 if hz < 300 else 1024, min(hz, sr / 2), title)
fig.savefig(folder / "spectra.png", dpi=100)
