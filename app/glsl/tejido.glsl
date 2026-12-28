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
  if (tej == 4) {
    float t = m.y * m.y;
    o.color = mix(o.color, k7.xyz * (0.74 + 0.52 * h), t);
    o.paso = mix(k1.xyz * 0.65, k7.xyz * 0.24, t);
  }
  return o;
}
Mat piel(vec3 p, vec3 N, vec4 m, float px) {
  Mat o; o.piel = 1.0; o.fibra = 0.0; o.f0 = 0.028; o.barniz = 0.0; o.N = N; o.rugoso = 0.58; o.paso = vec3(0.26, 0.115, 0.075);
  vec3 c = mix(vec3(0.410, 0.232, 0.160), vec3(0.420, 0.166, 0.121), m.w * 0.58); c = mix(c, vec3(0.275, 0.205, 0.180), m.z * 0.42); o.color = mix(c, vec3(0.040, 0.026, 0.020), m.y * 0.80); return o;
}
#else
Mat tejido(int tej, float semilla, vec3 p, vec3 N, vec3 T, vec4 m, float px, bool tapa) {
  vec4 k0 = texelFetch(uTejidos, ivec2(0, tej), 0), k1 = texelFetch(uTejidos, ivec2(1, tej), 0);
  vec4 k2 = texelFetch(uTejidos, ivec2(2, tej), 0), k3 = texelFetch(uTejidos, ivec2(3, tej), 0);
  vec4 k4 = texelFetch(uTejidos, ivec2(4, tej), 0), k5 = texelFetch(uTejidos, ivec2(5, tej), 0);
  vec4 k6 = texelFetch(uTejidos, ivec2(6, tej), 0), k7 = texelFetch(uTejidos, ivec2(7, tej), 0);
  Mat o; o.rugoso = k1.w; o.f0 = k2.w; o.paso = k7.xyz; o.barniz = k3.w;
  o.fibra = k7.w; o.N = N; o.piel = tej == 32 ? -1.0 : 0.0;
  bool fibroso = tej >= 3 && tej <= 5;
  bool red = tej != 0 && tej != 4;
  float h = m.z, s = 1.0 + (semilla - 0.5) * k0.w;
  // Skip invisible scales and avoid projecting world positions onto quantized tangents.
  float n1 = fibroso ? 0.5 : fbm(p * 55.0);
  float n3 = k4.x > 0.0 ? fbm(p * k4.x + (tej == 4 ? semilla * 30.0 : k4.y)) : 0.5;
  float n4 = k4.z > 0.0 && tej != 4 ? fbm(p * k4.z + k4.w) : 0.5;
  float vis1 = visible(k5.x, px), vis2 = visible(k5.z, px);
  float r1 = 1.0, r2 = 1.0;
  if (red && k5.x > 0.0 && vis1 > 0.0) r1 = abs(ruido(p * k5.x + k5.y) - 0.5);
  if (red && k5.z > 0.0 && vis2 > 0.0) r2 = abs(ruido(p * k5.z + k5.w) - 0.5);
  vec3 c1 = vec3(0.0, 1.0, 0.5), c2 = c1;
  float vc = visible(k6.x, px), vc2 = visible(k6.z, px);
  if ((red || tapa) && k6.x > 0.0 && vc > 0.0) {
    // Limb bundles run mainly along the long axis. A transverse slice still
    // samples both short axes, with no dependence on the hidden back face.
    vec3 local = p;
    if (tej == 4 && m.w > 0.5) local.z *= k6.y;
    c1 = celdas(local * k6.x + semilla);
  }
  if (k6.z > 0.0 && vc2 > 0.0) c2 = celdas(p * k6.z + k6.w);
  float borde = c1.y - c1.x;
  vec4 e1 = vec4(0.5, vec3(0.0)), e2 = e1;
  float v1 = visible(k2.x, px), v2 = visible(k3.x, px);
  if (tej != 4 && k2.x > 0.0 && v1 > 0.0) {
    e1 = ruidoF(p, k2.x);
    e1.yzw -= T * (dot(e1.yzw, T) * k2.y);
    o.N = relieve(o.N, e1, k2.z * v1);
  }
  if (tej != 4 && k3.x > 0.0 && v2 > 0.0) {
    e2 = ruidoF(p, k3.x);
    e2.yzw -= T * (dot(e2.yzw, T) * k3.y);
    o.N = relieve(o.N, e2, k3.z * v2);
  }
  float q = n1;
  if (fibroso) q = smoothstep(0.13, 0.87, h + (n3 - 0.5) * 0.22);
  else if (tej == 0) q = smoothstep(0.25, 0.72, n1 * 0.6 + n4 * 0.4);
  else if (tej == 9 || tej == 15) q = mix(n1, e1.x, 0.45 * v1);
  else if (tej == 13) q = mix(n3, c1.z, 0.36 * vc);
  else if (tej == 18 || tej == 19) q = mix(n1, smoothstep(0.02, 0.20, borde) * 0.7 + c1.z * 0.3, vc);
  else if (tej == 27) q = 1.0 - smoothstep(0.12, 0.24, h);
  o.color = mix(k0.xyz, k1.xyz, q) * s;
  if (tej == 4) {
    float t = m.y * m.y;
    float con = smoothstep(0.72, 0.94, m.w) * smoothstep(0.55, 0.82, h);
    o.color = mix(o.color, k5.xyz, con * 0.36);
    o.color = mix(o.color, k7.xyz * (0.74 + 0.52 * q), t);
    o.rugoso = mix(o.rugoso, k4.z, t) + (0.5 - h) * 0.065;
    o.barniz = mix(o.barniz, k4.w, t);
    o.paso = mix(k2.xyz, k3.xyz, t);
    if (tapa) {
      float septo = (1.0 - smoothstep(0.015, 0.115, borde)) * vc;
      vec3 haz = mix(k0.xyz, k1.xyz, 0.55 + (n3 - 0.5) * 0.5 + (c1.z - 0.5) * vc * 0.38);
      o.color = mix(haz * s, k5.xyz, 0.09 + septo * 0.46);
      o.color = mix(o.color, k7.xyz, t * 0.67);
    }
  } else if (tej == 0) {
    o.color *= 1.0 - (1.0 - m.x) * vec3(0.10, 0.22, 0.34);
    o.color = mix(o.color, k0.xyz, smoothstep(0.57, 0.79, n3) * 0.35);
    o.color *= 1.0 - (1.0 - smoothstep(0.09, 0.27, e2.x)) * v2 * 0.34;
    o.rugoso += (0.5 - n4) * 0.15;
    if (tapa) {
      float interior = smoothstep(k5.w * 0.45, k5.w * 1.40, m.w + (n3 - 0.5) * 0.08);
      float poro = smoothstep(0.02, 0.24, borde + (n4 - 0.5) * 0.22);
      o.color = mix(o.color, k5.xyz * (0.55 + n3), interior * mix(0.53, poro, vc));
    }
  } else if (tej == 1) o.color *= 1.0 + (e1.x - 0.5) * v1 * 0.21;
  else if (tej == 13) {
    float septo = (1.0 - smoothstep(0.015, 0.11, borde)) * vc;
    float lobulo = (1.0 - smoothstep(0.0, 0.13, c2.y - c2.x)) * vc2;
    o.color *= 1.0 - 0.23 * septo - 0.14 * lobulo - 0.23 * smoothstep(0.59, 0.80, n4);
  } else if (tej == 14) {
    o.color *= 1.0 + (smoothstep(0.02, 0.22, borde) - 0.56) * vc * 0.20;
  } else if (tej == 10 || tej == 15 || tej == 16 || tej == 21) {
    float v = (1.0 - smoothstep(0.0, 0.065, r1)) * vis1
            + (1.0 - smoothstep(0.0, 0.052, r2)) * vis2 * 0.55;
    if (tej == 10) o.color *= mix(vec3(0.60, 0.34, 0.32), vec3(1.0), smoothstep(0.15, 0.75, m.x));
    if (tej == 15 && !tapa) {
      float gr = smoothstep(0.52, 0.70, n3 + (1.0 - m.x) * 0.30 - 0.10);
      o.color = mix(o.color, vec3(0.56, 0.355, 0.175), gr * 0.66);
    }
    o.color *= 1.0 - vec3(0.16, 0.48, 0.45) * v;
  }
  else if (tej == 27) o.color = mix(o.color, vec3(0.78, 0.72, 0.64), smoothstep(0.90, 0.97, h));
  else if (tej == 32) {
    // pretina acanalada, dobladillo y costuras, medidos en metros sobre el cuerpo
    float u = (abs(N.y) > abs(N.x) ? p.x : p.y), pre = smoothstep(0.9215, 0.9221, p.z), ve = visible(700.0, px); vec2 w = vec2(dot(p, vec3(0.7, 0.7, 0.0)), p.z) * 7461.0; o.color *= 1.0 + sin(w.x) * sin(w.y) * 0.35 * visible(1900.0, px) * (1.0 - pre);
    float surco = exp(-pow((p.z - 0.9215) / 0.0006, 2.0)) + 0.7 * exp(-pow((p.z - 0.7815) / 0.0005, 2.0)) + 0.8 * exp(-pow((abs(p.x) - 0.034 - (p.z - 0.80) * 0.16) / 0.0006, 2.0)) * step(p.y, -0.03) * (1.0 - pre);
    float hil = max(exp(-pow((p.z - 0.9195) / 0.00036, 2.0)), max(exp(-pow((p.z - 0.7800) / 0.00036, 2.0)), exp(-pow((p.z - 0.7765) / 0.00036, 2.0)))) * smoothstep(-0.35, 0.15, sin(u * 2100.0));
    o.color *= mix(1.0, 0.80, pre); o.color *= 1.0 - surco * 0.70 * ve; o.color = mix(o.color, vec3(0.115, 0.118, 0.120), hil * 0.75 * ve);
    o.N = normalize(o.N + vec3(0, 0, 1) * (cos(p.z * 5200.0) * 0.22 * pre * visible(800.0, px) + clamp((p.z - 0.9215) / 0.0008, -1.0, 1.0) * exp(-pow((p.z - 0.9215) / 0.0012, 2.0)) * 0.7 * ve));
  }
  if (tapa && tej < 26) {
    // A fresh cut scatters more broadly than the intact glossy membrane.
    o.fibra = 0.0;
    o.barniz *= 0.35;
    o.rugoso = min(o.rugoso + 0.115, 0.65);
    if (tej >= 7) {
      float grano = (n1 - 0.5) * 0.54 + (e1.x - 0.5) * v1 * 0.36;
      o.color *= vec3(1.12, 0.88, 0.87) + grano;
      o.color = mix(o.color, k1.xyz, (1.0 - smoothstep(0.035, 0.19, m.w)) * 0.44);
    }
  }
  return o;
}
//@ piel
#endif
