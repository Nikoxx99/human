#!/bin/bash
# Mide saltos de luz entre cuadros en la primera carga, el armado y tres cambios de capa.
# URL_=http://127.0.0.1:4317/ bash scripts/ver/parpadeo.sh   (parpadeo medio < 0.2 y máximo < 0.6 fuera del armado)
export INY=scripts/ver/parpadeo.js; K='const c=t=>[...document.querySelectorAll("button")].find(b=>b.textContent.trim()===t).click();'
timeout 75 node scripts/ver/captura.mjs 1600 900 1 espera:700 "ev:window.__graba(9000)" "texto:explore the body" "ev:window.__graba(8500)" espera:2500 "ev:(()=>{$K c('muscles');return window.__graba(1800)})()" espera:2500 "ev:(()=>{$K c('bones');return window.__graba(1800)})()" espera:2500 "ev:(()=>{$K c('skin');return window.__graba(1800)})()" > work/parpadeo.txt
node -e 'const n=["carga","armado","músculos","huesos","piel"];let i=0;for(const l of require("fs").readFileSync("work/parpadeo.txt","utf8").split("\n")){if(!l.startsWith("=> {")){if(l.trim())console.log(l.slice(0,300));continue}const d=JSON.parse(l.slice(3));console.log((n[i++]||"").padEnd(9),"parpadeo",d.parpadeo,"máx",d.max,"ms",d.ms,"p95",d.p95,"cuadros",d.cuadros)}'
