//@ base
in vec2 vUV; out vec4 o;
uniform sampler2D uAct, uHist, uProf; uniform mat4 uInv, uPrev; uniform vec4 uRes; uniform vec4 uJit; // desplazamiento de la muestra en píxeles
uniform vec4 uMez; // peso del cuadro, movimiento, disolución de piezas, fundido entre cuerpos
vec3 yc(vec3 c) { return vec3(dot(c, vec3(0.25, 0.5, 0.25)), dot(c, vec3(0.5, 0.0, -0.5)), dot(c, vec3(-0.25, 0.5, -0.25))); }
vec3 cy(vec3 c) { return vec3(c.x + c.y - c.z, c.x + c.z, c.x - c.y - c.z); }
vec3 tono(vec3 c) { return c / (1.0 + max(c.r, max(c.g, c.b))); }
vec3 dest(vec3 c) { return c / max(1.0 - max(c.r, max(c.g, c.b)), 0.002); }
vec4 cubica(sampler2D t, vec2 uv) {
  vec2 n = vec2(textureSize(t, 0)), p = uv * n, c = floor(p - 0.5) + 0.5, f = p - c; vec2 w0 = f * (-0.5 + f * (1.0 - 0.5 * f)), w1 = 1.0 + f * f * (-2.5 + 1.5 * f), w2 = f * (0.5 + f * (2.0 - 1.5 * f)), w3 = f * f * (-0.5 + 0.5 * f), w = w1 + w2;
  vec2 a = (c - 1.0) / n, m = (c + w2 / w) / n, b = (c + 2.0) / n;
  vec4 r = textureLod(t, m, 0.0) * w.x * w.y + textureLod(t, vec2(m.x, a.y), 0.0) * w.x * w0.y + textureLod(t, vec2(a.x, m.y), 0.0) * w0.x * w.y + textureLod(t, vec2(b.x, m.y), 0.0) * w3.x * w.y + textureLod(t, vec2(m.x, b.y), 0.0) * w.x * w3.y;
  return max(r / (w.x * w.y + w.x * w0.y + w0.x * w.y + w3.x * w.y + w.x * w3.y), 0.0);
}
void main() {
  ivec2 k = ivec2(gl_FragCoord.xy), lim = ivec2(uRes.xy) - 1; vec4 c = texelFetch(uAct, k, 0);
  if (uMez.w > 0.0) { o = mix(texelFetch(uHist, k, 0), texelFetch(uAct, ivec2(vUV * uRes.xy), 0), uMez.w); return; }
  if (uMez.y < 0.5) { vec4 h = texelFetch(uHist, k, 0); o = uMez.x >= 1.0 ? c : vec4(mix(h.rgb, min(c.rgb, vec3(24.0)), uMez.x), mix(h.a, c.a, uMez.x)); return; }
  // reconstruye a tamaño completo a partir del cuadro reducido: cada muestra pesa según su cercanía al píxel de salida
  vec2 P = vUV * uRes.xy; k = ivec2(floor(P + uJit.xy)); float z = 1.0; ivec2 km = k; vec3 a = vec3(1e9), b = vec3(-1e9), me = vec3(0.0), m2 = vec3(0.0), su = vec3(0.0), an = vec3(0.0); float aw = 0.0, sw = 0.0, wm = 0.0, sa = 0.0;
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { ivec2 q = clamp(k + ivec2(i, j), ivec2(0), lim); float d = texelFetch(uProf, q, 0).r; if (d < z) { z = d; km = q; } vec4 cu = texelFetch(uAct, q, 0); vec3 t = tono(cu.rgb), s = yc(t); me += s; m2 += s * s; a = min(a, s); b = max(b, s); vec2 e = vec2(q) + 0.5 - uJit.xy - P; float w = exp(-2.6 * dot(e, e)); su += t * w; float wa = exp(-0.95 * dot(e, e)); an += t * wa; aw += wa; sa += cu.a * w; sw += w; wm = max(wm, w); }
  vec3 act = su / max(sw, 1e-4); me /= 9.0; vec3 sd = sqrt(max(m2 / 9.0 - me * me, 0.0)); a = max(a, me - sd * 1.3); b = min(b, me + sd * 1.3);
  vec2 uv = (vec2(km) + 0.5 - uJit.xy) / uRes.xy; vec4 w = uInv * vec4(uv * 2.0 - 1.0, z * 2.0 - 1.0, 1.0); vec4 q = uPrev * vec4(w.xyz / w.w, 1.0); vec2 pu = q.xy / q.w * 0.5 + 0.5 + vUV - uv;
  if (any(lessThan(pu, vec2(0.0))) || any(greaterThan(pu, vec2(1.0)))) { o = vec4(dest(act), sa / max(sw, 1e-4)); return; }
  vec4 hi = cubica(uHist, pu); 
  // el color anterior se recorta hacia la media de la vecindad: recortar cada componente por separado cambiaba el tono en los filos
  vec3 dv = yc(tono(hi.rgb)) - me, ma = max(b - me, 0.0), mi = min(a - me, 0.0), kt = mix(mi, ma, step(0.0, dv)) / (abs(dv) + 1e-5) * sign(dv); float qu = clamp(min(kt.x, min(kt.y, kt.z)), 0.0, 1.0); vec3 hh = me + dv * qu;
  // donde el cuadro anterior no sirve, manda el actual con un filtro más ancho que no deja escalones
  float fu = 1.0 - smoothstep(0.15, 0.75, qu); vec3 r = mix(cy(hh), mix(act, an / aw, fu), max(mix(0.05 + uMez.z * 0.05, 0.17 + uMez.z * 0.13, wm * wm), fu * 0.75)); o = vec4(dest(max(r, 0.0)), mix(hi.a, sa / max(sw, 1e-4), 0.25));
}
