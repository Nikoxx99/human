// Piel completa: tono por zonas, poros, pliegues, labios y uñas.
float elipse(vec3 p, vec3 c, vec3 r) { return length((p - c) / r); }
Mat piel(vec3 p, vec3 N, vec4 m, float px) {
  Mat o; o.piel = 1.0; o.fibra = 0.0; o.f0 = 0.028; o.barniz = 0.0; vec3 a = vec3(abs(p.x), p.yz); float vena = m.z, rosa = m.w, pelo = m.y;
  float g1 = ruido(p * 14.0), g5 = ruido(p * 7.0 + 11.0);
  float g2 = mix(ruido(p * 60.0 + 3.0), ruidoF(p, 143.0).x, 0.38);
  vec4 grain = ruidoF(p, 417.0);
  float g3 = mix(0.5, grain.x, visible(417.0, px));
  vec3 c = vec3(0.468, 0.276, 0.192) * (0.87 + 0.20 * g1);
  c *= mix(vec3(1.0), vec3(1.04, 0.935, 0.915), smoothstep(0.27, 0.78, g2));
  c *= (0.965 + 0.07 * g3) * (1.0 - smoothstep(0.4, 0.8, g5) * 0.035);
  c = mix(c, vec3(0.450, 0.178, 0.130), rosa * 0.58);
  // palmas y plantas más claras; codos, rodillas y nudillos más oscuros los trae el canal rosa
  c = mix(c, vec3(0.275, 0.205, 0.180), vena * 0.52 * (0.6 + 0.4 * g2));
  float barba = smoothstep(1.565, 1.545, p.z) * smoothstep(1.462, 1.490, p.z) * smoothstep(-0.005, -0.040, p.y) * smoothstep(0.074, 0.060, a.x); barba *= 1.0 - smoothstep(0.030, 0.018, length((a - vec3(0.050, -0.070, 1.562)) * vec3(1.0, 0.7, 1.0))) * 0.6; barba *= 1.0 - uCuerpo;
  // labios
  float lx = a.x / 0.0275; float lz = p.z - (1.5322 + 0.0012 * lx * lx); float frente = smoothstep(-0.070, -0.082, p.y);
  float sup = (0.0086 + 0.0010 * uCuerpo) * (1.0 - lx * lx) * (1.0 - 0.20 * exp(-lx * lx * 60.0)), inf = (0.0110 + 0.0008 * uCuerpo) * pow(max(1.0 - lx * lx, 0.0), 0.75);
  float labio = frente * (1.0 - smoothstep(0.74, 1.0, lx)) *
    (1.0 - smoothstep(-0.0013, 0.0017, abs(lz) - (lz > 0.0 ? sup : inf) + (g3 - 0.5) * 0.0007));
  barba *= 1.0 - labio;
  float lower = 1.0 - smoothstep(-0.003, 0.001, lz);
  vec3 vermilion = mix(vec3(0.335, 0.105, 0.085), vec3(0.446, 0.149, 0.122), lower) * mix(vec3(1.0), vec3(1.10, 0.90, 0.95), uCuerpo);
  c = mix(c, vermilion * (0.90 + 0.2 * g3), labio * 0.84);
  float seam = lz + 0.00046 * exp(-lx * lx * 28.0) + (g3 - 0.5) * 0.0004;
  float hilo = (1.0 - smoothstep(0.0, 0.0011 + px * 0.32, abs(seam))) * frente * (1.0 - smoothstep(0.76, 1.02, lx));
  c *= 1.0 - hilo * 0.39;
  // Warm lid margins follow the canthi. The caruncle has its own wet surface.
  float eye = (a.x - 0.0305) / 0.014;
  float lid = p.z - 1.5902 - 0.0011 * eye;
  float rim = abs(lid) - 0.00645 * (1.0 - eye * eye);
  float socket = (1.0 - smoothstep(1.0, 1.15, abs(eye))) * (1.0 - smoothstep(-0.073, -0.062, p.y));
  float water = socket * (1.0 - smoothstep(0.0004, 0.0022, abs(rim)));
  float tear = socket * smoothstep(0.88, 0.99, rosa) * (1.0 - smoothstep(0.005, 0.007, abs(lid)));
  c = mix(c, vec3(0.43, 0.158, 0.123), water * 0.53);
  c = mix(c, vec3(0.545, 0.285, 0.235), tear * 0.85);
  o.barniz = 0.23 * water + 0.63 * tear + 0.08 * lower * labio;
  float are = length((a - vec3(0.114, -0.098, 1.279)) * vec3(1.0, 0.4, 1.0)); float ar = smoothstep(0.0135, 0.0105, are + (g2 - 0.5) * 0.004); c = mix(c, vec3(0.215, 0.080, 0.056), ar * 0.72 * (1.0 - uCuerpo));
  float punto = 0.0;
  if (barba > 0.0 && px < 0.00052)
    punto = (1.0 - smoothstep(0.18, 0.49, celdas(p * 1137.0 + grain.yzw * 0.19).x)) * visible(1060.0, px);
  c = mix(c, c * mix(vec3(0.62, 0.60, 0.62), vec3(0.30, 0.26, 0.25), punto), barba * 0.42);
  float nape = smoothstep(0.004, 0.03, p.y);
  float roots = mix(smoothstep(1.565, 1.585, p.z), smoothstep(1.545, 1.569, p.z), nape);
  c = mix(c, vec3(0.040, 0.026, 0.020), smoothstep(0.0, 1.0, pelo) * 0.80 * roots);
  // lunares
  vec3 l = celdas(p * 19.0 + 2.7); float lu = (1.0 - smoothstep(0.016, 0.034, l.x)) * smoothstep(0.69, 0.77, l.z) * (1.0 - labio); c = mix(c, vec3(0.105, 0.040, 0.024), lu * 0.63 * visible(300.0, px));
  o.color = c;
  // poros y líneas finas
  vec3 slope = grain.yzw * (0.034 * visible(417.0, px));
  if (px < 0.00045) {
    // Independent scales and a low frequency offset break the volume's 16-cell tile.
    vec3 uv = p + vec3(g2, g1, g5) * 0.0026;
    vec4 e1 = ruidoF(uv, 1373.0);
    float v1 = visible(1373.0, px);
    float pit = 1.0 - smoothstep(0.16, 0.43, e1.x);
    slope += e1.yzw * (0.068 + 0.061 * pit) * v1;
    o.color *= 1.0 - pit * v1 * 0.049;
    if (px < 0.00024) {
      vec4 fine = ruidoF(uv.zxy + grain.yzw * 0.00012, 2341.0);
      slope += fine.zwy * 0.095 * visible(2341.0, px);
    }
    if (labio > 0.0) {
      vec4 furrow = ruidoF(vec3(p.x * (1.0 + lz * 5.0), p.y * 0.17, p.z * 0.14), 1240.0);
      slope = mix(slope, furrow.yzw * vec3(0.17, 0.03, 0.04) * visible(1240.0, px), labio * 0.78);
    }
  }
  // Two transverse flexion creases and the arc around the thenar eminence.
  if (a.x > 0.222 && a.x < 0.32 && p.z > 0.762 && p.z < 0.842 && N.y < -0.32) {
    vec2 h = (a.xz - vec2(0.270, 0.802)) * 1000.0;
    float x = h.x, y = h.y;
    float palm = smoothstep(0.32, 0.80, -N.y) * visible(520.0, px);
    vec3 line = vec3(y + 14.0 - 0.16*x + 0.006*x*x,
                     y + 2.0 + 0.25*x - 0.003*x*x,
                     x - 9.0 - 0.018*y*y + 0.17*y) + (g3 - 0.5) * 0.95;
    vec3 ends = vec3(x + 13.0, x - 3.0, y - 8.0);
    vec3 strength = (1.0 - smoothstep(vec3(12.0), vec3(31.0, 32.0, 29.0), abs(ends))) * palm;
    vec3 band = exp(-line * line) * strength;
    vec3 slopeLine = band * line;
    slope.xz += 0.34 * vec2(sign(p.x) * (slopeLine.z + dot(slopeLine.xy, vec2(-0.16 + 0.012*x, 0.25 - 0.006*x))),
                            slopeLine.x + slopeLine.y + (0.17 - 0.036*y)*slopeLine.z);
    o.color *= 1.0 - 0.085 * dot(band, vec3(1.0));
  }
  o.N = relieve(N, vec4(0.0, slope), (1.0 - 0.8 * tear) * (1.0 - rosa * 0.23));
  float tz = smoothstep(0.045, 0.0, a.x) * smoothstep(1.52, 1.56, p.z) * smoothstep(-0.05, -0.08, p.y);
  o.rugoso = mix(0.61, 0.50, tz) - labio * 0.15 + (g3 - 0.5) * 0.11 + (g5 - 0.5) * 0.06;
  o.rugoso = mix(o.rugoso - water * 0.08, 0.29, tear);
  o.rugoso = mix(o.rugoso, 0.62, pelo * 0.6);
  o.paso = vec3(0.26, 0.115, 0.075); return o;
}
