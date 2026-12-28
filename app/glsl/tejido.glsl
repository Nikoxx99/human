struct Mat { vec3 color; float rugoso; float f0; vec3 paso; float barniz; float fibra; vec3 N; float piel; };
// Relieve procedural a partir de un ruido con gradiente.
vec3 relieve(vec3 N, vec4 n, float k) { vec3 g = n.yzw; g -= N * dot(g, N); return normalize(N - g * k); }
float visible(float f, float px) { return 1.0 - smoothstep(0.16, 0.55, px * f); }
// Una sola ruta para todos los tejidos: la tabla fija frecuencias y colores, las lecturas de ruido son comunes
// y al final cada tejido combina lo suyo. Con una rama completa por tejido el programa tardaba quince segundos en compilar.
uniform sampler2D uTejidos;
#ifdef LIGERA
Mat tejido(int tej, float semilla, vec3 p, vec3 N, vec3 T, vec4 m, float px, bool tapa) {
  vec4 k0 = texelFetch(uTejidos, ivec2(0, tej), 0), k1 = texelFetch(uTejidos, ivec2(1, tej), 0), k7 = texelFetch(uTejidos, ivec2(7, tej), 0);
  Mat o; o.rugoso = k1.w; o.f0 = 0.04; o.paso = k7.xyz; o.barniz = 0.2; o.fibra = k7.w; o.N = N; o.piel = tej == 32 ? -1.0 : 0.0; float h = smoothstep(0.15, 0.85, m.z), s = semilla - 0.5;
  o.color = mix(k0.xyz, k1.xyz, tej < 3 ? 0.5 : h) * (1.0 + s * k0.w);
  if (tej == 4) { o.color = mix(mix(vec3(0.050, 0.0105, 0.0095), vec3(0.262, 0.0700, 0.0540), h * 0.80 + 0.14) * (1.0 + s * 0.30), mix(vec3(0.50, 0.42, 0.32), vec3(0.86, 0.81, 0.71), h), m.y); o.rugoso = 0.38; o.barniz = 0.30; }
  if (tej == 3 || tej == 5) o.color = mix(vec3(0.53, 0.45, 0.33), vec3(0.80, 0.75, 0.63), h);
  return o;
}
Mat piel(vec3 p, vec3 N, vec4 m, float px) {
  Mat o; o.piel = 1.0; o.fibra = 0.0; o.f0 = 0.028; o.barniz = 0.0; o.N = N; o.rugoso = 0.58; o.paso = vec3(0.26, 0.115, 0.075);
  vec3 c = mix(vec3(0.410, 0.232, 0.160), vec3(0.420, 0.166, 0.121), m.w * 0.58); c = mix(c, vec3(0.275, 0.205, 0.180), m.z * 0.42); o.color = mix(c, vec3(0.040, 0.026, 0.020), m.y * 0.80); return o;
}
#else
struct Dib { vec3 a; vec3 b; vec4 e1; vec4 e2; vec2 fbm3; vec2 fbm4; vec3 c1; vec2 c2; vec2 v1; vec2 v2; };
Mat tejido(int tej, float semilla, vec3 p, vec3 N, vec3 T, vec4 m, float px, bool tapa) {
  Mat o; o.color = vec3(0.5); o.rugoso = 0.45; o.f0 = 0.04; o.paso = vec3(0.10, 0.05, 0.04); o.barniz = 0.0; o.fibra = 0.0; o.N = N; o.piel = 0.0;
  // e1, e2: frecuencia, estiramiento a lo largo de la fibra, fuerza; c1: frecuencia, aplanado, desfase
  Dib d; d.a = vec3(0.4); d.b = vec3(0.6); d.e1 = vec4(0.0); d.e2 = vec4(0.0); d.fbm3 = vec2(0.0); d.fbm4 = vec2(0.0); d.c1 = vec3(0.0); d.c2 = vec2(0.0); d.v1 = vec2(0.0); d.v2 = vec2(0.0);
  float s = semilla - 0.5, ks = 0.0; float cerca = 1.0 - smoothstep(0.00003, 0.00020, px);
  // la tabla de tejidos trae frecuencias, colores y brillo
  vec4 k0 = texelFetch(uTejidos, ivec2(0, tej), 0), k1 = texelFetch(uTejidos, ivec2(1, tej), 0), k2 = texelFetch(uTejidos, ivec2(2, tej), 0), k3 = texelFetch(uTejidos, ivec2(3, tej), 0);
  vec4 k4 = texelFetch(uTejidos, ivec2(4, tej), 0), k5 = texelFetch(uTejidos, ivec2(5, tej), 0), k6 = texelFetch(uTejidos, ivec2(6, tej), 0), k7 = texelFetch(uTejidos, ivec2(7, tej), 0);
  d.a = k0.xyz; ks = k0.w; d.b = k1.xyz; o.rugoso = k1.w; d.e1.xyz = k2.xyz; o.f0 = k2.w; d.e2.xyz = k3.xyz; o.barniz = k3.w; d.fbm3 = k4.xy; d.fbm4 = k4.zw; d.v1 = k5.xy; d.v2 = k5.zw; d.c1 = vec3(k6.xy, 0.0); d.c2 = k6.zw; o.paso = k7.xyz; o.fibra = k7.w;
  if (tej == 4) d.fbm3.y = semilla * 30.0; if (tej == 32) o.piel = -1.0;
  if (tapa) d.c1 = tej == 4 ? vec3(900.0, 1.0, semilla) : tej == 0 ? vec3(620.0, 0.0, 0.0) : d.c1;
  // lecturas comunes
  float pt = dot(p, T), n1 = fbm(p * 55.0), n3 = 0.0, n4 = 0.0, r1 = 1.0, r2 = 1.0, vis2 = visible(d.v2.x, px); vec4 e1 = vec4(0.5, vec3(0.0)), e2 = e1; vec3 c1 = vec3(0.0, 1.0, 0.5), c2 = c1;
  if (d.fbm3.x > 0.0) n3 = fbm(p * d.fbm3.x + d.fbm3.y);
  if (d.fbm4.x > 0.0) n4 = fbm(p * d.fbm4.x + d.fbm4.y);
  if (d.v1.x > 0.0) r1 = abs(ruido(p * d.v1.x + d.v1.y) - 0.5);
  if (d.v2.x > 0.0) r2 = abs(ruido(p * d.v2.x + d.v2.y) - 0.5);
  if (d.c1.x > 0.0) c1 = celdas((p - T * pt * d.c1.y) * d.c1.x + d.c1.z);
  if (d.c2.x > 0.0) c2 = celdas(p * d.c2.x + d.c2.y);
  if (d.e1.x > 0.0) { e1 = ruidoF(p - T * pt * d.e1.y, d.e1.x); o.N = relieve(o.N, e1, d.e1.z * visible(d.e1.x, px)); }
  if (d.e2.x > 0.0) { e2 = ruidoF(p - T * pt * d.e2.y, d.e2.x); o.N = relieve(o.N, e2, d.e2.z * visible(d.e2.x, px)); }
  float q = n1, h = m.z;
  if (tej == 0) q = smoothstep(0.25, 0.72, n1 * 0.6 + n4 * 0.4); else if (tej == 9) q = 0.5 * n1 + 0.5 * e1.x; else if (tej == 13) q = n3 * 0.6 + c1.z * 0.4; else if (tej == 15) q = n1 * 0.6 + e1.x * 0.4;
  else if (tej == 18 || tej == 19) q = smoothstep(0.02, 0.20, c1.y - c1.x) * 0.7 + c1.z * 0.3; else if (tej == 27) q = smoothstep(0.24, 0.12, h);
  o.color = mix(d.a, d.b, q) * (1.0 + s * ks);
  if (tej == 4) {
    h = clamp(0.5 + (h - 0.5) * (1.0 + 0.7 * cerca), 0.0, 1.0); float t = m.y;
    vec3 a = vec3(0.050, 0.0105, 0.0095), b = vec3(0.262, 0.0700, 0.0540); vec3 c = mix(a, b, smoothstep(0.12, 0.92, h * 0.80 + n3 * 0.30)); c *= 1.0 + s * 0.30; c = mix(c, c * vec3(1.05, 0.72, 0.78), smoothstep(0.4, 0.7, n3) * 0.5);
    // hebras claras de tejido conectivo entre los haces
    float con = smoothstep(0.70, 0.92, m.w) * smoothstep(0.55, 0.80, h); c = mix(c, vec3(0.52, 0.33, 0.27), con * mix(0.55, 0.38, cerca)); c *= 1.0 - cerca * 0.34 * smoothstep(0.34, 0.12, h);
    vec3 te = mix(vec3(0.50, 0.42, 0.32), vec3(0.86, 0.81, 0.71), smoothstep(0.18, 0.82, h)); o.color = mix(c, te, t);
    o.rugoso = mix(0.40, 0.34, t) + (h - 0.5) * 0.08; o.barniz = mix(0.34, 0.22, t); o.fibra = 1.0; o.paso = mix(vec3(0.20, 0.035, 0.03), vec3(0.16, 0.12, 0.09), t);
    if (tapa) { o.color = mix(vec3(0.50, 0.26, 0.21), vec3(0.24, 0.024, 0.020) * (0.8 + c1.z * 0.6), smoothstep(0.03, 0.12, c1.y - c1.x)); o.fibra = 0.0; }
  } else if (tej == 3 || tej == 5) {
    bool li = tej == 3; o.color = mix(li ? vec3(0.50, 0.41, 0.29) : vec3(0.56, 0.49, 0.38), li ? vec3(0.76, 0.69, 0.56) : vec3(0.84, 0.80, 0.70), smoothstep(0.2, 0.8, h)) * (1.0 + s * 0.10); o.rugoso = 0.36; o.barniz = 0.22; o.fibra = 0.8; o.paso = vec3(0.16, 0.12, 0.09);
  } else if (tej == 0) {
    o.color = mix(o.color, vec3(0.46, 0.27, 0.17), smoothstep(0.60, 0.80, n3) * 0.30); o.color *= 1.0 - smoothstep(0.24, 0.10, e2.x) * visible(520.0, px) * 0.24; o.color *= 1.0 - (1.0 - m.x) * vec3(0.10, 0.22, 0.34); o.rugoso = 0.50 - n4 * 0.10;
    if (tapa) { o.color = mix(vec3(0.62, 0.48, 0.32), vec3(0.20, 0.035, 0.028), smoothstep(0.02, 0.24, c1.y - c1.x) * 0.8); o.rugoso = 0.6; }
  } else if (tej == 1) o.color *= 0.90 + 0.18 * e1.x;
  else if (tej == 10) { float v = smoothstep(0.075, 0.0, r1) * visible(300.0, px) + 0.6 * smoothstep(0.05, 0.0, r2) * visible(700.0, px); o.color = mix(o.color, vec3(0.34, 0.045, 0.045), v * 0.55 * smoothstep(0.35, 0.8, m.x)); o.color *= mix(vec3(0.60, 0.34, 0.32), vec3(1.0), smoothstep(0.15, 0.75, m.x)); }
  else if (tej == 13) { o.color = mix(o.color, vec3(0.23, 0.10, 0.11), smoothstep(0.10, 0.02, c1.y - c1.x) * 0.55); o.color = mix(o.color, vec3(0.34, 0.13, 0.13), smoothstep(0.12, 0.0, c2.y - c2.x) * visible(420.0, px) * 0.35); o.color = mix(o.color, vec3(0.10, 0.075, 0.08), smoothstep(0.62, 0.82, n4) * 0.35); }
  else if (tej == 14) o.color *= 0.86 + 0.22 * smoothstep(0.02, 0.22, c1.y - c1.x) * visible(620.0, px);
  else if (tej == 15) { float gr = smoothstep(0.52, 0.70, n3 + (1.0 - m.x) * 0.30 - 0.10); o.color = mix(o.color, vec3(0.56, 0.355, 0.175), gr * 0.66); o.color = mix(o.color, vec3(0.13, 0.02, 0.04), smoothstep(0.045, 0.0, r1) * 0.5); }
  else if (tej == 16) o.color = mix(o.color, vec3(0.33, 0.040, 0.038), (smoothstep(0.055, 0.0, r1) + 0.5 * smoothstep(0.05, 0.0, r2) * vis2) * 0.50);
  else if (tej == 21) o.color = mix(o.color, vec3(0.12, 0.01, 0.015), smoothstep(0.05, 0.0, r1) * 0.4);
  else if (tej == 27) o.color = mix(o.color, vec3(0.78, 0.72, 0.64), smoothstep(0.90, 0.97, h));
  else if (tej == 32) {
    // pretina acanalada, dobladillo y costuras, medidos en metros sobre el cuerpo
    float u = (abs(N.y) > abs(N.x) ? p.x : p.y), pre = smoothstep(0.9215, 0.9221, p.z), ve = visible(700.0, px); vec2 w = vec2(dot(p, vec3(0.7, 0.7, 0.0)), p.z) * 7461.0; o.color *= 1.0 + sin(w.x) * sin(w.y) * 0.35 * visible(1900.0, px) * (1.0 - pre);
    float surco = exp(-pow((p.z - 0.9215) / 0.0006, 2.0)) + 0.7 * exp(-pow((p.z - 0.7815) / 0.0005, 2.0)) + 0.8 * exp(-pow((abs(p.x) - 0.034 - (p.z - 0.80) * 0.16) / 0.0006, 2.0)) * step(p.y, -0.03) * (1.0 - pre);
    float hil = max(exp(-pow((p.z - 0.9195) / 0.00036, 2.0)), max(exp(-pow((p.z - 0.7800) / 0.00036, 2.0)), exp(-pow((p.z - 0.7765) / 0.00036, 2.0)))) * smoothstep(-0.35, 0.15, sin(u * 2100.0));
    o.color *= mix(1.0, 0.80, pre); o.color *= 1.0 - surco * 0.70 * ve; o.color = mix(o.color, vec3(0.115, 0.118, 0.120), hil * 0.75 * ve);
    o.N = normalize(o.N + vec3(0, 0, 1) * (cos(p.z * 5200.0) * 0.22 * pre * visible(800.0, px) + clamp((p.z - 0.9215) / 0.0008, -1.0, 1.0) * exp(-pow((p.z - 0.9215) / 0.0012, 2.0)) * 0.7 * ve));
  }
  return o;
}
float elipse(vec3 p, vec3 c, vec3 r) { return length((p - c) / r); }
Mat piel(vec3 p, vec3 N, vec4 m, float px) {
  Mat o; o.piel = 1.0; o.fibra = 0.0; o.f0 = 0.028; o.barniz = 0.0; vec3 a = vec3(abs(p.x), p.yz); float vena = m.z, rosa = m.w, pelo = m.y;
  float g1 = fbm(p * 14.0), g2 = fbm(p * 60.0 + 3.0), g3 = ruido(p * 420.0);
  float g5 = fbm(p * 7.0 + 11.0); vec3 c = vec3(0.468, 0.276, 0.192) * (0.80 + 0.34 * g1); c = mix(c, c * vec3(1.12, 0.80, 0.74), smoothstep(0.35, 0.70, g2) * 0.42); c = mix(c, c * vec3(0.90, 0.94, 0.90), smoothstep(0.45, 0.70, g5) * 0.45);
  c *= 0.95 + 0.10 * g3;
  c = mix(c, vec3(0.450, 0.178, 0.130), rosa * 0.58);
  // palmas y plantas más claras; codos, rodillas y nudillos más oscuros los trae el canal rosa
  c = mix(c, vec3(0.275, 0.205, 0.180), vena * 0.52 * (0.6 + 0.4 * g2));
  float barba = smoothstep(1.565, 1.545, p.z) * smoothstep(1.462, 1.490, p.z) * smoothstep(-0.005, -0.040, p.y) * smoothstep(0.074, 0.060, a.x); barba *= 1.0 - smoothstep(0.030, 0.018, length((a - vec3(0.050, -0.070, 1.562)) * vec3(1.0, 0.7, 1.0))) * 0.6;
  // labios
  float lx = a.x / 0.0275; float lz = p.z - (1.5322 + 0.0012 * lx * lx); float frente = smoothstep(-0.070, -0.082, p.y);
  float sup = 0.0086 * (1.0 - lx * lx) * (1.0 - 0.20 * exp(-lx * lx * 60.0)), inf = 0.0110 * pow(max(1.0 - lx * lx, 0.0), 0.75);
  float labio = frente * step(lx, 1.0) * (lz > 0.0 ? smoothstep(sup + 0.0012, sup - 0.0010, lz) : smoothstep(inf + 0.0018, inf - 0.0012, -lz));
  barba *= 1.0 - labio; c = mix(c, vec3(0.345, 0.118, 0.090) * (0.9 + 0.2 * g3), labio * 0.80);
  float hilo = smoothstep(0.0011, 0.0, abs(lz)) * frente * step(lx, 1.04); c *= 1.0 - hilo * 0.32;
  float are = length((a - vec3(0.114, -0.098, 1.279)) * vec3(1.0, 0.4, 1.0)); float ar = smoothstep(0.0135, 0.0105, are + (g2 - 0.5) * 0.004); c = mix(c, vec3(0.215, 0.080, 0.056), ar * 0.72);
  float punto = smoothstep(0.55, 0.2, celdas(p * 1150.0).x) * visible(620.0, px);
  c = mix(c, c * mix(vec3(0.62, 0.60, 0.62), vec3(0.30, 0.26, 0.25), punto), barba * 0.42);
  c = mix(c, vec3(0.040, 0.026, 0.020), smoothstep(0.0, 1.0, pelo) * 0.80);
  // lunares
  vec3 l = celdas(p * 19.0 + 2.7); float lu = smoothstep(0.030, 0.016, l.x) * step(0.72, l.z) * (1.0 - labio); c = mix(c, vec3(0.105, 0.040, 0.024), lu * 0.75);
  o.color = c;
  // poros y líneas finas
  float v1 = visible(1500.0, px), v2 = visible(3600.0, px); vec4 e1 = ruidoF(p, 1500.0), e2 = ruidoF(labio > 0.1 ? p * vec3(0.7, 0.06, 0.08) : p, 3600.0), e3 = ruidoF(p, 420.0); vec3 po = celdas(p * 1700.0);
  float linea = smoothstep(0.02, 0.13, po.y - po.x); o.color *= 1.0 - (1.0 - linea) * 0.10 * v1;
  float dorso = 1.0 - smoothstep(0.3, 0.8, rosa) * 0.4;
  o.N = relieve(relieve(relieve(N, e1, 0.13 * v1 * dorso), e2, mix(0.10, 0.30, labio) * v2), e3, 0.036);
  float tz = smoothstep(0.045, 0.0, a.x) * smoothstep(1.52, 1.56, p.z) * smoothstep(-0.05, -0.08, p.y);
  o.rugoso = mix(0.61, 0.50, tz) - labio * 0.16 + (g3 - 0.5) * 0.12 + (g5 - 0.5) * 0.10; o.rugoso = mix(o.rugoso, 0.62, pelo * 0.6);
  o.paso = vec3(0.26, 0.115, 0.075); return o;
}
#endif
