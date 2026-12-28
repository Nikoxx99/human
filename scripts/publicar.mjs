// Publica dist/ en dos pasos para que ninguna página pida un archivo que aún no llegó a su borde:
// primero los archivos nuevos junto a los de la versión en línea, con las páginas de siempre; después, las páginas nuevas.
// Las pestañas abiertas con la versión anterior siguen encontrando sus archivos.
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { setTimeout as espera } from "node:timers/promises";

const SITIO = "https://human.nicodelatam.com";
const DIST = "dist";
const LISTA = "publicado.json";
const PAGINAS = [["/", "index.html"], ["/es/", "es/index.html"]];
const VALIDO = /^(assets|datos\/[0-9a-f]+)\/[\w.-]+$/;

const listar = (d) => existsSync(join(DIST, d))
  ? readdirSync(join(DIST, d), { recursive: true, withFileTypes: true })
    .filter((e) => e.isFile())
    .map((e) => join(e.parentPath, e.name).replaceAll("\\", "/").slice(DIST.length + 1))
  : [];
const escribir = (ruta, datos) => {
  mkdirSync(dirname(join(DIST, ruta)), { recursive: true });
  writeFileSync(join(DIST, ruta), datos);
};
const bajar = async (ruta) => {
  const r = await fetch(SITIO + ruta, { signal: AbortSignal.timeout(60_000) });
  if (!r.ok) throw new Error(`${ruta}: ${r.status}`);
  return Buffer.from(await r.arrayBuffer());
};
const desplegar = () => {
  const r = spawnSync("pnpm exec wrangler deploy", { stdio: "inherit", shell: true });
  if (r.status !== 0) throw new Error("wrangler no pudo desplegar");
};
/** Espera a que todo responda bien tres rondas seguidas. */
const comprobar = async (rutas) => {
  for (let bien = 0, vuelta = 0; bien < 3; vuelta++) {
    if (vuelta > 40) throw new Error("los archivos nuevos no terminan de llegar al borde");
    await espera(3000);
    const r = await Promise.all(rutas.map((x) =>
      fetch(`${SITIO}/${x}`, { method: "HEAD", signal: AbortSignal.timeout(20_000) }).then((y) => y.ok, () => false)));
    bien = r.every(Boolean) ? bien + 1 : 0;
  }
};

// lo propio de esta versión; lo conservado de una publicación anterior no se vuelve a arrastrar
const propios = existsSync(join(DIST, LISTA))
  ? JSON.parse(readFileSync(join(DIST, LISTA), "utf8"))
  : [...listar("assets"), ...listar("datos")];
escribir(LISTA, JSON.stringify(propios));

const previos = await bajar(`/${LISTA}`).then((b) => JSON.parse(b), (e) => {
  if (String(e.message).endsWith("404")) return [];
  throw e;
});
const faltan = previos.filter((x) => VALIDO.test(x) && !existsSync(join(DIST, x)));
await Promise.all(faltan.map(async (x) => escribir(x, await bajar(`/${x}`))));
console.log(`${propios.length} archivos de esta versión, ${faltan.length} conservados de la anterior`);

const nuevas = PAGINAS.map(([, f]) => readFileSync(join(DIST, f)));
const nuevos = propios.filter((x) => !previos.includes(x));
if (nuevos.length) {
  try {
    const viejas = await Promise.all(PAGINAS.map(([ruta]) => bajar(ruta)));
    PAGINAS.forEach(([, f], i) => escribir(f, viejas[i]));
    desplegar();
  } finally {
    PAGINAS.forEach(([, f], i) => escribir(f, nuevas[i]));
  }
  await comprobar(nuevos);
}
desplegar();
