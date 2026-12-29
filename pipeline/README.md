# De los atlas al modelo

Los resultados viven en `assets/datos/` y se versionan: solo hace falta repetir esto para cambiar la geometría o los textos. Python 3.12 en Linux o WSL con `numpy`, `scipy`, `open3d` y `meshoptimizer`; `bpy` 4 para la extracción y para revisar las muestras.

Los archivos intermedios quedan en la carpeta `D` de `build/seleccion.py`; `work/` guarda pruebas y no se versiona.

| Paso | Qué hace |
|---|---|
| `extract.py Startup.blend za.npz za.json` | saca cada estructura del .blend de Z-Anatomy con sus modificadores |
| `build/geom.py` | subdivide, orienta las fibras, calcula normales y dos niveles de detalle |
| `build/piel_final.py` | une la piel, le da relieve, color por zona, prenda y ojos |
| `build/pelo.py` | guías de cabello, cejas, pestañas y vello |
| `build/piel_piezas.py` | reparte la piel por regiones y levanta las uñas |
| `build/rinon_leer.py`, `build/rinon_alinear.py` | trae los riñones de BodyParts3D 4.0 y los alinea por las vértebras |
| `build/pack.py` | oclusión por vértice, orden de piezas, puntos señalados y archivos binarios |
| `micro/build.py`, `build/micro.py` | modela las seis muestras y las empaqueta |
| `indice.py` | nombres, textos, conjuntos y búsqueda en inglés y español |
| `content/validar.py` | revisa que ningún texto falte ni quede sin traducir |
| `fuentes/openmono.py` | recorta las fuentes y completa los acentos de la condensada |

## Cuerpo femenino

Deforma el atlas ya terminado con un solo campo suave, igual para huesos, músculos, vasos, nervios y piel, y añade lo que cambia. Conserva la estatura y el lugar de ojos y boca, que los sombreadores dan por fijos. Los intermedios van a `~/human-geo/f/`; desde `piel_f.py` los pasos corren con `HUMAN_CUERPO=f`, `HUMAN_D=~/human-geo/f/d/` y `PYTHONPATH=build:femenino`, y esa carpeta necesita `za.npz` y `za.json`.

Fuentes: de MakeHuman, `base.obj`, `rigs/default.*` y los objetivos `macrodetails` de cuerpos adultos, en `f/mh/`; del Human Reference Atlas, `3d-vh-f-mammary-gland-l.glb`, en `f/hra/`.

| Paso | Qué hace |
|---|---|
| `femenino/molde.py` | compara los cuerpos de MakeHuman y los lleva a la postura del atlas |
| `femenino/campo.py` | ajusta el campo: controles en piel, huesos largos, pelvis y rostro |
| `femenino/cuerpo.py` | aplica el campo a cada pieza y retira las masculinas (unos 4 minutos) |
| `femenino/organos.py` | acomoda vejiga e intestino y añade útero, anexos, vagina, mama, ligamentos y vasos |
| `femenino/piel_f.py` | deforma la piel, añade la mama y ablanda el relieve muscular |
| `build/piel_piezas.py`, `build/pelo.py` | los mismos de arriba, con el top de `prenda.py` y el recogido de `peinado.py` |
| `build/pack.py`, `indice.py f` | archivos en `assets/datos/f/` |

Las fichas propias están en `content/femenino.json`. El cabello empieza en el número 3200 en los dos cuerpos.

Los textos en español están en `content/textos.json` y `content/nombres.json`; los de inglés, en `content/en/`.
