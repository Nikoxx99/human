# Histología tridimensional

Desde la raíz del repositorio, con Python y NumPy, se regeneran las seis piezas en procesos independientes. El último comando requiere además `bpy` con Cycles.

```sh
python pipeline/micro/build.py
python pipeline/micro/build.py musculo
python pipeline/micro/validate.py
python pipeline/micro/render.py 560 8
```

Los nombres son `musculo`, `hueso`, `piel`, `nervio`, `arteria` y `alveolo`. Tanto el validador como el renderizador admiten una lista de nombres al final. Los dos números del renderizador indican el lado de cada vista en píxeles y las muestras de Cycles.

## Integración

Cada nombre identifica tres archivos en `work/micro/`. El JSON conserva las partes en orden de selección. El NPZ incluye las posiciones `v`, los triángulos `f`, el índice de parte por cara `part` desde cero, las tangentes `t` y el albedo `col` en sRGB. Las tangentes nulas identifican zonas sin dirección de fibra. La cámara frontal mira desde −Y y la altura corresponde a Z. Para el sombreado suave se acumulan normales de caras incidentes en cada vértice. Las piezas conservan sus vértices por separado en las superficies de corte.

El PNG reúne la vista frontal, la oblicua, la posterior y el detalle. La luz, el relieve fino del material de inspección y el fondo pertenecen al render de Cycles. El albedo conserva únicamente el color del tejido.

`escala_um` expresa el tamaño de referencia del espécimen en micrómetros. Las preparaciones combinan aumentos locales. En especial, las últimas etapas del músculo y del nervio, las células dentro de los vasos y los espesores de algunas membranas se amplían para distinguirlos. Una regla lineal aplicada sobre estos detalles daría medidas erróneas.

## Referencias anatómicas

Se usaron las preparaciones y descripciones de Histology Guide para contrastar la disposición de las estructuras.

- [Bandas del músculo esquelético](https://www.histologyguide.com/slideview/MH-055ahr-skeletal-muscle/04-slide-1.html)
- [Hueso compacto y osteonas](https://www.histologyguide.com/slideview/MH-044-ground-bone/05-slide-1.html)
- [Piel y anexos](https://histologyguide.com/EM-atlas/11-skin.html)
- [Nervio periférico](https://www.histologyguide.com/slideview/MH-052-peripheral-nerve/06-slide-1.html)
- [Pared de una arteria muscular](https://www.histologyguide.com/slideview/MH-024-025-026-mesentery/09-slide-1.html)
- [Pulmón y tabiques alveolares](https://www.histologyguide.com/slideview/MH-138-lung/17-slide-1.html)
