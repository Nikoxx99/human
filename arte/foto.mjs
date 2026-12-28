// node arte/foto.mjs <html> <ancho> <alto> <salida.png>: fotografía una página local del repo
import { spawnSync } from "node:child_process"; import { resolve } from "node:path"; import { pathToFileURL } from "node:url";
const [h, w, a, o] = process.argv.slice(2); const [f, q] = h.split("?");
const r = spawnSync("C:/Program Files/Google/Chrome/Application/chrome.exe", ["--headless=new", "--allow-file-access-from-files", "--hide-scrollbars", "--force-device-scale-factor=1", `--window-size=${w},${a}`, "--virtual-time-budget=9000", `--screenshot=${resolve(o)}`, pathToFileURL(resolve(f)).href + (q ? "?" + q : "")], { encoding: "utf8" });
if (r.status) { console.error(r.stderr); process.exit(1); }
