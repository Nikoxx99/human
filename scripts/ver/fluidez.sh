#!/bin/bash
# Milisegundos por cuadro al girar el cuerpo a 1600×900. Repetir y alternar versiones: el primero siempre sale peor.
A='ev:(()=>{window.__d=[];let p=performance.now();const f=t=>{window.__d.push(t-p);p=t;requestAnimationFrame(f)};requestAnimationFrame(f);return 1})()'
B='ev:(()=>{const d=window.__d.slice(5).sort((a,b)=>a-b);return "media "+(d.reduce((a,b)=>a+b)/d.length).toFixed(1)+" p95 "+d[Math.floor(d.length*.95)].toFixed(1)+" n "+d.length})()'
timeout 60 node scripts/ver/captura.mjs 1600 900 1 espera:9000 "texto:explore the body" espera:10000 "$A" gira:800,400,260,3 "$B" suelta:900,400
