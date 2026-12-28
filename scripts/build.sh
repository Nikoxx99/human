#!/bin/bash
# Genera dist/: wasm, puentes de JavaScript y página. Requiere Blood 0.0.23 (en Windows, dentro de WSL).
set -euo pipefail
cd "$(dirname "$0")/.."
PY="$(command -v python3 || command -v python)"; "$PY" scripts/glsl.py >/dev/null
mkdir -p target/js
for f in blood-dom blood-gpu blood-audio blood-worklet blood-worker; do
  pnpm exec esbuild "vendor/blood-web/js/$f.js" --minify --format=esm --log-level=warning --outfile="target/js/$f.js" &
done
bash scripts/blood.sh wasm hum_audio.root:audio hum_app.root:app hum_borde.root:borde
wait
V="$(cat assets/datos/*.bin target/audio.wasm target/js/blood-worklet.js | sha256sum | cut -c1-10)"
bash scripts/blood.sh sitio "$V"
