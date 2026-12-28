uniform vec3 uKey, uRim, uFill;      // direcciones hacia cada luz, en el mundo
uniform vec3 uDer, uArr, uAtras;     // ejes de la cámara
// Entorno de estudio: domo casi negro, una ventana grande, una tira carmesí y otra blanca.
vec3 estudio(vec3 d, float ru) {
  float y = dot(d, vec3(0, 0, 1)); vec3 v = vec3(dot(d, uDer), dot(d, uArr), dot(d, uAtras));
  vec3 c = mix(vec3(0.034, 0.030, 0.031), vec3(0.108, 0.102, 0.096), smoothstep(-0.7, 0.9, y));
  float b = mix(0.05, 0.75, ru);
  vec3 k = vec3(dot(uKey, uDer), dot(uKey, uArr), dot(uKey, uAtras)); vec2 e = (v.xy - k.xy);
  float caja = smoothstep(0.34 + b, 0.34 - b * 0.7, abs(e.x)) * smoothstep(0.42 + b, 0.42 - b * 0.7, abs(e.y)) * smoothstep(-0.25, 0.25, dot(d, uKey));
  c += vec3(1.55, 1.42, 1.22) * caja / (1.0 + ru * 1.4);
  float t1 = smoothstep(0.16 + b, 0.16 - b * 0.4, abs(v.x + 0.86)) * smoothstep(0.35, -0.35, v.z), t2 = smoothstep(0.12 + b, 0.12 - b * 0.4, abs(v.x - 0.93)) * smoothstep(0.3, -0.4, v.z);
  c += (vec3(1.02, 0.42, 0.42) * t1 + vec3(0.82, 0.80, 0.78) * t2) * 0.85 / (1.0 + ru * 1.2);
  return c;
}
vec3 irradiancia(vec3 n) {
  vec3 c = mix(vec3(0.052, 0.044, 0.045), vec3(0.122, 0.120, 0.118), smoothstep(-0.9, 0.9, n.z));
  c += vec3(0.150, 0.138, 0.118) * pow(max(dot(n, uKey) * 0.5 + 0.5, 0.0), 2.0) + vec3(0.058, 0.060, 0.064) * pow(max(dot(n, uFill) * 0.5 + 0.5, 0.0), 2.0);
  return c;
}
vec3 fondo(vec2 uv, float aspecto) {
  return vec3(0.0036, 0.0035, 0.0035);
}
