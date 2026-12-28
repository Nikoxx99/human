// Muestras de microscopio: el color llega por vértice en `t.color`; m.a dice cuánto sigue la fibra a T.
#ifndef LIGERA
void tejidoMicro(inout Mat t, vec3 p, vec3 N, vec3 T, vec3 c, vec4 m, float px) {
  vec4 e = ruidoF(p - T * dot(p, T) * 0.8 * m.a, 5200.0), e2 = ruidoF(p, 1400.0); vec4 e3 = ruidoF(p - T * dot(p, T) * 0.9 * m.a, 15000.0); float g0 = dot(t.color, vec3(0.25, 0.6, 0.15)); t.color = max(mix(vec3(g0), t.color, 1.28), 0.0) * mix(0.62, 1.05, smoothstep(0.0, 0.5, g0));
      t.N = relieve(relieve(relieve(N, e, 0.20 * visible(5200.0, px)), e2, 0.10), e3, 0.16 * visible(15000.0, px)); t.color *= (0.80 + 0.40 * e2.x) * (0.82 + 0.36 * mix(0.5, e.x, visible(5200.0, px))) * (0.88 + 0.24 * mix(0.5, e3.x, visible(15000.0, px))); t.paso = vec3(0.24, 0.09, 0.08);
      // estrías de las fibras musculares
      if (uFoco.z > 0.5 && uFoco.z < 1.5 && m.a > 0.3 && c.r > c.g * 1.7) { float es = sin(dot(p - vec3(0.0, 0.0, 1.0), T) * 9500.0 + e2.x * 1.2); t.color *= 1.0 - 0.30 * smoothstep(0.1, 0.9, es) * (1.0 - smoothstep(0.00012, 0.00030, px)); }
}
#endif
