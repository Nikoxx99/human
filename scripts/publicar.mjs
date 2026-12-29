// Publica dist/ en dos pasos para que ninguna página pida un archivo que aún no llegó a su borde:
// primero los archivos nuevos junto a los de la versión en línea, con las páginas de siempre; después, las páginas nuevas.
// Las pestañas abiertas con la versión anterior siguen encontrando sus archivos.
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, unlinkSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { setTimeout as espera } from "node:timers/promises";

const SITIO = "https://human.nicodelatam.com";
const DIST = "dist";
const LISTA = "publicado.json";
const PAGINAS = [
  ["/", "index.html"], ["/es/", "es/index.html"],
  ["/female/", "female/index.html"], ["/es/femenino/", "es/femenino/index.html"],
];
const VALIDO = /^(assets|datos\/[0-9a-f]+(?:\/f)?)\/[\w.-]+$/;

const listar = (d) => existsSync(join(DIST, d))
  ? readdirSync(join(DIST, d), { recursive: true, withFileTypes: true })
    .filter((e) => e.isFile())
    .map((e) => join(e.parentPath, e.name).replaceAll("\\", "/").slice(DIST.length + 1))
  : [];
const escribir = (ruta, datos) => {
  mkdirSync(dirname(join(DIST, ruta)), { recursive: true });
  writeFileSync(join(DIST, ruta), datos);
};
const bajar = async (ruta, opcional = false) => {
  const r = await fetch(SITIO + ruta, { signal: AbortSignal.timeout(60_000) });
  if (opcional && r.status === 404) return null;
  if (!r.ok) throw new Error(`${ruta}: ${r.status}`);
  return Buffer.from(await r.arrayBuffer());
};
const desplegar = () => {
  const r = spawnSync("pnpm exec wrangler deploy", { stdio: "inherit", shell: true });
  if (r.status !== 0) throw new Error("wrangler no pudo desplegar");
};
/** Espera a que todo responda bien dos minutos seguidos: durante varios minutos, algunos nodos del borde siguen sin los archivos nuevos. */
const comprobar = async (rutas) => {
  const inicio = Date.now();
  for (let desde = inicio, n = 0; Date.now() - desde < 120_000; n++) {
    if (Date.now() - inicio > 900_000) throw new Error("los archivos nuevos no terminan de llegar al borde");
    await espera(3000);
    // la consulta distinta evita que responda la caché; las repeticiones tocan más nodos
    const r = await Promise.all(rutas.flatMap((x) => [0, 1, 2, 3].map((k) =>
      fetch(`${SITIO}/${x}?p=${inicio}.${n}.${k}`, { method: "HEAD", signal: AbortSignal.timeout(20_000) }).then((y) => y.ok, () => false))));
    const fallos = r.filter((x) => !x).length;
    if (fallos) { desde = Date.now(); console.log(`${fallos} de ${r.length} respuestas sin el archivo; sigo esperando`); }
  }
  console.log(`archivos nuevos en todo el borde tras ${Math.round((Date.now() - inicio) / 1000)} s`);
};

// lo propio de esta versión; lo conservado de una publicación anterior no se vuelve a arrastrar
const propios = existsSync(join(DIST, LISTA))
  ? JSON.parse(readFileSync(join(DIST, LISTA), "utf8"))
  : [...listar("assets"), ...listar("datos")];
escribir(LISTA, JSON.stringify(propios));

const listaPrevia = await bajar(`/${LISTA}`, true);
const previos = listaPrevia ? JSON.parse(listaPrevia) : [];
const faltan = previos.filter((x) => VALIDO.test(x) && !existsSync(join(DIST, x)));
await Promise.all(faltan.map(async (x) => escribir(x, await bajar(`/${x}`))));
console.log(`${propios.length} archivos de esta versión, ${faltan.length} conservados de la anterior`);

const nuevas = PAGINAS.map(([, f]) => readFileSync(join(DIST, f)));
const nuevos = propios.filter((x) => !previos.includes(x));
if (nuevos.length) {
  try {
    const viejas = await Promise.all(PAGINAS.map(([ruta]) => bajar(ruta, true)));
    PAGINAS.forEach(([, f], i) => viejas[i] ? escribir(f, viejas[i]) : unlinkSync(join(DIST, f)));
    desplegar();
  } finally {
    PAGINAS.forEach(([, f], i) => escribir(f, nuevas[i]));
  }
  await comprobar(nuevos);
}
desplegar();
