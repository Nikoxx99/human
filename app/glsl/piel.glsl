// Piel completa: tono por zonas, poros, pliegues, labios y uñas.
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
