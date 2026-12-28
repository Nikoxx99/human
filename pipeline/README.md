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

Los textos en español están en `content/textos.json` y `content/nombres.json`; los de inglés, en `content/en/`.
