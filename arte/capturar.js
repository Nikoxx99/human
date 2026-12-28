// Se inyecta antes de cargar la página: con ?mascara la pasada final pinta la silueta del cuerpo; sin ella, el cuerpo sobre negro puro.
(() => {
  const o = WebGL2RenderingContext.prototype.shaderSource, m = location.search.includes("mascara");
  WebGL2RenderingContext.prototype.shaderSource = function (s, t) {
    if (t.includes("uTinta") && t.includes("bayer")) t = t.replace(/o = vec4\(c, 1\.0\);\s*}\s*$/, (m ? "o = vec4(vec3(c4.a), 1.0);" : "o = vec4(agx(textureLod(uAct, w, 0.0).rgb * uFx.w) * 1.0, 1.0);") + " }");
    return o.call(this, s, t);
  };
  const q = window.matchMedia.bind(window); window.matchMedia = (x) => (x.includes("reduced-motion") ? { matches: true, media: x, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} } : q(x));
  addEventListener("DOMContentLoaded", () => { const e = document.createElement("style"); e.textContent = ".portada,.esquina{display:none!important}"; document.head.append(e); });
})();
