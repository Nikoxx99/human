//@ comun
//@ estudio
//@ tejido
in vec2 vUV; out vec4 o;
uniform usampler2D uG0; uniform sampler2D uG1, uProf, uSom0, uSom1, uSom2;
uniform mat4 uInv, uLM0, uLM1, uLM2; uniform vec3 uOjo; uniform vec4 uRes; // ancho, alto, cuadro, escala de píxel
uniform vec4 uTex; // tamaño del texel de sombra en metros y en uv, sesgo, radio de penumbra
uniform vec4 uDomo; // dirección de la muestra del cielo y su peso
uniform vec4 uCorte; uniform vec4 uLupa; uniform vec4 uFoco; // atenuación general, suelo, microscopio, sombras activas
uniform float uPega, uSilueta; uniform sampler2D uFan;

float sombra(sampler2D t, mat4 M, vec3 p, vec3 N, vec3 L, float radio, int n, vec2 giro) {
  float nl = dot(N, L); vec4 q = M * vec4(p + N * uTex.x * (1.4 + 2.2 * (1.0 - clamp(nl, 0.0, 1.0))) + L * uTex.x * 0.8, 1.0); vec3 c = q.xyz * 0.5 + 0.5;
  if (any(lessThan(c, vec3(0.002))) || any(greaterThan(c, vec3(0.998)))) return 1.0;
  // pendiente de la superficie vista desde la luz: evita rayas al muestrear lejos del punto
  vec3 X = vec3(M[0].x, M[1].x, M[2].x), Y = vec3(M[0].y, M[1].y, M[2].y), Z = vec3(M[0].z, M[1].z, M[2].z); vec3 pn = vec3(dot(X, N) / dot(X, X), dot(Y, N) / dot(Y, Y), dot(Z, N) / dot(Z, Z)); vec2 pe = -pn.xy / (abs(pn.z) < 1e-5 ? 1e-5 : pn.z);
  float a = giro.x * 6.2831, s = 0.0; mat2 R = mat2(cos(a), sin(a), -sin(a), cos(a));
#ifdef LIGERA
  for (int i = 0; i < n; i++) { float f = (float(i) + giro.y) / float(n); float an = float(i) * 2.39996; vec2 d = R * vec2(cos(an), sin(an)) * sqrt(f) * radio; vec2 u = c.xy + d; s += step(c.z + clamp(dot(d, pe), -0.004, 0.004) - uTex.y, textureLod(t, u, 0.0).r); }
#else
  for (int i = 0; i < n; i++) { float f = (float(i) + giro.y) / float(n); float an = float(i) * 2.39996; vec2 d = R * vec2(cos(an), sin(an)) * sqrt(f) * radio; vec2 u = c.xy + d; vec2 g = u * uTex.z - 0.5, w = fract(g); vec4 z = vec4(textureLod(t, (floor(g) + vec2(0.5, 0.5)) / uTex.z, 0.0).r, textureLod(t, (floor(g) + vec2(1.5, 0.5)) / uTex.z, 0.0).r, textureLod(t, (floor(g) + vec2(0.5, 1.5)) / uTex.z, 0.0).r, textureLod(t, (floor(g) + vec2(1.5, 1.5)) / uTex.z, 0.0).r); vec4 k = step(vec4(c.z + clamp(dot(d, pe), -0.004, 0.004) - uTex.y), z); s += mix(mix(k.x, k.y, w.x), mix(k.z, k.w, w.x), w.y); }
#endif
  return s / float(n);
}
float D_ggx(float nh, float a) { float a2 = a * a, d = nh * nh * (a2 - 1.0) + 1.0; return a2 / (PI * d * d); }
float V_smith(float nl, float nv, float a) { float k = a * 0.5; return 0.25 / ((nl * (1.0 - k) + k) * (nv * (1.0 - k) + k)); }
vec3 envolver(float nl, vec3 w) { vec3 x = clamp((nl + w) / (1.0 + w), 0.0, 1.0); return x * x * (3.0 - 2.0 * x) * 0.5 + x * 0.5; }
vec3 ocluir(float ao, vec3 c) { vec3 a = 2.0404 * c - 0.3324, b = -4.7951 * c + 0.6417, d = 2.7552 * c + 0.6903; return max(vec3(ao), ((ao * a + b) * ao + d) * ao); }
vec3 lampara(Mat m, vec3 N, vec3 Nr, vec3 T, vec3 V, vec3 L, vec3 color, float som) {
  float nl = dot(N, L), nv = max(dot(N, V), 0.02); vec3 H = normalize(L + V); float nh = max(dot(N, H), 0.0), vh = max(dot(V, H), 0.0);
  vec3 dif;
  if (m.piel > 0.5) { vec3 a = envolver(nl, vec3(0.06, 0.035, 0.02)), b = envolver(dot(Nr, L), m.paso); dif = vec3(b.r, mix(a.g, b.g, 0.45), mix(a.b, b.b, 0.25)); vec3 s3 = pow(vec3(som), vec3(0.78, 0.97, 1.03)); dif *= s3; }
  else { dif = envolver(nl, m.paso) * pow(vec3(som), vec3(1.0) / (1.0 + m.paso * 2.5)); if (m.piel < -0.5) dif += pow(1.0 - nv, 3.0) * 0.35 * max(nl + 0.3, 0.0) * som; }
  vec3 r = m.color * dif / PI; float cl = max(nl, 0.0); if (cl <= 0.0) return r * color;
  float F = m.f0 + (1.0 - m.f0) * pow(1.0 - vh, 5.0), a = m.rugoso * m.rugoso, e;
  if (m.fibra > 0.0) { float th = dot(T, H), sn = sqrt(max(1.0 - th * th, 0.0)); float k = 2.0 / (a * a) * 0.5; float an = pow(sn, min(k, 260.0)) * (min(k, 260.0) + 8.0) / 26.0 * smoothstep(-0.1, 0.35, nl) * 0.055; e = mix(D_ggx(nh, a) * V_smith(cl, nv, a), an, m.fibra * 0.75); }
  else if (m.piel > 0.5) { float a2 = a * 0.50; e = (D_ggx(nh, a) * 0.86 + D_ggx(nh, a2) * 0.14) * V_smith(cl, nv, a) * 0.85; }
  else e = D_ggx(nh, a) * V_smith(cl, nv, a);
  r += vec3(F * e) * cl * som;
  if (m.barniz > 0.0) { float ab = 0.030; r += vec3((0.035 + 0.965 * pow(1.0 - vh, 5.0)) * D_ggx(nh, ab + a * 0.25) * V_smith(cl, nv, ab) * m.barniz * cl * som * 0.55); }
  return r * color;
}
// Dos lóbulos primarios y uno secundario teñido, con luz que atraviesa la hebra.
vec3 cabello(vec3 c, vec3 T, vec3 V, vec3 L, vec3 color, float som, float azaroso, vec3 Nr) {
  float tl = dot(T, L), tv = dot(T, V), sl = sqrt(max(1.0 - tl * tl, 0.0)), sv = sqrt(max(1.0 - tv * tv, 0.0)); float cd = sl * sv - tl * tv; // cos(θd)
  float d1 = asin(clamp(tl, -1.0, 1.0)) + asin(clamp(tv, -1.0, 1.0)); float sh = (azaroso - 0.5) * 0.10;
  float r1 = exp(-pow((d1 + 0.10 + sh) / 0.13, 2.0)), r2 = exp(-pow((d1 - 0.14 + sh) / 0.26, 2.0)); float fr = 0.046 + 0.954 * pow(1.0 - max(0.5 * (1.0 + dot(L, V)), 0.0), 5.0);
  float tras = exp(-pow((d1 - 0.05) / 0.22, 2.0)) * pow(max(-dot(L, V), 0.0), 3.0);
  float dif = sl * (0.35 + 0.65 * clamp(dot(Nr, L) * 0.6 + 0.4, 0.0, 1.0)); vec3 r = c * dif * 0.55 + (c * 1.5 + 0.005) * r1 * 0.9 * (0.4 + fr) * sl + c * r2 * 1.5 * sl + c * tras * 3.2; return r * color * som;
}
void main() {
  ivec2 k = ivec2(gl_FragCoord.xy); float z = texelFetch(uProf, k, 0).r; vec2 uv = gl_FragCoord.xy / uRes.xy; vec3 fd = fondo(uv, uRes.x / uRes.y) * mix(1.0, 0.72, min(uFoco.z, 1.0));
  vec2 giro = fract(ico(gl_FragCoord.xy) + mod(uRes.z, 256.0) * vec2(0.7548777, 0.5698403)); vec4 h = uInv * vec4(uv * 2.0 - 1.0, z * 2.0 - 1.0, 1.0); vec3 pw = h.xyz / h.w, V = normalize(uOjo - pw);
  // el suelo es una superficie más: comparte las lecturas de sombra con el cuerpo
  bool vacio = z >= 1.0; float af = 0.0; vec3 Nq = vec3(0, 0, 1);
  if (vacio) { vec3 rd = -V; if (uFoco.y > 0.0 && rd.z < -0.001) { pw = uOjo + rd * (-uOjo.z / rd.z); af = smoothstep(1.35, 0.12, length(pw.xy)) * uFoco.y * smoothstep(0.0, 0.08, -rd.z); } }
  uvec4 g = texelFetch(uG0, k, 0); vec4 m = texelFetch(uG1, k, 0); int id = int(g.z & 4095u); uint mk = g.z >> 12u; vec3 N = deOcta((vec2(g.xy) - 32768.0) / 32767.0), T = deOcta((vec2(float(g.w & 255u), float(g.w >> 8u)) - 128.0) / 127.0);
  vec4 fi = texelFetch(uFicha, celda(id), 0) * 255.0, es = texelFetch(uEstado, celda(id), 0); int tej = int(fi.x + 0.5); float sem = fi.z / 255.0;
  if (fi.y > 8.5 && !vacio) { float d = length(uOjo - pw); pw -= V * (d < uPega * 3.0 ? d / 3.0 : uPega); }
  bool grasa = false; vec3 sep = separacion(id); bool tapa = (mk & 1u) != 0u && !vacio, macizo = tapa && !(tej == 7 || tej == 8 || tej == 13 || (tej > 14 && tej < 18) || tej == 23 || tej == 24 || tej == 32 || tej == 37); float ao = m.x;
  // en un corte, la cara interna de una pieza maciza se ilumina en el plano: queda como superficie llena
  if (macizo) { vec3 rd = -V; float q = dot(rd, uCorte.xyz); if (abs(q) > 0.02) { float t0 = (uCorte.w + dot(sep, uCorte.xyz) - dot(uOjo, uCorte.xyz)) / q; if (t0 > 0.0) pw = uOjo + rd * t0; } ao = 1.0; N = uCorte.xyz; if (tej == 26) { tej = 19; grasa = true; } } else if (tapa) ao = mix(ao, 1.0, 0.35);
  vec3 p = pw - sep; float dist = length(uOjo - pw), px = dist * uRes.w; gPx = px; vec3 Nr = N; Mat t; vec3 emis = vec3(0.0);
  bool directo = tej == 28 || tej == 40;
  if (vacio || tej == 31) { t.color = vec3(0.0); t.N = N; }
  else if (directo) { vec3 c = m.rgb * m.rgb; ao = 1.0; t.color = c; t.N = N; t.piel = 0.0; t.paso = vec3(0.12, 0.07, 0.06); t.fibra = tej == 40 ? m.a * 0.6 : 0.0; t.f0 = 0.04; t.rugoso = tej == 28 ? 0.30 : 0.50; t.barniz = tej == 28 ? 1.0 : 0.10;
#ifndef LIGERA
    if (tej == 40) { vec4 e = ruidoF(p - T * dot(p, T) * 0.8 * m.a, 5200.0), e2 = ruidoF(p, 1400.0); vec4 e3 = ruidoF(p - T * dot(p, T) * 0.9 * m.a, 15000.0); float g0 = dot(t.color, vec3(0.25, 0.6, 0.15)); t.color = max(mix(vec3(g0), t.color, 1.28), 0.0) * mix(0.62, 1.05, smoothstep(0.0, 0.5, g0));
      t.N = relieve(relieve(relieve(N, e, 0.20 * visible(5200.0, px)), e2, 0.10), e3, 0.16 * visible(15000.0, px)); t.color *= (0.80 + 0.40 * e2.x) * (0.82 + 0.36 * mix(0.5, e.x, visible(5200.0, px))) * (0.88 + 0.24 * mix(0.5, e3.x, visible(15000.0, px))); t.paso = vec3(0.24, 0.09, 0.08);
      // estrías de las fibras musculares
      if (uFoco.z > 0.5 && uFoco.z < 1.5 && m.a > 0.3 && c.r > c.g * 1.7) { float es = sin(dot(p - vec3(0.0, 0.0, 1.0), T) * 9500.0 + e2.x * 1.2); t.color *= 1.0 - 0.30 * smoothstep(0.1, 0.9, es) * (1.0 - smoothstep(0.00012, 0.00030, px)); } } else { t.f0 = 0.03; }
#endif
  }
  else if (tej == 26) { t = piel(p, N, m, px); Nr = T; }
  else t = tejido(tej, sem, p, N, T, m, px, tapa);
  if (grasa) t.color = mix(t.color, vec3(0.50, 0.37, 0.25), 0.55);
  vec3 luzK = vec3(5.05, 4.68, 4.20), luzR = vec3(3.70, 2.42, 2.34); vec3 Ns = vacio ? Nq : tej == 26 ? Nr : N;
  float s0 = 1.0, s1 = 1.0; if (uFoco.w > 0.5 && (!vacio || af > 0.0)) { int n = uDomo.w > 0.0 && !vacio ? 3 : 6; float ra = vacio ? uTex.w * 2.6 : uTex.w; s0 = sombra(uSom0, uLM0, pw, Ns, uKey, ra, n, giro); s1 = sombra(uSom1, uLM1, pw, Ns, uRim, ra, n, giro.yx); }
  if (vacio) {
    float pie = 1.0 - 0.62 * exp(-pow(length((vec2(abs(pw.x), pw.y) - vec2(0.093, -0.018)) / vec2(0.085, 0.15)), 2.0)); vec3 su = vec3(0.0145, 0.0135, 0.0132) * (uKey.z * s0 * 2.0 + uRim.z * s1 * 1.5 * vec3(1.6, 0.34, 0.36) + 0.20) * pie;
    vec3 c = mix(fd, fd * 0.35 + su, af * 0.85); if (uSilueta > 0.0) c += vec3(0.62, 0.085, 0.11) * texelFetch(uFan, k, 0).r * uSilueta; o = vec4(c * uFoco.x, 0.0); return;
  }
  if ((mk & 2u) != 0u) { ao *= 0.45; t.color *= 0.6; }
  // dentro de la lupa no llega la sombra de lo que se retiró
  bool enLupa = uLupa.w > 0.5 && length(gl_FragCoord.xy - uLupa.xy) < uLupa.z; if (enLupa) { s0 = mix(s0, 1.0, 0.85); s1 = mix(s1, 1.0, 0.85); }
  vec3 c;
  if (tej == 31) {
    vec3 cen = pw.z > 1.5 ? vec3(0.0, 0.005, 1.61) : vec3(sign(pw.x) * 0.1 * step(0.05, abs(pw.x)), 0.0, pw.z); vec3 Nh = normalize(pw - cen);
    vec3 b = mix(vec3(0.020, 0.0115, 0.0072), vec3(0.052, 0.029, 0.016), m.z) * mix(0.75, 1.25, m.y); if (id == 3106) b = vec3(0.085, 0.046, 0.029); if (id == 3105) b *= 0.35; if (id == 3104) b *= 0.7; float a = mix(0.35, 1.0, ao);
    c = cabello(b, T, V, uKey, luzK, s0 * a, m.z, Nh) + cabello(b, T, V, uRim, luzR, s1 * a, m.z, Nh) + b * irradiancia(Nh) * 2.6 * a; c += b * 2.6 * estudio(reflect(-V, normalize(Nh + N * 0.5)), 0.7) * 0.10 * a; t.N = Nh;
  } else {
    N = t.N; c = lampara(t, N, Nr, T, V, uKey, luzK, s0) + lampara(t, N, Nr, T, V, uRim, luzR, s1);
    float nv = max(dot(N, V), 0.0); vec3 oc = ocluir(ao, t.color); vec3 am = irradiancia(tej == 26 ? normalize(N + Nr) : N) * oc;
    if (uDomo.w > 0.0) { float s2 = sombra(uSom2, uLM2, pw, Ns, uDomo.xyz, 1.2 / uTex.z, 1, giro.yx); vec3 nd = tej == 26 ? Nr : N; if (enLupa) s2 = mix(s2, 1.0, 0.8); float cl = max(dot(nd, uDomo.xyz), 0.0); vec3 ce = irradiancia(uDomo.xyz) * 1.12; am = mix(am, ce * cl * s2 * 4.0 * mix(0.55, 1.0, ao) + irradiancia(nd) * t.color * 0.16, uDomo.w); }
    c += t.color * am * (tej == 26 ? vec3(1.05, 0.96, 0.92) : vec3(1.0));
    // reflejo del estudio, apagado donde la pieza está tapada
    float ru = t.rugoso, Fe = t.f0 + (max(1.0 - ru, t.f0) - t.f0) * pow(1.0 - nv, 5.0), so = clamp(pow(nv + ao, exp2(-10.0 * ru - 1.0)) - 1.0 + ao, 0.0, 1.0) * mix(0.35, 1.0, s0 * 0.6 + s1 * 0.4); vec3 R = reflect(-V, N);
    c += estudio(R, ru) * Fe * so * (t.piel < -0.5 ? 0.25 : t.piel > 0.5 ? 0.72 : 1.0); if (t.barniz > 0.0) { float Fc = 0.035 + 0.965 * pow(1.0 - nv, 5.0); c += estudio(R, 0.10) * Fc * t.barniz * so; }
    if (tej == 26) { float bor = pow(1.0 - nv, 3.5); c += vec3(0.40, 0.19, 0.17) * bor * max(dot(uRim, normalize(Nr - V * 0.6)), 0.0) * s1 * 0.55; }
    if (tej == 28 && ao > 0.0) { float pe = smoothstep(0.0, 0.0075, 1.5972 - p.z); c *= mix(0.42, 1.0, pe); }
  }
  float re = 1.0; if (tej == 26 && es.y > 0.0) { vec4 inf = texelFetch(uInfo, celda(id), 0); re = 0.62 * smoothstep(0.95, 0.10, length(p - inf.xyz) / max(inf.w, 0.001)); }
  // atenuación de lo que rodea a la pieza enfocada y realce de la señalada
  float gris = dot(c, vec3(0.25, 0.6, 0.15)); c = mix(c, mix(vec3(gris), fd * 2.0, 0.35) * 0.42, es.z); float nv2 = 1.0 - max(dot(tej == 31 ? t.N : N, V), 0.0);
  c += (vec3(0.150, 0.030, 0.034) * (0.25 + 2.6 * nv2 * nv2) * smoothstep(0.2, 0.35, es.y) + c * 0.38) * es.y * re;
  if (uLupa.w > 0.5) { float d = length(gl_FragCoord.xy - uLupa.xy) / uLupa.z; c *= mix(1.0, 0.72, smoothstep(0.86, 1.0, d) * step(d, 1.0)); }
  if (uSilueta > 0.0) c += vec3(0.62, 0.085, 0.11) * texelFetch(uFan, k, 0).r * uSilueta * 0.5;
  o = vec4(max(c, vec3(0.0)) * uFoco.x, 1.0);
}
