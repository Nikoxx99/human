precision highp float;
precision highp int;
precision highp sampler2D;
precision highp usampler2D;
uniform sampler2D uInfo;   // centro y radio de cada pieza
uniform sampler2D uFicha;  // tejido, capa, semilla, varios
uniform sampler2D uEstado; // presencia, realce, atenuación, modo de barrido
uniform highp sampler3D uRuido, uCeldas;
uniform float uSeparar;
uniform float uCuerpo;
const float PI = 3.14159265;

ivec2 celda(int id) { return ivec2(id & 63, id >> 6); }
vec3 deOcta(vec2 e) {
  vec3 n = vec3(e, 1.0 - abs(e.x) - abs(e.y));
  float t = max(-n.z, 0.0);
  n.xy += vec2(n.x >= 0.0 ? -t : t, n.y >= 0.0 ? -t : t);
  return normalize(n);
}
vec2 aOcta(vec3 n) {
  n /= abs(n.x) + abs(n.y) + abs(n.z);
  vec2 s = vec2(n.x >= 0.0 ? 1.0 : -1.0, n.y >= 0.0 ? 1.0 : -1.0);
  return n.z >= 0.0 ? n.xy : (1.0 - abs(n.yx)) * s;
}
float azar1(float x) { return fract(sin(x * 127.1) * 43758.5453); }
// Ruido de valor con su gradiente en yzw. `gPx` es el tamaño del píxel en metros: lo que no cabe se promedia.
float gPx = 0.0;
vec4 ruidoN(vec3 x, float l) { vec4 t = textureLod(uRuido, x * 0.0625 + 0.0078125, l); return vec4(t.x, (t.yzw - 0.50196) * 4.0); }
vec4 ruidoG(vec3 x) { return ruidoN(x, 0.0); }
vec4 ruidoF(vec3 p, float f) { return ruidoN(p * f, max(log2(gPx * f * 4.0), 0.0)); }
float ruido(vec3 x) { return ruidoN(x, 0.0).x; }
float fbm(vec3 p) { return ruido(p) * 0.5 + ruido(p * 2.03 + 7.1) * 0.27 + ruido(p * 4.07 + 3.3) * 0.15 + ruido(p * 8.1 + 1.7) * 0.08; }
// Distancia a la celda más cercana y a la segunda; z identifica la celda.
vec3 celdas(vec3 x) { vec3 t = textureLod(uCeldas, x * 0.0625 + 0.00625, 0.0).xyz; t.x *= 1.5; return vec3(t.x, t.x + t.y, t.z); }
vec2 ico(vec2 p) { return fract(vec2(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715))), 41.7354 * fract(dot(p, vec2(0.00583715, 0.0711056))))); }
// Alejamiento de cada pieza cuando se separan las estructuras.
vec3 separacion(int id) {
  if (uSeparar <= 0.0) return vec3(0.0);
  vec4 c = texelFetch(uInfo, celda(id), 0); float capa = texelFetch(uFicha, celda(id), 0).y * 255.0;
  float sx = clamp(c.x / 0.02, -1.0, 1.0), ax = abs(c.x);
  float fuera = capa < 3.5 ? 0.0 : capa < 4.5 ? 0.03 : capa < 5.5 ? 0.0 : capa < 6.5 ? 0.055 : capa < 7.5 ? 0.115 : 0.19;
  if (c.z > 1.515) {
    // Keep the jaw and teeth together. Lift the vault above the brain.
    float vault = clamp((c.z - 1.585) * 18.0, 0.0, 1.0);
    float span = capa < 0.5 ? 0.28 + 1.15 * vault : 0.16;
    return vec3(c.x * (span + fuera * 5.5), (c.y - 0.005) * (span + fuera * 6.0),
                0.148 + (c.z - 1.59) * span) * uSeparar;
  }
  if (ax > 0.155 && c.z > 0.68) {
    // Fan the digits in the plane of the palm, without scattering the phalanges.
    if (c.z < 0.865) {
      return vec3(sx * (0.345 + (ax - 0.27) * 0.48), c.y * 0.19 - fuera * 0.32,
                  (c.z - 0.85) * 0.18) * uSeparar;
    }
    float arm = clamp((c.z - 0.865) / 0.40, 0.0, 1.0);
    float x = ax - mix(0.265, 0.195, arm);
    float y = c.y - mix(-0.014, 0.028, arm);
    return vec3(sx * (0.345 + clamp(x * 23.0, -0.85, 0.95) * fuera),
                clamp(y * 33.0, -1.0, 1.0) * fuera, 0.0) * uSeparar;
  }
  if (c.z < 0.90 && ax > 0.035) {
    if (c.z < 0.09) {
      return vec3(sx * (0.158 + (ax - 0.092) * 0.45), c.y * 0.23,
                  -0.075 + (c.z - 0.05) * 0.24 - fuera * 0.15) * uSeparar;
    }
    // Widen each compartment around its own axis, preserving depth within it.
    float thigh = clamp((c.z - 0.40) * 6.0, 0.0, 1.0);
    float x = (ax - mix(0.081, 0.089, thigh)) * mix(39.0, 30.0, thigh);
    float y = (c.y - mix(0.028, 0.016, thigh)) * 27.0;
    return vec3(sx * (0.158 + clamp(x, -1.25, 1.35) * fuera),
                clamp(y, -1.15, 1.15) * fuera, -0.065) * uSeparar;
  }
  // tronco: la pared se abre como un libro y los órganos avanzan
  if (capa > 4.5 && capa < 5.5) return vec3(c.x * 0.55, -0.20 - 0.35 * max(-c.y, 0.0), (c.z - 1.15) * 0.30) * uSeparar;
  vec2 d = vec2(c.x * 2.4 + sx * 0.10, c.y - 0.01); d /= max(length(d), 0.02);
  return vec3(d * fuera * 1.55, capa > 5.5 ? (c.z - 1.15) * 0.10 : 0.0) * uSeparar;
}
// Cierre de los párpados: el superior baja y el inferior sube un poco sobre el globo.
vec3 parpado(vec3 p, float k) {
  vec3 d = vec3(abs(p.x) - 0.0305, p.y + 0.0644, p.z - 1.5907); if (k <= 0.0 || dot(d, d) > 0.0012) return p;
  float w = smoothstep(0.0185, 0.0095, abs(d.x)) * smoothstep(0.004, -0.004, d.y);
  p.z += k * w * (smoothstep(-0.0022, 0.0022, d.z) * smoothstep(0.0165, 0.0055, d.z) * -1.0 + 0.30 * smoothstep(0.0022, -0.0022, d.z) * smoothstep(-0.0145, -0.0055, d.z)); return p;
}
