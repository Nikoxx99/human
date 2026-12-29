#!/bin/bash
# Genera dist/ (con BLOOD_WS=nombre, dist-nombre/): wasm, puentes de JavaScript y página. Requiere Blood 0.0.23 (en Windows, dentro de WSL).
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ! -f assets/datos/f/huesos.gz.bin ]]; then
  echo "Faltan los datos del cuerpo femenino en assets/datos/f/" >&2
  exit 1
fi
PY="$(command -v python3 || command -v python)"; "$PY" scripts/glsl.py >/dev/null
T="target${BLOOD_WS:+-$BLOOD_WS}"; mkdir -p "$T/js"
for f in blood-dom blood-gpu blood-audio blood-worklet blood-worker; do
  pnpm exec esbuild "vendor/blood-web/js/$f.js" --minify --format=esm --log-level=warning --outfile="$T/js/$f.js" &
done
bash scripts/blood.sh wasm hum_audio.root:audio hum_app.root:app hum_borde.root:borde
wait
V="$(cat assets/datos/*.bin assets/datos/f/*.bin "$T/audio.wasm" "$T/js/blood-worklet.js" | sha256sum | cut -c1-10)"
bash scripts/blood.sh sitio "$V"
