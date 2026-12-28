uniform vec4 uCorte;    // plano de corte; w > 9 lo apaga
uniform vec4 uLupa;     // centro en píxeles, radio, activa
uniform float uRopa;    // la prenda está puesta: nada interior asoma por ella
uniform vec4 uMitad;    // plano x, primera capa que retira, activo, piel completa al otro lado (solo sombras)
// Devuelve la distancia al borde de la disolución; negativa si el punto ya desapareció.
float presente(vec3 p, vec4 est, vec4 info, vec4 ficha, vec2 px) {
  if (dot(p, uCorte.xyz) > uCorte.w) return -1.0;
  if (uMitad.z > 0.5 && ficha.y > uMitad.y && p.x > uMitad.x && !(uMitad.y > 8.0 && ficha.x > 31.5 && ficha.x < 32.5)) return -1.0;
  if (uMitad.w > 0.5 && ficha.y < 8.5 && p.x < uMitad.x - 0.002) return -1.0;
  if (uLupa.w > 0.5 && ficha.y > 5.5) {
    float d = length(px - uLupa.xy) / uLupa.z;
    if (d < 1.0) return -1.0;
  }
  if (uRopa > 0.5 && ficha.y > 1.5 && ficha.y < 5.5 && p.z < 0.93 && p.z > 0.70 && p.y < -0.055 && abs(p.x) < 0.075 && !(uMitad.z > 0.5 && uMitad.y < 8.0 && p.x > uMitad.x)) return -1.0;
  if (uRopa > 0.5 && ficha.y > 4.5 && ficha.y < 5.5 && p.z < 0.84 && p.z > 0.62 && p.y < 0.015 && !(uMitad.z > 0.5 && uMitad.y < 8.0 && p.x > uMitad.x)) return -1.0;
  float v = est.x; if (v > 0.997) return 1.0;
  vec3 a = p * 88.0 + sin(p.yzx * 41.0) * 1.3, b = p.zxy * 233.0 + a * 0.6; float grano = clamp(0.5 + dot(sin(a), cos(a.zxy)) * 0.26 + dot(sin(b), cos(b.zxy)) * 0.10, 0.0, 1.0);
  float frente = est.w > 0.5 ? clamp(length(p - info.xyz) / max(info.w, 0.001), 0.0, 1.0) : clamp((p.z + abs(p.x) * 0.25) / 1.8, 0.0, 1.0);
  float t = frente * 0.74 + grano * 0.24 + 0.01;
  return v - t;
}
