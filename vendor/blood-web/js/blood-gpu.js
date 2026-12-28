// blood-gpu.js — dependency-free BWGL v1 WebGL2 command-buffer runner.
// Mirrors pkg/web/gpu.blood byte-for-byte. Registers window.__bw_caps.gpu.

const MAGIC = 0x4c475742; // "BWGL" LE
const OP_RESIZE = 1;
const OP_CREATE_PROGRAM = 2;
const OP_CREATE_FRAG_PROGRAM = 3;
const OP_USE_PROGRAM = 4;
const OP_CREATE_BUFFER = 5;
const OP_UPDATE_BUFFER = 6;
const OP_CREATE_TEXTURE_RGBA = 7;
const OP_UPDATE_TEXTURE_RGBA = 8;
const OP_CREATE_FBO = 9;
const OP_BIND_FBO = 10;
const OP_VIEWPORT = 11;
const OP_CLEAR = 12;
const OP_SET_BLEND = 13;
const OP_UNIFORM_1F = 14;
const OP_UNIFORM_2F = 15;
const OP_UNIFORM_3F = 16;
const OP_UNIFORM_4F = 17;
const OP_UNIFORM_1I = 18;
const OP_UNIFORM_MAT4 = 19;
const OP_BIND_TEXTURE = 20;
const OP_BIND_ATTRIB = 21;
const OP_DRAW_ARRAYS = 22;
const OP_DRAW_FULLSCREEN = 23;
const OP_DELETE_PROGRAM = 24;
const OP_DELETE_BUFFER = 25;
const OP_DELETE_TEXTURE = 26;
const OP_UNIFORM_1FV = 27;
const OP_UNIFORM_4FV = 28;
const OP_BIND_ATTRIB_INSTANCED = 29;
const OP_DRAW_ARRAYS_INSTANCED = 30;
const OP_CREATE_TEXTURE_3D_R8 = 31;
const OP_BIND_TEXTURE_3D = 32;

const BLEND_NONE = 0;
const BLEND_ALPHA = 1;
const BLEND_ADD = 2;
const BLEND_PREMUL = 3;
const BLEND_MAX = 4;

// 3D extension: depth, index buffers, multiple targets, typed attributes, async reads.
const OP_TEX = 40;
const OP_FBO = 41;
const OP_CLEAR_ALL = 42;
const OP_CLEAR_UI = 43;
const OP_STATE = 44;
const OP_VAO = 45;
const OP_INDEX_BUFFER = 46;
const OP_DRAW_ELEMENTS = 47;
const OP_MIPMAP = 48;
const OP_READ_PIXEL = 49;
const OP_DRAW_VAO = 50;
const OP_UPDATE_TEX = 51;
const OP_INFO = 52;
const OP_PROGRAMS_READY = 53;
const OP_RENDER_SIZE = 54;
const OP_UNIFORM_1IV = 55;
const OP_BUFFER_ALLOC = 56;
const OP_INDEX_UPDATE = 57;
const OP_TEX_3D = 58; // cubic RGBA8 volume: id, n, bytes

const MODES = [0x0004, 0x0005, 0x0000, 0x0001]; // TRIANGLES, TRIANGLE_STRIP, POINTS, LINES

const FULLSCREEN_VERT = `#version 300 es
out vec2 v_uv;
void main() {
  vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
  v_uv = p;
  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}`;

const td = new TextDecoder("utf-8");
const CONTEXT_OPTS = { antialias: false, depth: false, premultipliedAlpha: true, powerPreference: "high-performance" };
const states = new WeakMap();
const tmpMat4 = new Float32Array(16);
const tmpUi4 = new Uint32Array(4);
let tmpCounts = new Int32Array(64);
let tmpOffs = new Int32Array(64);
function ensureMultiScratch(n) {
  if (n > tmpCounts.length) {
    let cap = tmpCounts.length;
    while (cap < n) cap *= 2;
    tmpCounts = new Int32Array(cap);
    tmpOffs = new Int32Array(cap);
  }
}

function createGpuState(canvas, gl, onContextEvent) {
  const st = {
    vaos: new Map(),
    reads: [],
    ext: {},
    canvas,
    gl,
    onContextEvent,
    programs: new Map(),
    vertShaders: new Map(),
    buffers: new Map(),
    textures: new Map(),
    textures3d: new Map(),
    fbos: new Map(),
    currentProgram: null,
    currentFbo: 0,
    emptyVAO: null,
    curBlend: -1,
    curState: -1,
  };
  resetObjects(st);
  canvas.addEventListener("webglcontextlost", (e) => {
    e.preventDefault();
    st.programs.clear();
    st.vertShaders.clear();
    st.buffers.clear();
    st.textures.clear();
    st.textures3d.clear();
    st.fbos.clear();
    st.vaos.clear();
    st.reads = [];
    st.currentProgram = null;
    st.currentFbo = 0;
    st.emptyVAO = null;
    st.curBlend = -1;
    st.curState = -1;
    st.onContextEvent?.(true);
  });
  canvas.addEventListener("webglcontextrestored", () => {
    const next = canvas.getContext("webgl2", CONTEXT_OPTS) || st.gl;
    st.gl = next;
    resetObjects(st);
    st.onContextEvent?.(false);
  });
  return st;
}

function resetObjects(st) {
  st.programs.clear();
  st.vertShaders.clear();
  st.buffers.clear();
  st.textures.clear();
  st.textures3d.clear();
  st.fbos.clear();
  st.currentProgram = null;
  st.currentFbo = 0;
  st.curBlend = -1;
  st.curState = -1;
  st.vaos.clear();
  st.reads = [];
  if (st.gl) {
    st.ext = {
      cbf: st.gl.getExtension("EXT_color_buffer_float") || st.gl.getExtension("EXT_color_buffer_half_float"),
      fl: st.gl.getExtension("OES_texture_float_linear"),
      aniso: st.gl.getExtension("EXT_texture_filter_anisotropic"),
      multi: st.gl.getExtension("WEBGL_multi_draw"),
      par: st.gl.getExtension("KHR_parallel_shader_compile"),
    };
  }
  st.emptyVAO = st.gl ? st.gl.createVertexArray() : null;
}

function compileShader(gl, type, src) {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  return sh;
}

// Links without asking for the status, so the driver compiles every program in parallel.
// Vertex shaders are cached by source string so shared vertex stages compile once.
// `checkProgram` reads link status the first time the program is used.
function linkProgram(st, gl, vertSrc, fragSrc) {
  let vs = st.vertShaders.get(vertSrc);
  if (!vs) {
    vs = compileShader(gl, gl.VERTEX_SHADER, vertSrc);
    st.vertShaders.set(vertSrc, vs);
  }
  const fs = compileShader(gl, gl.FRAGMENT_SHADER, fragSrc);
  const prog = gl.createProgram();
  gl.attachShader(prog, vs);
  gl.attachShader(prog, fs);
  gl.linkProgram(prog);
  return { prog, vs, fs };
}

function checkProgram(gl, entry) {
  if (entry.checked) return entry.ok;
  entry.checked = true;
  entry.ok = !!gl.getProgramParameter(entry.prog, gl.LINK_STATUS);
  if (!entry.ok) {
    for (const sh of [entry.vs, entry.fs]) {
      const log = gl.getShaderInfoLog(sh);
      if (log) console.error("blood-gpu: shader compile failed:\n" + log);
    }
    console.error("blood-gpu: program " + entry.id + " link failed:\n" + (gl.getProgramInfoLog(entry.prog) || ""));
  }
  gl.deleteShader(entry.fs);
  return entry.ok;
}

// [internalFormat, format, type, filterable]
function texFormat(gl, st, fmt) {
  switch (fmt) {
    case 1: return [gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT];
    case 2: return [gl.RG16F, gl.RG, gl.HALF_FLOAT];
    case 3: return [gl.R16F, gl.RED, gl.HALF_FLOAT];
    case 4: return [gl.RGBA16UI, gl.RGBA_INTEGER, gl.UNSIGNED_SHORT];
    case 5: return [gl.DEPTH_COMPONENT24, gl.DEPTH_COMPONENT, gl.UNSIGNED_INT];
    case 6: return [gl.DEPTH_COMPONENT32F, gl.DEPTH_COMPONENT, gl.FLOAT];
    case 7: return [gl.R11F_G11F_B10F, gl.RGB, gl.HALF_FLOAT];
    case 8: return [gl.RGBA32F, gl.RGBA, gl.FLOAT];
    case 9: return [gl.R8, gl.RED, gl.UNSIGNED_BYTE];
    default: return [gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE];
  }
}

const ATTR_TYPES = [0x1406, 0x1402, 0x1403, 0x1400, 0x1401, 0x1404, 0x1405]; // FLOAT, SHORT, USHORT, BYTE, UBYTE, INT, UINT

// Copies out of WASM memory when the view is not aligned for its element type.
function typedView(b, ty, gl) {
  if (ty === gl.UNSIGNED_BYTE) return b;
  const T = ty === gl.FLOAT ? Float32Array : ty === gl.UNSIGNED_INT ? Uint32Array : Uint16Array;
  const src = b.byteOffset % T.BYTES_PER_ELEMENT === 0 ? b : b.slice();
  return new T(src.buffer, src.byteOffset, src.byteLength / T.BYTES_PER_ELEMENT);
}

function pollReads(st) {
  const gl = st.gl;
  st.reads = st.reads.filter((r) => {
    if (gl.isContextLost()) return false;
    const s = gl.clientWaitSync(r.sync, 0, 0);
    if (s === gl.TIMEOUT_EXPIRED) return true;
    const out = new Uint16Array(4);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, r.pbo);
    gl.getBufferSubData(gl.PIXEL_PACK_BUFFER, 0, out);
    gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
    gl.deleteSync(r.sync);
    gl.deleteBuffer(r.pbo);
    queueMicrotask(() => st.onMessage?.("p," + r.req + "," + out.join(",")));
    return false;
  });
  if (st.reads.length > 0) setTimeout(() => pollReads(st), 4);
}

function ensureProgram(st, id) {
  const entry = st.programs.get(id);
  return entry ? entry.prog : null;
}

function uniformLoc(progEntry, name) {
  let loc = progEntry.uniforms.get(name);
  if (loc === undefined) {
    loc = progEntry.gl.getUniformLocation(progEntry.prog, name);
    progEntry.uniforms.set(name, loc);
  }
  return loc;
}

function currentEntry(st) {
  return st.currentProgram ? st.programs.get(st.currentProgram) || null : null;
}

function setBlend(gl, mode) {
  if (mode === BLEND_NONE) { gl.disable(gl.BLEND); return; }
  gl.enable(gl.BLEND);
  gl.blendEquation(mode === BLEND_MAX ? gl.MAX : gl.FUNC_ADD);
  if (mode === BLEND_MAX) { gl.blendFunc(gl.ONE, gl.ONE); return; }
  if (mode === BLEND_ALPHA) {
    gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  } else if (mode === BLEND_ADD) {
    gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE, gl.ONE, gl.ONE);
  } else if (mode === BLEND_PREMUL) {
    gl.blendFuncSeparate(gl.ONE, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
  }
}

export function applyGpu(canvas, bytes, onContextEvent, onMessage) {
  if (!canvas || !bytes) return 0;
  const dv = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
  if (bytes.byteLength < 16 || dv.getUint32(0, true) !== MAGIC) {
    throw new Error("blood-gpu: bad BWGL header");
  }
  const ver = dv.getUint16(4, true);
  if (ver !== 1) throw new Error("blood-gpu: unsupported BWGL v" + ver);

  let st = states.get(canvas);
  if (st) {
    st.onContextEvent = onContextEvent;
  } else {
    const gl = canvas.getContext("webgl2", CONTEXT_OPTS);
    if (!gl) {
      if (canvas.dataset && canvas.dataset.bwGpu !== "none") {
        canvas.dataset.bwGpu = "none";
        queueMicrotask(() => onMessage?.("n,0"));
      }
      return 0;
    }
    st = createGpuState(canvas, gl, onContextEvent);
    states.set(canvas, st);
  }
  st.onMessage = onMessage;
  const gl = st.gl;
  if (!gl || gl.isContextLost()) return 0;

  const opsLen = dv.getUint32(8, true);
  const dataLen = dv.getUint32(12, true);
  const opsEnd = 16 + opsLen;
  if (opsEnd + dataLen > bytes.byteLength) throw new Error("blood-gpu: truncated frame");
  const data = bytes.subarray(opsEnd, opsEnd + dataLen);
  const str = (off, len) => {
    if (len === 0) return "";
    if (len <= 24) {
      let s = "";
      let ascii = true;
      for (let k = 0; k < len; k++) {
        const b = data[off + k];
        if (b >= 128) { ascii = false; break; }
        s += String.fromCharCode(b);
      }
      if (ascii) return s;
    }
    return td.decode(data.subarray(off, off + len));
  };
  const blob = (off, len) => data.subarray(off, off + len);

  let p = 16;
  const u = () => {
    let v = 0, s = 0, b;
    do { b = bytes[p++]; v |= (b & 127) << s; s += 7; } while (b & 128);
    return v >>> 0;
  };
  const f = () => { const v = dv.getFloat32(p, true); p += 4; return v; };
  const i = () => { const v = dv.getInt32(p, true); p += 4; return v; };
  const strRef = () => { const off = u(); const len = u(); return str(off, len); };
  const blobRef = () => { const off = u(); const len = u(); return blob(off, len); };

  let count = 0;
  while (p < opsEnd) {
    const op = bytes[p++];
    if (op === OP_RESIZE) {
      const cssW = f(), cssH = f(), dpr = f();
      const w = Math.max(1, Math.round(cssW * dpr));
      const h = Math.max(1, Math.round(cssH * dpr));
      if (canvas.width !== w) canvas.width = w;
      if (canvas.height !== h) canvas.height = h;
      gl.viewport(0, 0, w, h);
    } else if (op === OP_CREATE_PROGRAM || op === OP_CREATE_FRAG_PROGRAM) {
      const id = u();
      const vert = op === OP_CREATE_FRAG_PROGRAM ? FULLSCREEN_VERT : strRef();
      const frag = strRef();
      const old = st.programs.get(id);
      if (old) {
        if (!old.checked) gl.deleteShader(old.fs);
        gl.deleteProgram(old.prog);
      }
      st.programs.set(id, { gl, id, ...linkProgram(st, gl, vert, frag), checked: false, ok: false, uniforms: new Map(), samplers: new Map() });
      if (st.currentProgram === id) st.currentProgram = null;
    } else if (op === OP_USE_PROGRAM) {
      const id = u();
      if (st.currentProgram !== id) {
        const entry = st.programs.get(id);
        if (entry && checkProgram(gl, entry)) {
          st.currentProgram = id;
          gl.useProgram(entry.prog);
        } else {
          st.currentProgram = null;
        }
      }
    } else if (op === OP_CREATE_BUFFER) {
      const id = u();
      const dataBytes = blobRef();
      const dynamic = bytes[p++] === 1;
      const old = st.buffers.get(id);
      if (old) gl.deleteBuffer(old.buf);
      const buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, dataBytes, dynamic ? gl.DYNAMIC_DRAW : gl.STATIC_DRAW);
      st.buffers.set(id, { buf, dynamic, size: dataBytes.byteLength });
    } else if (op === OP_UPDATE_BUFFER) {
      const id = u();
      const offset = u();
      const dataBytes = blobRef();
      const entry = st.buffers.get(id);
      if (entry) {
        gl.bindBuffer(gl.ARRAY_BUFFER, entry.buf);
        gl.bufferSubData(gl.ARRAY_BUFFER, offset, dataBytes);
      }
    } else if (op === OP_CREATE_TEXTURE_RGBA) {
      const id = u(), w = u(), h = u();
      const rgba = blobRef();
      const linear = bytes[p++] === 1;
      const repeat = bytes[p++] === 1;
      const old = st.textures.get(id);
      if (old) gl.deleteTexture(old.tex);
      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, w, h, 0, gl.RGBA, gl.UNSIGNED_BYTE, rgba.byteLength === 0 ? null : rgba);
      const filt = linear ? gl.LINEAR : gl.NEAREST;
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filt);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, filt);
      const wrap = repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE;
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap);
      st.textures.set(id, { tex, w, h });
    } else if (op === OP_CREATE_TEXTURE_3D_R8) {
      const id = u(), w = u(), h = u(), d = u();
      const dataBytes = blobRef();
      const linear = bytes[p++] === 1;
      const old = st.textures3d.get(id);
      if (old) gl.deleteTexture(old.tex);
      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_3D, tex);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      const filt = linear ? gl.LINEAR : gl.NEAREST;
      gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, filt);
      gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, filt);
      gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_WRAP_S, gl.REPEAT);
      gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_WRAP_T, gl.REPEAT);
      gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_WRAP_R, gl.REPEAT);
      gl.texImage3D(gl.TEXTURE_3D, 0, gl.R8, w, h, d, 0, gl.RED, gl.UNSIGNED_BYTE, dataBytes.byteLength === 0 ? null : dataBytes);
      st.textures3d.set(id, { tex, w, h, d });
    } else if (op === OP_BIND_TEXTURE_3D) {
      const unit = u(), texId = u();
      const name = strRef();
      gl.activeTexture(gl.TEXTURE0 + unit);
      const entry = st.textures3d.get(texId);
      gl.bindTexture(gl.TEXTURE_3D, entry ? entry.tex : null);
      if (name) {
        const e = currentEntry(st);
        if (e && e.samplers.get(name) !== unit) {
          gl.uniform1i(uniformLoc(e, name), unit);
          e.samplers.set(name, unit);
        }
      }
    } else if (op === OP_UPDATE_TEXTURE_RGBA) {
      const id = u(), w = u(), h = u();
      const rgba = blobRef();
      const entry = st.textures.get(id);
      if (entry) {
        gl.bindTexture(gl.TEXTURE_2D, entry.tex);
        gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, rgba);
      }
    } else if (op === OP_CREATE_FBO) {
      const id = u(), texId = u();
      const old = st.fbos.get(id);
      if (old) gl.deleteFramebuffer(old.fbo);
      const texEntry = st.textures.get(texId);
      const fbo = gl.createFramebuffer();
      const prev = st.currentFbo ? (st.fbos.get(st.currentFbo)?.fbo ?? null) : null;
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
      if (texEntry) {
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, texEntry.tex, 0);
      }
      gl.bindFramebuffer(gl.FRAMEBUFFER, prev);
      st.fbos.set(id, { fbo, texId });
    } else if (op === OP_BIND_FBO) {
      const id = u();
      if (id === 0) {
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        st.currentFbo = 0;
      } else {
        const entry = st.fbos.get(id);
        if (entry) {
          gl.bindFramebuffer(gl.FRAMEBUFFER, entry.fbo);
          st.currentFbo = id;
        }
      }
    } else if (op === OP_VIEWPORT) {
      gl.viewport(u(), u(), u(), u());
    } else if (op === OP_CLEAR) {
      gl.clearColor(f(), f(), f(), f());
      gl.clear(gl.COLOR_BUFFER_BIT);
    } else if (op === OP_SET_BLEND) {
      const mode = bytes[p++];
      if (st.curBlend !== mode) { setBlend(gl, mode); st.curBlend = mode; }
    } else if (op === OP_UNIFORM_1F) {
      const name = strRef(); const x = f();
      const e = currentEntry(st);
      if (e) gl.uniform1f(uniformLoc(e, name), x);
    } else if (op === OP_UNIFORM_2F) {
      const name = strRef(); const x = f(), y = f();
      const e = currentEntry(st);
      if (e) gl.uniform2f(uniformLoc(e, name), x, y);
    } else if (op === OP_UNIFORM_3F) {
      const name = strRef(); const x = f(), y = f(), z = f();
      const e = currentEntry(st);
      if (e) gl.uniform3f(uniformLoc(e, name), x, y, z);
    } else if (op === OP_UNIFORM_4F) {
      const name = strRef(); const x = f(), y = f(), z = f(), w = f();
      const e = currentEntry(st);
      if (e) gl.uniform4f(uniformLoc(e, name), x, y, z, w);
    } else if (op === OP_UNIFORM_1I) {
      const name = strRef(); const v = i();
      const e = currentEntry(st);
      if (e) gl.uniform1i(uniformLoc(e, name), v);
    } else if (op === OP_UNIFORM_MAT4) {
      const name = strRef();
      for (let k = 0; k < 16; k++) tmpMat4[k] = f();
      const e = currentEntry(st);
      if (e) gl.uniformMatrix4fv(uniformLoc(e, name), false, tmpMat4);
    } else if (op === OP_BIND_TEXTURE) {
      const unit = u(), texId = u();
      const name = strRef();
      gl.activeTexture(gl.TEXTURE0 + unit);
      const entry = st.textures.get(texId);
      gl.bindTexture(gl.TEXTURE_2D, entry ? entry.tex : null);
      if (name) {
        const e = currentEntry(st);
        if (e && e.samplers.get(name) !== unit) {
          gl.uniform1i(uniformLoc(e, name), unit);
          e.samplers.set(name, unit);
        }
      }
    } else if (op === OP_BIND_ATTRIB) {
      const bufId = u(), loc = u(), size = u(), stride = u(), offset = u();
      const entry = st.buffers.get(bufId);
      if (entry) {
        gl.bindVertexArray(null);
        gl.bindBuffer(gl.ARRAY_BUFFER, entry.buf);
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, size, gl.FLOAT, false, stride, offset);
        gl.vertexAttribDivisor(loc, 0);
      }
    } else if (op === OP_BIND_ATTRIB_INSTANCED) {
      const bufId = u(), loc = u(), size = u(), stride = u(), offset = u(), divisor = u();
      const entry = st.buffers.get(bufId);
      if (entry) {
        gl.bindVertexArray(null);
        gl.bindBuffer(gl.ARRAY_BUFFER, entry.buf);
        gl.enableVertexAttribArray(loc);
        gl.vertexAttribPointer(loc, size, gl.FLOAT, false, stride, offset);
        gl.vertexAttribDivisor(loc, divisor);
      }
    } else if (op === OP_DRAW_ARRAYS) {
      const mode = MODES[bytes[p++]] ?? gl.TRIANGLES;
      const first = u(), cnt = u();
      gl.bindVertexArray(null);
      gl.drawArrays(mode, first, cnt);
    } else if (op === OP_DRAW_ARRAYS_INSTANCED) {
      const mode = MODES[bytes[p++]] ?? gl.TRIANGLES;
      const first = u(), cnt = u(), instances = u();
      gl.bindVertexArray(null);
      gl.drawArraysInstanced(mode, first, cnt, instances);
    } else if (op === OP_DRAW_FULLSCREEN) {
      gl.bindVertexArray(st.emptyVAO);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
      gl.bindVertexArray(null);
    } else if (op === OP_DELETE_PROGRAM) {
      const id = u();
      const entry = st.programs.get(id);
      if (entry) {
        if (st.currentProgram === id) { st.currentProgram = null; gl.useProgram(null); }
        gl.deleteProgram(entry.prog);
        st.programs.delete(id);
      }
    } else if (op === OP_DELETE_BUFFER) {
      const id = u();
      const entry = st.buffers.get(id);
      if (entry) { gl.deleteBuffer(entry.buf); st.buffers.delete(id); }
    } else if (op === OP_DELETE_TEXTURE) {
      const id = u();
      const entry = st.textures.get(id);
      if (entry) { gl.deleteTexture(entry.tex); st.textures.delete(id); }
      const entry3d = st.textures3d.get(id);
      if (entry3d) { gl.deleteTexture(entry3d.tex); st.textures3d.delete(id); }
    } else if (op === OP_UNIFORM_1FV) {
      const name = strRef(), n = u(), vals = new Float32Array(n);
      for (let k = 0; k < n; k++) vals[k] = f();
      const e = currentEntry(st);
      if (e) gl.uniform1fv(uniformLoc(e, name), vals);
    } else if (op === OP_UNIFORM_4FV) {
      const name = strRef(), n = u(), vals = new Float32Array(n);
      for (let k = 0; k < n; k++) vals[k] = f();
      const e = currentEntry(st);
      if (e) gl.uniform4fv(uniformLoc(e, name), vals);
    } else if (op === OP_TEX) {
      const id = u(), w = u(), h = u(), fmt = u(), filter = u(), wrap = u();
      const px = blobRef();
      const old = st.textures.get(id);
      if (old) gl.deleteTexture(old.tex);
      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, tex);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
      const [ifmt, ef, ty] = texFormat(gl, st, fmt);
      const levels = filter === 2 ? Math.floor(Math.log2(Math.max(w, h))) + 1 : 1;
      gl.texStorage2D(gl.TEXTURE_2D, levels, ifmt, w, h);
      if (px.byteLength > 0) gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, w, h, ef, ty, typedView(px, ty, gl));
      const lin = filter === 0 ? gl.NEAREST : gl.LINEAR;
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, lin);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, filter === 2 ? gl.LINEAR_MIPMAP_LINEAR : lin);
      if ((fmt === 5 || fmt === 6) && filter === 1) {
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_FUNC, gl.LEQUAL);
      }
      const wr = wrap === 1 ? gl.REPEAT : gl.CLAMP_TO_EDGE;
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wr);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wr);
      if (filter === 2 && st.ext.aniso) gl.texParameterf(gl.TEXTURE_2D, st.ext.aniso.TEXTURE_MAX_ANISOTROPY_EXT, 4);
      st.textures.set(id, { tex, w, h, fmt });
    } else if (op === OP_UPDATE_TEX) {
      const id = u(), x = u(), y = u(), w = u(), h = u();
      const px = blobRef();
      const entry = st.textures.get(id);
      if (entry) {
        const [, ef, ty] = texFormat(gl, st, entry.fmt || 0);
        gl.bindTexture(gl.TEXTURE_2D, entry.tex);
        gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
        gl.texSubImage2D(gl.TEXTURE_2D, 0, x, y, w, h, ef, ty, typedView(px, ty, gl));
      }
    } else if (op === OP_FBO) {
      const id = u(), n = u();
      const cols = [];
      for (let k = 0; k < n; k++) cols.push(u());
      const depth = u();
      const old = st.fbos.get(id);
      if (old) gl.deleteFramebuffer(old.fbo);
      const fbo = gl.createFramebuffer();
      gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
      cols.forEach((t, k) => {
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0 + k, gl.TEXTURE_2D, st.textures.get(t)?.tex ?? null, 0);
      });
      if (depth) gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, st.textures.get(depth)?.tex ?? null, 0);
      gl.drawBuffers(cols.length ? cols.map((_, k) => gl.COLOR_ATTACHMENT0 + k) : [gl.NONE]);
      st.fbos.set(id, { fbo, texId: cols[0] || 0 });
      st.currentFbo = id;
    } else if (op === OP_CLEAR_ALL) {
      const flags = u();
      gl.clearColor(f(), f(), f(), f());
      if (flags & 2) { gl.depthMask(true); st.curState = -1; }
      gl.clear(((flags & 1) ? gl.COLOR_BUFFER_BIT : 0) | ((flags & 2) ? gl.DEPTH_BUFFER_BIT : 0));
    } else if (op === OP_CLEAR_UI) {
      const idx = u();
      tmpUi4[0] = u(); tmpUi4[1] = u(); tmpUi4[2] = u(); tmpUi4[3] = u();
      gl.clearBufferuiv(gl.COLOR, idx, tmpUi4);
    } else if (op === OP_STATE) {
      const depth = u(), write = u(), cull = u(), mask = u();
      const key = depth | (write << 3) | (cull << 4) | (mask << 6);
      if (st.curState !== key) {
        st.curState = key;
        if (depth === 0) gl.disable(gl.DEPTH_TEST);
        else { gl.enable(gl.DEPTH_TEST); gl.depthFunc([0, gl.LESS, gl.LEQUAL, gl.EQUAL, gl.GREATER][depth]); }
        gl.depthMask(write === 1);
        if (cull === 0) gl.disable(gl.CULL_FACE);
        else { gl.enable(gl.CULL_FACE); gl.cullFace(cull === 1 ? gl.BACK : gl.FRONT); }
        const m = mask === 1;
        gl.colorMask(m, m, m, m);
      }
    } else if (op === OP_INDEX_BUFFER) {
      const id = u();
      const dataBytes = blobRef();
      const old = st.buffers.get(id);
      if (old) gl.deleteBuffer(old.buf);
      const buf = gl.createBuffer();
      gl.bindVertexArray(null);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buf);
      gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, dataBytes, gl.STATIC_DRAW);
      st.buffers.set(id, { buf, dynamic: false, size: dataBytes.byteLength });
    } else if (op === OP_VAO) {
      const id = u(), ibo = u(), n = u();
      const old = st.vaos.get(id);
      if (old) gl.deleteVertexArray(old);
      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      for (let k = 0; k < n; k++) {
        const bufId = u(), loc = u(), size = u(), type = ATTR_TYPES[u()], mode = u(), stride = u(), off = u(), div = u();
        const entry = st.buffers.get(bufId);
        if (!entry) continue;
        gl.bindBuffer(gl.ARRAY_BUFFER, entry.buf);
        gl.enableVertexAttribArray(loc);
        if (mode === 2) gl.vertexAttribIPointer(loc, size, type, stride, off);
        else gl.vertexAttribPointer(loc, size, type, mode === 1, stride, off);
        gl.vertexAttribDivisor(loc, div);
      }
      if (ibo) gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, st.buffers.get(ibo)?.buf ?? null);
      gl.bindVertexArray(null);
      st.vaos.set(id, vao);
    } else if (op === OP_DRAW_ELEMENTS) {
      const id = u(), mode = MODES[bytes[p++]] ?? gl.TRIANGLES;
      const wide = bytes[p++] === 1;
      const n = u();
      const type = wide ? gl.UNSIGNED_INT : gl.UNSIGNED_SHORT;
      const size = wide ? 4 : 2;
      const vao = st.vaos.get(id);
      const ok = vao && st.currentProgram;
      if (ok) gl.bindVertexArray(vao);
      if (n > 1 && st.ext.multi) {
        ensureMultiScratch(n);
        for (let k = 0; k < n; k++) { tmpOffs[k] = u() * size; tmpCounts[k] = u(); }
        if (ok) st.ext.multi.multiDrawElementsWEBGL(mode, tmpCounts, 0, type, tmpOffs, 0, n);
      } else {
        for (let k = 0; k < n; k++) { const first = u(), cnt = u(); if (ok) gl.drawElements(mode, cnt, type, first * size); }
      }
      gl.bindVertexArray(null);
    } else if (op === OP_DRAW_VAO) {
      const id = u(), mode = MODES[bytes[p++]] ?? gl.TRIANGLES;
      const first = u(), cnt = u(), inst = u();
      const vao = st.vaos.get(id);
      if (vao && st.currentProgram) {
        gl.bindVertexArray(vao);
        gl.drawArraysInstanced(mode, first, cnt, inst);
        gl.bindVertexArray(null);
      }
    } else if (op === OP_MIPMAP) {
      const entry = st.textures.get(u());
      if (entry) { gl.bindTexture(gl.TEXTURE_2D, entry.tex); gl.generateMipmap(gl.TEXTURE_2D); }
    } else if (op === OP_READ_PIXEL) {
      const fb = u(), att = u(), x = u(), y = u(), req = u();
      const entry = st.fbos.get(fb);
      if (entry && st.reads.length < 4) {
        gl.bindFramebuffer(gl.READ_FRAMEBUFFER, entry.fbo);
        gl.readBuffer(gl.COLOR_ATTACHMENT0 + att);
        const pbo = gl.createBuffer();
        gl.bindBuffer(gl.PIXEL_PACK_BUFFER, pbo);
        gl.bufferData(gl.PIXEL_PACK_BUFFER, 8, gl.STREAM_READ);
        gl.readPixels(x, y, 1, 1, gl.RGBA_INTEGER, gl.UNSIGNED_SHORT, 0);
        gl.bindBuffer(gl.PIXEL_PACK_BUFFER, null);
        gl.bindFramebuffer(gl.READ_FRAMEBUFFER, st.currentFbo ? st.fbos.get(st.currentFbo)?.fbo ?? null : null);
        st.reads.push({ sync: gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0), pbo, req });
        gl.flush();
        if (st.reads.length === 1) setTimeout(() => pollReads(st), 2);
      }
    } else if (op === OP_INFO) {
      const dbg = gl.getExtension("WEBGL_debug_renderer_info");
      const name = String(gl.getParameter(dbg ? dbg.UNMASKED_RENDERER_WEBGL : gl.RENDERER)).replace(/[,\n]/g, " ");
      const line = "i," + (st.ext.cbf ? 1 : 0) + "," + gl.getParameter(gl.MAX_TEXTURE_SIZE) + "," + name;
      queueMicrotask(() => st.onMessage?.(line));
    } else if (op === OP_PROGRAMS_READY) {
      const req = u();
      const pend = [...st.programs.values()].filter((e) => !e.checked);
      const poll = () => {
        if (gl.isContextLost()) return;
        const par = st.ext.par;
        for (const e of pend) {
          if (e.checked) continue;
          if (par && !gl.getProgramParameter(e.prog, par.COMPLETION_STATUS_KHR)) { setTimeout(poll, 16); return; }
          checkProgram(gl, e);
        }
        st.onMessage?.("r," + req);
      };
      setTimeout(poll, 0);
    } else if (op === OP_RENDER_SIZE) {
      const w = u(), h = u();
      if (canvas.width !== w) canvas.width = w;
      if (canvas.height !== h) canvas.height = h;
    } else if (op === OP_UNIFORM_1IV) {
      const name = strRef(), n = u(), vals = new Int32Array(n);
      for (let k = 0; k < n; k++) vals[k] = i();
      const e = currentEntry(st);
      if (e) gl.uniform1iv(uniformLoc(e, name), vals);
    } else if (op === OP_BUFFER_ALLOC) {
      const id = u(), size = u(), target = u() === 1 ? gl.ELEMENT_ARRAY_BUFFER : gl.ARRAY_BUFFER;
      const old = st.buffers.get(id);
      if (old) gl.deleteBuffer(old.buf);
      const buf = gl.createBuffer();
      gl.bindVertexArray(null);
      gl.bindBuffer(target, buf);
      gl.bufferData(target, size, gl.STATIC_DRAW);
      st.buffers.set(id, { buf, dynamic: false, size });
    } else if (op === OP_INDEX_UPDATE) {
      const id = u(), offset = u();
      const dataBytes = blobRef();
      const entry = st.buffers.get(id);
      if (entry) {
        gl.bindVertexArray(null);
        gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, entry.buf);
        gl.bufferSubData(gl.ELEMENT_ARRAY_BUFFER, offset, dataBytes);
      }
    } else if (op === OP_TEX_3D) {
      const id = u(), n = u();
      const px = blobRef();
      const old = st.textures3d.get(id);
      if (old) gl.deleteTexture(old.tex);
      const tex = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_3D, tex);
      gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4);
      gl.texStorage3D(gl.TEXTURE_3D, Math.floor(Math.log2(n)) + 1, gl.RGBA8, n, n, n);
      gl.texSubImage3D(gl.TEXTURE_3D, 0, 0, 0, 0, n, n, n, gl.RGBA, gl.UNSIGNED_BYTE, px);
      gl.generateMipmap(gl.TEXTURE_3D);
      gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
      gl.texParameteri(gl.TEXTURE_3D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      for (const a of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T, gl.TEXTURE_WRAP_R]) gl.texParameteri(gl.TEXTURE_3D, a, gl.REPEAT);
      st.textures3d.set(id, { tex, w: n, h: n, d: n });
    } else {
      throw new Error("blood-gpu: unknown BWGL op " + op);
    }
    count++;
  }
  return count;
}

if (typeof window !== "undefined") {
  window.__bw_caps = window.__bw_caps || {};
  window.__bw_caps.gpu = applyGpu;
}
