// Mide hitos de carga, tareas largas (>50 ms), cuadros >50 ms tras el primer dibujo, bytes transferidos y memoria JS/wasm.
(() => {
  const m = (window.__carga = {
    fcp: null,
    primerTexto: null,
    primerCuadro: null,
    primerosHuesos: null,
    cuerpoCompleto: null,
    luzCompleta: null,
    cls: 0,
    tareasLargas: [],
    cuadrosLentosTrasDibujo: [],
    maxDtTrasDibujo: 0,
    wasmMemPeak: 0,
    wasmMems: [],
    fuentes: null,
    renderer: "",
    extTimer: false,
    extPar: false,
    extMulti: false,
    brDecomp: false,
  });

  try { new DecompressionStream("brotli"); m.brDecomp = true; } catch {}

  try {
    new PerformanceObserver((l) => {
      for (const e of l.getEntries()) {
        if (e.name === "first-contentful-paint" && m.fcp === null) {
          m.fcp = +e.startTime.toFixed(1);
          if (m.primerTexto === null) m.primerTexto = m.fcp;
        }
      }
    }).observe({ type: "paint", buffered: true });
  } catch {}

  try {
    new PerformanceObserver((l) => {
      for (const e of l.getEntries()) {
        m.tareasLargas.push({ t: +e.startTime.toFixed(1), ms: +e.duration.toFixed(1) });
      }
    }).observe({ type: "longtask", buffered: true });
  } catch {}

  try {
    new PerformanceObserver((l) => {
      for (const e of l.getEntries()) {
        if (!e.hadRecentInput) m.cls += e.value;
      }
    }).observe({ type: "layout-shift", buffered: true });
  } catch {}

  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(() => { m.fuentes = +performance.now().toFixed(1); });
  }

  const trackMem = (inst) => {
    const mem = inst?.exports?.memory;
    if (mem && !m.wasmMems.includes(mem)) m.wasmMems.push(mem);
  };
  const origInst = WebAssembly.instantiate;
  WebAssembly.instantiate = async function (...args) {
    const res = await origInst.apply(this, args);
    trackMem(res?.instance || res);
    return res;
  };
  if (WebAssembly.instantiateStreaming) {
    const origStream = WebAssembly.instantiateStreaming;
    WebAssembly.instantiateStreaming = async function (...args) {
      const res = await origStream.apply(this, args);
      trackMem(res?.instance || res);
      return res;
    };
  }

  // Detecta primer cuadro visible, primeros huesos dibujados y primer uso de luz completa.
  const fullLightShaders = new WeakSet();
  const fullLightProgs = new WeakSet();
  const glp = WebGL2RenderingContext.prototype;

  const origShaderSource = glp.shaderSource;
  glp.shaderSource = function (sh, src) {
    if (typeof src === "string" && src.includes("uTejidos") && !src.includes("#define LIGERA")) {
      fullLightShaders.add(sh);
    }
    return origShaderSource.call(this, sh, src);
  };

  const origAttach = glp.attachShader;
  glp.attachShader = function (prog, sh) {
    if (fullLightShaders.has(sh)) fullLightProgs.add(prog);
    return origAttach.call(this, prog, sh);
  };

  let curFbo = null;
  const origBindFbo = glp.bindFramebuffer;
  glp.bindFramebuffer = function (target, fbo) {
    if (target === this.FRAMEBUFFER || target === this.DRAW_FRAMEBUFFER) curFbo = fbo;
    return origBindFbo.call(this, target, fbo);
  };

  const origUse = glp.useProgram;
  glp.useProgram = function (prog) {
    if (m.luzCompleta === null && prog && fullLightProgs.has(prog)) {
      m.luzCompleta = +performance.now().toFixed(1);
    }
    return origUse.call(this, prog);
  };

  let geoDrawn = false;
  const markGeo = () => {
    geoDrawn = true;
    if (m.primerosHuesos === null && m.primerCuadro !== null) {
      m.primerosHuesos = +performance.now().toFixed(1);
    }
  };

  const origDrawElements = glp.drawElements;
  glp.drawElements = function (...args) {
    markGeo();
    return origDrawElements.apply(this, args);
  };

  const origGetExt = glp.getExtension;
  glp.getExtension = function (name) {
    const ext = origGetExt.call(this, name);
    if (name === "WEBGL_multi_draw" && ext && !ext.__cargaWrapped) {
      ext.__cargaWrapped = true;
      m.extMulti = true;
      const origMD = ext.multiDrawElementsWEBGL.bind(ext);
      ext.multiDrawElementsWEBGL = function (...args) {
        markGeo();
        return origMD(...args);
      };
    }
    if (name === "KHR_parallel_shader_compile" && ext) m.extPar = true;
    if (name === "EXT_disjoint_timer_query_webgl2" && ext) m.extTimer = true;
    return ext;
  };

  const origDrawArrays = glp.drawArrays;
  glp.drawArrays = function (mode, first, count) {
    const res = origDrawArrays.call(this, mode, first, count);
    if (curFbo === null && count === 3) {
      const c = this.canvas;
      if (m.primerCuadro === null && c && c.style.opacity === "1") {
        m.primerCuadro = +performance.now().toFixed(1);
        if (geoDrawn && m.primerosHuesos === null) m.primerosHuesos = m.primerCuadro;
      } else if (m.primerosHuesos === null && m.primerCuadro !== null && geoDrawn) {
        m.primerosHuesos = +performance.now().toFixed(1);
      }
      if (!m.renderer) {
        try {
          const dbg = origGetExt.call(this, "WEBGL_debug_renderer_info");
          m.renderer = String(this.getParameter(dbg ? dbg.UNMASKED_RENDERER_WEBGL : this.RENDERER));
          m.extTimer = !!origGetExt.call(this, "EXT_disjoint_timer_query_webgl2");
        } catch {}
      }
    }
    return res;
  };

  let prevT = null;
  const tick = (now) => {
    let wm = 0;
    for (const mem of m.wasmMems) wm += mem.buffer.byteLength;
    if (wm > m.wasmMemPeak) m.wasmMemPeak = wm;
    if (m.cuerpoCompleto === null && document.querySelector(".carga.lista")) {
      m.cuerpoCompleto = +now.toFixed(1);
    }
    if (m.primerCuadro !== null && prevT !== null && m.cuerpoCompleto === null) {
      const dt = now - prevT;
      if (dt > m.maxDtTrasDibujo) m.maxDtTrasDibujo = +dt.toFixed(1);
      if (dt > 50) m.cuadrosLentosTrasDibujo.push({ t: +now.toFixed(1), ms: +dt.toFixed(1) });
    }
    prevT = now;
    if (m.cuerpoCompleto === null || m.luzCompleta === null) requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);

  window.__cargaEsperar = (maxMs = 35000) =>
    new Promise((ok) => {
      const t0 = performance.now();
      const check = () => {
        if (m.cuerpoCompleto === null && document.querySelector(".carga.lista")) {
          m.cuerpoCompleto = +performance.now().toFixed(1);
        }
        const listo = m.cuerpoCompleto !== null && m.luzCompleta !== null;
        if (listo || performance.now() - t0 > maxMs) {
          setTimeout(() => ok(window.__cargaResumen()), 150);
        } else {
          setTimeout(check, 100);
        }
      };
      check();
    });

  window.__cargaResumen = () => {
    const nav = performance.getEntriesByType("navigation")[0];
    const res = performance.getEntriesByType("resource");
    let totalBytes = nav ? (nav.transferSize || nav.encodedBodySize || 0) : 0;
    let datosBytes = 0, wasmBytes = 0, jsBytes = 0, cssBytes = 0, fuentesBytes = 0;
    const archivos = [];
    for (const r of res) {
      const sz = r.encodedBodySize || r.transferSize || 0;
      totalBytes += sz;
      const u = new URL(r.name);
      const p = u.pathname;
      if (p.startsWith("/datos/")) datosBytes += sz;
      else if (p.endsWith(".wasm")) wasmBytes += sz;
      else if (p.endsWith(".js")) jsBytes += sz;
      else if (p.endsWith(".css")) cssBytes += sz;
      else if (p.startsWith("/fuentes/")) fuentesBytes += sz;
      archivos.push({ p, sz, ini: +r.startTime.toFixed(0), fin: +r.responseEnd.toFixed(0) });
    }
    let wasmBytesMem = 0;
    for (const mem of m.wasmMems) wasmBytesMem += mem.buffer.byteLength;
    const jsMem = performance.memory
      ? { usedMB: +(performance.memory.usedJSHeapSize / 1048576).toFixed(2), totalMB: +(performance.memory.totalJSHeapSize / 1048576).toFixed(2) }
      : null;
    const ltTrasDibujo = m.primerCuadro === null ? [] : m.tareasLargas.filter((x) => x.t >= m.primerCuadro);
    return JSON.stringify({
      primerTexto: m.primerTexto,
      fuentes: m.fuentes,
      primerCuadro: m.primerCuadro,
      primerosHuesos: m.primerosHuesos,
      cuerpoCompleto: m.cuerpoCompleto,
      luzCompleta: m.luzCompleta,
      cls: +m.cls.toFixed(4),
      tareasLargasN: m.tareasLargas.length,
      tareasLargasMax: m.tareasLargas.reduce((a, b) => Math.max(a, b.ms), 0),
      tareasLargas: m.tareasLargas,
      tareasLargasTrasDibujoN: ltTrasDibujo.length,
      cuadrosLentosTrasDibujoN: m.cuadrosLentosTrasDibujo.length,
      maxDtTrasDibujo: m.maxDtTrasDibujo,
      cuadrosLentosTrasDibujo: m.cuadrosLentosTrasDibujo,
      bytesTotal: totalBytes,
      bytesDatos: datosBytes,
      bytesWasm: wasmBytes,
      bytesJs: jsBytes,
      bytesCss: cssBytes,
      bytesFuentes: fuentesBytes,
      wasmMemMB: +(wasmBytesMem / 1048576).toFixed(2),
      wasmMemPeakMB: +(m.wasmMemPeak / 1048576).toFixed(2),
      jsMem,
      renderer: m.renderer,
      extTimer: m.extTimer,
      extPar: m.extPar,
      extMulti: m.extMulti,
      brDecomp: m.brDecomp,
    });
  };
})();
