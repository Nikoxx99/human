# human

Atlas interactivo del cuerpo humano en `human.nicodelatam.com`, para mostrar lo que se puede hacer con Blood en la web. Estado, cámara, render, interfaz, sonido, generador del sitio y worker son Blood compilado a wasm sobre `vendor/blood-web`, con WebGL2 y AudioWorklet. El JS es solo el del framework, ampliado aquí.

## Piezas

- `app/` isla principal: `estado` (datos), `accion` (entrada y pasos), `main` (mensajes), `camara`, `cuadro` (render), `vista` (interfaz), `malla` (decodificador). `app/glsl.blood` se genera desde `app/glsl/` con `scripts/glsl.py`; no se edita.
- `audio/` sintetizador. `borde/` worker de Cloudflare. `sitio/` generador, estilos y archivos públicos. `arte/` tarjeta para compartir e icono. La tarjeta parte de dos capturas de la portada a 1600×900 y densidad 2, con `arte/capturar.js` inyectado: `work/cap/og_cuerpo.png` y, con `?mascara`, `work/cap/og_mascara.png`; luego `node arte/foto.mjs arte/card.html 1200 630 sitio/public/card.png`. La femenina usa `og_cuerpo_f.png` y `og_mascara_f.png`, tomadas en `/female/`, y `arte/card.html?c=f`.
- `pipeline/` convierte los atlas en `assets/datos/` en formato binario `HUM3` (índices con caché de aristas/vértices, predicción de paralelogramo y planos omitidos) y `HUMQ` (curvas de pelo de 2º orden), comprimidos con `pigz -11`; `build/repack.py` reempaqueta y verifica bit a bit; los pasos están en `pipeline/README.md`. El cuerpo femenino sale de deformar el masculino (`pipeline/femenino/`): un cambio de geometría en el atlas base obliga a repetir esos pasos. Se corre a mano y los resultados se versionan.
- `vendor/blood-web` parte del commit c5a0403 con nuestras ampliaciones de WebGL2, audio y `hreflang`.

## Comandos

- `bash scripts/build.sh` genera `dist/` (en Windows compila en WSL). `node scripts/servir.mjs [puerto] [carpeta]` lo sirve. Con `BLOOD_WS=nombre` compila aparte, en `dist-nombre/`.
- `bash scripts/blood.sh run "test audio"` o `run "test app"` corren las pruebas; `run "check app"` revisa tipos. Blood 0.0.23.
- `scripts/ver/`: `captura.mjs` maneja la página y toma fotos, `carga.sh` mide hitos de carga, tareas largas, bytes y memoria (con `RED=40` y sin límite), `parpadeo.sh` mide saltos de luz entre cuadros y `fluidez.sh` los milisegundos por cuadro; `oir.mjs` mide y guarda el sonido sin navegador. Se corren de a uno: comparten la gráfica.
- Las visitas se miden con Pulso, en https://pulso.nicodelatam.com/panel/. Su dirección está permitida en la política de `borde/main.blood`.
- `pnpm run publicar` despliega `dist/` en Cloudflare Workers (dominio propio en `wrangler.jsonc`). Se publica después de fusionar en `main`. Va en dos pasos y espera a que los archivos nuevos respondan bien dos minutos seguidos, porque Cloudflare tarda varios en repartirlos; el cargador reintenta los que aún falten. Va en dos pasos (`scripts/publicar.mjs`): primero los archivos, con los de la versión en línea todavía presentes, y luego las páginas. Todo lo que se guarda para siempre lleva la versión en la ruta: `/assets/*` y `/datos/<versión>/*`.

## Reglas

- El modelo es CC BY-SA 4.0 (Z-Anatomy, a su vez de BodyParts3D). El repo es público y conserva la atribución. No se usan el riñón ni el oído interno de Z-Anatomy: provienen de modelos no comerciales.
- La mama viene del Human Reference Atlas (CC BY 4.0) y las proporciones femeninas de MakeHuman (CC0); el crédito va en la app y en el README. Los dos cuerpos llevan prenda y el tratamiento es clínico.
- Los números de pieza llegan hasta 3199: el pelo empieza en 3200 (`ID_PELO`, `pelo_v.glsl`, `luz_f.glsl`, `indice.py`) y las muestras en 4000.
- La app está en inglés (por defecto, `/`) y español (`/es/`). Todo texto pasa por `s.t("en", "es")` y los del modelo por los dos índices; nombres según Terminologia Anatomica 2.
- El cuerpo masculino usa `/` y `/es/` con `assets/datos/`; el femenino, `/female/` y `/es/femenino/` con `assets/datos/f/`. Ambos comparten las muestras `micro_*` de la carpeta principal.
- Estética del sitio de Blood: fondo `#0a0a0a`, rojo `#dc1f3a`, OpenMono en minúscula para controles, condensada en mayúscula para títulos, Anton solo para HUMAN, sellos de tinta para lo activo, placas planas sin radios. El rojo es de la interfaz; la luz del cuerpo es neutra.
- En los shaders, nada de `flat` en variables entre etapas: en ANGLE sobre D3D11 multiplica por diez el costo del vértice. Los ids viajan en `float`.
- Las tangentes llegan con 8 bits: un patrón periódico a lo largo de la fibra (`sin(dot(p, T) * f)`) produce moiré. Usa ruido estirado.
- La luz tiene dos programas del mismo archivo: `luz_ligera_f` (con `#define LIGERA`) dibuja mientras compila `luz_f`. Los parámetros de cada tejido están en `app/tejidos.blood` y llegan como textura; no se escriben en el shader porque duplican el tiempo de compilación.
- La luz del cielo se muestrea con una dirección por cuadro: solo entra en reposo y poco a poco (`reposo`). Nada que dependa de una muestra por cuadro puede pesar mientras algo se mueve o cambia de forma, porque parpadea.
- Todo lo que vive en la GPU se puede perder: lo que se suba nuevo debe volver a pedirse en `recuperar` y olvidarse en `soltar_gpu`.
- El sonido es un fondo muy discreto (cerca de -28 LUFS, picos bajo -14 dBFS): acorde pentatónico de re, latido y respiración suaves. Los efectos son notas de ese acorde con ataque de 14 ms o más. Nada de ruido en ráfagas ni golpes por debajo de 90 Hz: en un parlante pequeño suenan a audio dañado.
- `blood-audio.js` amplía el colchón de salida cuando el navegador pierde audio (`STEPS`) y, si ni así alcanza, apaga el sonido con un fundido y avisa con `q`. Nada se corta en seco: todo arranque, pausa o cierre lleva fundido.
- `separa` (Blood) y `separacion` (GLSL) son la misma función y se cambian juntas.
- El rendimiento se mide en una gráfica integrada: 60 cuadros por segundo en movimiento a 1600×900.
