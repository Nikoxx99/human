#!/bin/bash
# Mide la carga de la portada sin límite de red y con RED=40 Mb/s (o el valor que se pase en RED).
# Uso: URL_=http://127.0.0.1:4351/ bash scripts/ver/carga.sh
#      URL_=http://127.0.0.1:4351/ RED=40 bash scripts/ver/carga.sh
set -euo pipefail
export INY=scripts/ver/carga.js

correr() {
  local etiq="$1" red="$2"
  local sal="work/carga-${etiq}.txt"
  if [ -n "$red" ]; then
    RED="$red" timeout 55 node scripts/ver/captura.mjs 1600 900 1 "ev:window.__cargaEsperar(35000)" > "$sal"
  else
    RED="" timeout 55 node scripts/ver/captura.mjs 1600 900 1 "ev:window.__cargaEsperar(25000)" > "$sal"
  fi
  node -e '
    const fs = require("fs");
    const lines = fs.readFileSync(process.argv[1], "utf8").split("\n");
    const l = lines.find((x) => x.startsWith("=> {"));
    if (!l) { console.log(process.argv[2], "SIN DATOS", lines.join(" | ")); process.exit(1); }
    const d = JSON.parse(l.slice(3));
    const mb = (b) => (b / 1048576).toFixed(2) + " MB";
    const kb = (b) => (b / 1024).toFixed(1) + " KB";
    console.log("===", process.argv[2], "===");
    console.log(`texto=${d.primerTexto}ms  fuentes=${d.fuentes}ms  cuadro=${d.primerCuadro}ms  huesos=${d.primerosHuesos}ms  cuerpo=${d.cuerpoCompleto}ms  luz=${d.luzCompleta}ms  cls=${d.cls}`);
    console.log(`tareas>50ms=${d.tareasLargasN} (max ${d.tareasLargasMax}ms, trasDibujo=${d.tareasLargasTrasDibujoN})  cuadros>50msTrasDibujo=${d.cuadrosLentosTrasDibujoN} (maxDt=${d.maxDtTrasDibujo}ms)`);
    console.log(`bytes: total=${mb(d.bytesTotal)} datos=${mb(d.bytesDatos)} wasm=${kb(d.bytesWasm)} js=${kb(d.bytesJs)} css=${kb(d.bytesCss)} fuentes=${kb(d.bytesFuentes)}`);
    console.log(`mem: wasm=${d.wasmMemMB}MB (pico=${d.wasmMemPeakMB}MB) js=${d.jsMem ? d.jsMem.usedMB + "/" + d.jsMem.totalMB + "MB" : "n/a"}`);
    if (d.tareasLargas.length) console.log("longtasks:", d.tareasLargas.map((x) => `${x.t}ms:${x.ms}ms`).join(" "));
    if (d.cuadrosLentosTrasDibujo.length) console.log("slowFrames:", d.cuadrosLentosTrasDibujo.map((x) => `${x.t}ms:${x.ms}ms`).join(" "));
    if (process.argv[2] === "local" || process.argv[3] === "1") {
      console.log(`gpu=${d.renderer} timer=${d.extTimer} par=${d.extPar} multi=${d.extMulti} brDecomp=${d.brDecomp}`);
    }
  ' "$sal" "$etiq" "${SHOW_GPU:-0}"
}

if [ -n "${RED:-}" ]; then
  SHOW_GPU=1 correr "red${RED}" "$RED"
else
  correr "local" ""
  correr "red40" "40"
fi
