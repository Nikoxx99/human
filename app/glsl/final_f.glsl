//@ base
in vec2 vUV; out vec4 o; uniform sampler2D uAct, uBri; uniform vec4 uAnt; uniform vec4 uFx; // tiempo de la tinta, viñeta, velo, exposición
uniform vec4 uTinta; // centro de la mancha, tamaño, fuerza, paso de la trama
uniform vec4 uLupa;
vec3 agx(vec3 v) {
  const mat3 A = mat3(0.842479062253094, 0.0423282422610123, 0.0423756549057051, 0.0784335999999992, 0.878468636469772, 0.0784336, 0.0792237451477643, 0.0791661274605434, 0.879142973793104);
  const mat3 B = mat3(1.19687900512017, -0.0528968517574562, -0.0529716355144438, -0.0980208811401368, 1.15190312990417, -0.0980434501171241, -0.0990297440797205, -0.0989611768448433, 1.15107367264116);
  v = clamp((log2(max(A * v, 1e-10)) + 12.47393) / 16.5, 0.0, 1.0); vec3 x2 = v * v, x4 = x2 * x2;
  v = 15.5 * x4 * x2 - 40.14 * x4 * v + 31.96 * x4 - 6.868 * x2 * v + 0.4298 * x2 + 0.1191 * v - 0.00232;
  float l = dot(v, vec3(0.2126, 0.7152, 0.0722)); v = pow(max(v, 0.0), vec3(1.16)); v = l + (v - l) * 1.10; return clamp(B * v, 0.0, 1.0);
}
float azar(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
float gr(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(azar(i), azar(i + vec2(1, 0)), f.x), mix(azar(i + vec2(0, 1)), azar(i + vec2(1, 1)), f.x), f.y); }
float humo(vec2 p) { float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { s += a * gr(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p + 3.7; a *= 0.5; } return s; }
float bayer(ivec2 p) { int x = p.x & 3, y = p.y & 3, v = x ^ y; return (float(((v & 1) << 3) | ((y & 1) << 2) | (v & 2) | ((y & 2) >> 1)) + 0.5) / 16.0; }
// Tinta impresa detrás del cuerpo: humo rojo que se cierra en trama de puntos.
vec3 tinta(vec2 fc, vec2 res) {
  vec2 p = (fc - uTinta.xy * res) / res.y; float t = uFx.x; vec2 q = p * 1.9; q += 0.9 * vec2(humo(q + vec2(t, 3.1)), humo(q + vec2(7.3, -t * 0.8))) - 0.45;
  float m = exp(-dot(p * vec2(1.0, 0.72), p * vec2(1.0, 0.72)) / (uTinta.z * uTinta.z)); float h = smoothstep(0.34, 0.86, humo(q * 1.35 + vec2(-t * 0.6, t * 0.4))) * m;
  float c = uTinta.w; vec2 g = mat2(0.7071, 0.7071, -0.7071, 0.7071) * fc / c; float r = sqrt(clamp(h * 1.25 - 0.10, 0.0, 1.0)) * 0.62; float d = length(fract(g) - 0.5); float pu = smoothstep(r + 0.75 / c, r - 0.75 / c, d) * step(0.03, r);
  return vec3(0.862, 0.122, 0.227) * (pu * (0.16 + 0.44 * h) + h * 0.16);
}
void main() {
  vec2 px = 1.0 / vec2(textureSize(uAct, 0)); vec2 w = clamp(vUV * uAnt.xy, px * 0.5, uAnt.xy - px * 0.5); vec4 c4 = textureLod(uAct, w, 0.0); vec3 c = c4.rgb;
  // nitidez suave tras la acumulación
  vec3 v4 = (textureLod(uAct, w + vec2(px.x, 0), 0.0).rgb + textureLod(uAct, w - vec2(px.x, 0), 0.0).rgb + textureLod(uAct, w + vec2(0, px.y), 0.0).rgb + textureLod(uAct, w - vec2(0, px.y), 0.0).rgb) * 0.25; c = max(c + clamp(c - v4, -0.25 * c, 0.25 * c) * 0.45, 0.0);
  vec3 b = textureLod(uBri, vUV, 1.5).rgb * 0.4 + textureLod(uBri, vUV, 3.0).rgb * 0.35 + textureLod(uBri, vUV, 4.6).rgb * 0.25; c = mix(c, b, 0.055) + max(b - 0.9, 0.0) * 0.05;
  if (uLupa.w > 0.5) { float d = length(gl_FragCoord.xy - uLupa.xy) - uLupa.z; c += vec3(1.3, 0.05, 0.12) * smoothstep(2.0, 0.6, abs(d)); }
  vec2 e = (vUV - 0.5) * vec2(1.0, 0.9); c *= 1.0 - uFx.y * smoothstep(0.18, 0.85, dot(e, e) * 1.7); c *= uFx.w; c = agx(c);
  vec2 res = vec2(textureSize(uAct, 0)); if (c4.a < 0.996) c += tinta(gl_FragCoord.xy, res) * (1.0 - c4.a);
  if (uFx.z > 0.0) { float th = bayer(ivec2(gl_FragCoord.xy / max(uTinta.w * 0.5, 1.0))), v = uFx.z * 1.12; c = th < v - 0.10 ? vec3(0.039) : th < v ? vec3(0.862, 0.122, 0.227) : c; }
  c += (azar(gl_FragCoord.xy) - 0.5) * 0.014; o = vec4(c, 1.0);
}
