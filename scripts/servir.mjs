// Sirve dist/ (u otra carpeta) en local: node scripts/servir.mjs [puerto] [carpeta]
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, normalize } from "node:path";

const raiz = (process.argv[3] ? new URL(`file:///${process.argv[3].replace(/\\/g, "/")}/`) : new URL("../dist/", import.meta.url)).pathname.replace(/^\/([A-Za-z]:)/, "$1");
const tipos = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".wasm": "application/wasm", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".bin": "application/octet-stream", ".jpg": "image/jpeg", ".png": "image/png" };
const puerto = Number(process.argv[2] || 4317);

createServer(async (req, res) => {
  const ruta = normalize(decodeURIComponent(new URL(req.url, "http://x").pathname)).replace(/^([/\\]|\.\.)+/, "");
  try {
    const f = join(raiz, ruta === "" || /[/\\]$/.test(ruta) || ruta === "." ? join(ruta, "index.html") : ruta);
    const b = await readFile(f);
    res.writeHead(200, { "content-type": tipos[extname(f)] || "application/octet-stream", "cache-control": "no-store" });
    res.end(b);
  } catch {
    res.writeHead(404, { "content-type": "text/plain" });
    res.end("404");
  }
}).listen(puerto, "127.0.0.1", () => console.log(`http://127.0.0.1:${puerto}`));
