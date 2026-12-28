//@ comun
//@ recorte
in vec3 vP; in vec3 vN; in vec3 vT; in vec3 vQ; in vec2 vA;
in float vPz; in vec4 vFicha; in vec4 vEst; in vec4 vInfo;
uniform vec3 uOjo;
layout(location = 0) out uvec4 o0;
layout(location = 1) out vec4 o1;

vec3 gradSup(float dhx, float dhy, vec3 dpx, vec3 dpy, vec3 N) {
  vec3 a = cross(dpy, N), b = cross(N, dpx); float det = dot(dpx, a);
  return (dhx * a + dhy * b) / (abs(det) < 1e-16 ? 1e-16 : det);
}
// Fibras de una escala. El espacio se reparte en celdas que se traslapan; en cada una el ruido se estira
// a lo largo de la fibra desde su propio centro, así el trazo sigue curvas sin torcerse. Devuelve altura y pendiente.
vec4 hebra(vec3 p, vec3 T, float f, float n0, float px) {
  float ve = 1.0 - smoothstep(0.25, 0.68, px * f); if (ve <= 0.0) return vec4(0.0);
  float esc = f / n0; vec3 s = p * esc, i = floor(s + (s.x + s.y + s.z) / 3.0), x0 = s - i + (i.x + i.y + i.z) / 6.0;
  vec3 g = step(x0.yzx, x0.xyz), l = 1.0 - g, i1 = min(g, l.zxy), i2 = max(g, l.zxy); vec4 a = vec4(0.0); float w2 = 0.0;
  for (int c = 0; c < 4; c++) {
    vec3 k = c == 0 ? vec3(0.0) : c == 1 ? i1 : c == 2 ? i2 : vec3(1.0);
    vec3 d = x0 - k + float(c) / 6.0;
    // Compact support keeps contributions continuous across simplex faces.
    float w = 0.5 - dot(d, d); if (w <= 0.0) continue;
    w *= w;
    vec3 h = fract((i + k) * vec3(0.1031, 0.1030, 0.0973));
    h += dot(h, h.yxz + 33.33);
    h = fract((h.xxy + h.yxx) * h.zyx) * 16.0;
    vec4 n = ruidoG((d - T * dot(d, T)) * n0 + h);
    a += w * vec4(n.x - 0.5, n.yzw); w2 += w * w;
  }
  return a * (ve * inversesqrt(max(w2, 1e-12)));
}
vec3 iris(vec2 e, float semilla, out float brillo) {
  float r = length(e) / 0.46, a = atan(e.y, e.x); float pup = 0.33;
  float f1 = ruido(vec3(cos(a) * 9.0, sin(a) * 9.0, r * 2.2)), f2 = ruido(vec3(cos(a) * 26.0, sin(a) * 26.0, r * 3.0 + 4.0));
  float radial = f1 * 0.55 + f2 * 0.45; float collar = smoothstep(0.62, 0.42, r + (f1 - 0.5) * 0.16);
  vec3 c = mix(vec3(0.060, 0.026, 0.010), vec3(0.210, 0.098, 0.035), smoothstep(0.25, 0.8, radial)); c = mix(c, vec3(0.33, 0.16, 0.050), collar * 0.55 * (0.5 + radial));
  c *= mix(1.0, 0.16, smoothstep(0.80, 1.0, r)); c = mix(vec3(0.0015), c, smoothstep(pup - 0.02, pup + 0.035, r + (f2 - 0.5) * 0.02));
  brillo = 1.0 - smoothstep(0.98, 1.06, r); return c;
}
void main() {
  vec3 dpx = dFdx(vP), dpy = dFdy(vP);
  float borde = presente(vP, vEst, vInfo, vFicha, gl_FragCoord.xy); // lo retirado ya quedó fuera en la pasada de profundidad
  int tej = int(vFicha.x + 0.5); vec3 N = normalize(vN); float px = length(max(abs(dpx), abs(dpy)));
  uint marcas = borde < 0.045 ? 2u : 0u; vec3 V = normalize(uOjo - vP);
  bool dentro = !gl_FrontFacing;
  if (dentro && uCorte.w < 9.0) { N = uCorte.xyz; marcas |= 1u; }
  else if (dentro) N = -N;
  vec3 T = normalize(vT - N * dot(vT, N)); vec4 mat = vec4(vA.x, vA.y, 0.5, 0.5); vec2 cuarto = aOcta(T);
  if (tej >= 3 && tej <= 5 && (marcas & 1u) == 0u) {
    // Only the transverse footprint blurs the strands on oblique surfaces.
    vec3 B = cross(N, T);
    float ancho = max(length(vec2(dot(dpx, B), dot(dpy, B))), px * 0.24);
    vec4 h0 = hebra(vP, T, 190.0, 6.0, ancho);
    vec4 h1 = hebra(vP + 0.31, T, 610.0, 10.0, ancho);
    vec4 h2 = hebra(vP + 0.77, T, 1610.0, 13.0, ancho);
    vec4 h3 = hebra(vP + 0.13, T, 3830.0, 19.0, ancho);
    vec4 h4 = hebra(vP + 0.59, T, 9800.0, 27.0, ancho);
    float cerca = 1.0 - smoothstep(0.00005, 0.00035, ancho);
    float fino = 1.0 - smoothstep(0.000015, 0.00010, ancho);
    vec4 f = mix(0.45, 0.12, cerca) * h0 + mix(0.53, 0.23, cerca) * h1
           + mix(0.55, 0.30, fino) * h2 + 0.55 * h3 + 0.58 * h4;
    float ten = vA.y;
    float fleco = (h1.x * 0.075 + h2.x * 0.17 + h3.x * 0.15 + h4.x * 0.12) * (4.0 * ten * (1.0 - ten));
    float t = tej == 4 ? smoothstep(0.06, 0.96, ten + fleco) : 1.0;
    float h = clamp(0.5 + f.x, 0.0, 1.0);
    float hueco = (1.0 - smoothstep(0.13, 0.43, h)) * (1.0 - t);
    N = normalize(N - B * (dot(f.yzw, B) * mix(0.39, 0.20, t)));
    mat = vec4(vA.x * (1.0 - hueco * 0.35), t, h, 0.5 + h2.x * 0.60 + h3.x * 0.72 + h4.x * 0.7);
  } else if (tej == 26) {
    vec3 Ng = N;
    float s = (vA.y - 0.5) * 0.018, pl = vQ.z, ao = vA.x;
    vec2 ds = vec2(dFdx(s), dFdy(s));
    if (pl > 0.004 && px < 0.0011) {
      vec3 G = gradSup(ds.x, ds.y, dpx, dpy, N);
      float gl = length(G);
      float weight = pl * smoothstep(0.1, 0.45, gl) * (1.0 - smoothstep(1.5, 2.5, gl));
      weight *= 1.0 - smoothstep(0.00025, 0.0011, max(px, length(ds)));
      float w = (ruido(vP * 195.0) - 0.5) * 0.0012;
      vec3 x = (s + vec3(-0.0022 + w, w * 0.64, 0.00185 + w)) / vec3(0.00042, 0.00057, 0.00036);
      vec3 bands = exp(-x * x) * vec3(0.42, 1.0, 0.54);
      N = normalize(N - G * (weight * 0.64 * dot(x, bands) / max(gl, 0.1)));
      ao *= 1.0 - weight * dot(bands, vec3(0.23));
    }
    mat = vec4(ao, vP.z > 1.5 ? vA.y : 0.0, vQ.x, vQ.y);
    cuarto = aOcta(Ng);
  } else if (tej == 28) {
    vec2 e = (vQ.xy - 0.5) * 2.5; float z = (vQ.z - 0.5) * 2.5, br = 0.0;
    // refracción aproximada: el iris queda por debajo de la córnea
    vec3 ve = vec3(V.x, V.z, -V.y); vec2 ei = e - ve.xy / max(ve.z, 0.25) * 0.10 * smoothstep(0.6, 0.0, length(e));
    vec3 ci = iris(ei, 0.0, br); float r = length(e);
    float ven = smoothstep(0.60, 0.72, ruido(vec3(e * 7.0, 2.0)) + (ruido(vec3(e * 21.0, 5.0)) - 0.5) * 0.5) * smoothstep(0.5, 1.0, r);
    vec3 blanco = mix(vec3(0.46, 0.41, 0.37), vec3(0.50, 0.20, 0.16), ven * 0.35 + smoothstep(0.75, 1.1, r) * 0.25);
    float inner = 1.0 - smoothstep(0.017, 0.024, abs(vP.x));
    blanco = mix(blanco, vec3(0.57, 0.24, 0.19), inner * 0.55);
    vec3 col = mix(blanco, ci, z > 0.0 ? br : 0.0);
    // Corneal reflection of the softbox, anchored to the viewing direction.
    vec3 reflected = reflect(-V, N);
    vec3 light = normalize(V + vec3(0.42, 0.0, 0.52));
    float shine = 1.0 - smoothstep(0.045, 0.16, length(reflected - light));
    col += vec3(0.75, 0.71, 0.65) * shine * smoothstep(0.53, 0.89, z) * (1.0 - smoothstep(0.00028, 0.00093, px));
    mat = vec4(sqrt(min(col, vec3(1.0))), z > 0.0 ? br : 0.0);
  } else if (tej == 40) mat = vec4(sqrt(max(vQ, 0.0)), vA.y);
  else if (tej == 27) {
    float side = abs(2.0 * vQ.y - 1.0);
    float bed = vQ.x + (0.13 - 0.20 * vQ.x) * side * side;
    float fold = smoothstep(0.78, 1.0, side) + 1.0 - smoothstep(0.0, 0.12, vQ.x);
    mat = vec4(vA.x * (1.0 - 0.19 * fold), 0.0, bed, 0.5);
  }
  else if (tej < 26 && (marcas & 1u) != 0u) {
    // Approximate distance from the slice to the outer wall along its normal.
    if (tej == 4) {
      mat.w = vInfo.z < 0.90 || abs(vInfo.x) > 0.16 ? 1.0 : 0.0;
    } else {
      float depth = max(uCorte.w - dot(vP, N), 0.0) / max(dot(V, N), 0.08);
      mat.w = clamp(depth * abs(dot(V, normalize(vN))) * 100.0, 0.0, 1.0);
    }
    mat.x = mix(0.65, 1.0, vA.x);
  }
  o0 = uvec4(uvec2(aOcta(N) * 32767.0 + 32768.0), uint(vPz + 0.5) | (marcas << 12u), 0u);
  uvec2 c = uvec2(cuarto * 127.0 + 128.0); o0.w = c.x | (c.y << 8u);
  o1 = mat;
}
