//@ comun
uniform usampler2D uGuias;
uniform mat4 uVP; uniform vec4 uCaja; uniform vec3 uOjo; uniform float uPx, uPega, uParpado;
uniform int uTramos, uTandaA, uTandaB, uTandaC;  // primera guía, hebras por guía, identificador
uniform vec4 uHebra;   // grosor, dispersión, ondulación, sombra
uniform float uHairCount;
out vec3 vP; out vec3 vT; out vec2 vK; out float vR; out float vL;
vec3 punto(int g, int k) { return uCaja.xyz + vec3(texelFetch(uGuias, ivec2((g & 511) * 8 + k, g >> 9), 0).xyz) * uCaja.w; }
vec3 curva(int g, float t, out vec3 T) {
  float x = t * 7.0; int i = int(min(floor(x), 6.0)); float f = x - float(i);
  vec3 a = punto(g, max(i - 1, 0)), b = punto(g, i), c = punto(g, i + 1), d = punto(g, min(i + 2, 7));
  // Evaluate the Catmull-Rom tangent with the same four guide samples.
  vec3 l = c - a, q = 2.0 * a - 5.0 * b + 4.0 * c - d, r = 3.0 * b - a - 3.0 * c + d;
  vec3 tangent = l + f * (2.0 * q + 3.0 * r * f);
  T = dot(tangent, tangent) > 1e-14 ? normalize(tangent) : normalize(c - a);
  return b + 0.5 * f * (l + f * (q + f * r));
}
void main() {
  int g = uTandaA + gl_InstanceID / uTandaB, h = gl_InstanceID % uTandaB; float s = float(g * 17 + h) + 0.5;
  bool cabello = uTandaC == 3200, ceja = uTandaC == 3201, pest = uTandaC == 3202, vello = uTandaC == 3203;
  vec3 root = punto(g, 0);
  float density = 1.0;
  if (cabello) {
    s = float(g * 31 + h) + 0.5;
    // Taper the nape, temples and the short hairs below the ear.
    float side = 1.0 - smoothstep(0.0, 0.035, root.y);
    float base = mix(1.553, 1.566, side);
    density = mix(0.035, 1.0, smoothstep(base, base + 0.028, root.z));
    density *= mix(1.0, smoothstep(-0.036, -0.020, root.y), 1.0 - smoothstep(1.599, 1.625, root.z));
    // El cabello recogido conserva la densidad hasta el nacimiento.
    density = mix(density, 1.0, uCuerpo * 0.85);
  }
  // si la hebra mide menos de un píxel se dibujan menos, no más finas
  float pg = length(uOjo - root) * uPx * 0.9;
  float fraction = max(uHebra.x / max(uHebra.x, pg), vello ? 0.05 : 0.16) * 1.6;
  float margin = min(fraction, 1.0) * density - azar1(s * 2.3);
  float fade = cabello ? smoothstep(-0.045, 0.045, margin) * clamp(uHairCount - float(h), 0.0, 1.0) : step(0.0, margin);
  if (fade == 0.0) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  float t = float(gl_VertexID >> 1) / float(uTramos), lado = float(gl_VertexID & 1) * 2.0 - 1.0;
  float largo = mix(0.72, 1.0, azar1(s * 0.37)) * (pest ? 0.56 : vello ? 0.75 : 1.0);
  // la ceja nace rala y corta junto a la nariz, y se afina hacia la sien
  float ini = 0.0; if (ceja) { float x = abs(punto(g, 0).x) + (azar1(s * 5.3) - 0.5) * 0.007; ini = 1.0 - smoothstep(0.0130, 0.0240, x); float borde = (1.0 - ini * 0.85) * mix(1.0, 0.55, smoothstep(0.042, 0.054, x)); if (azar1(s * 7.9) > borde) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; } largo *= mix(0.62, 0.95, borde); }
  if (cabello) largo = mix(largo, 1.0 - 0.10 * azar1(s * 0.37), uCuerpo) * mix(0.58, 1.0, density);
  float u = t * largo;
  vec3 T; vec3 p = curva(g, u, T);
  vec3 r0 = normalize(punto(g, 1) - punto(g, 0)), a = normalize(cross(r0, abs(r0.z) < 0.9 ? vec3(0, 0, 1) : vec3(1, 0, 0))), b = cross(r0, a);
  float an = azar1(s) * 6.2831, ra = sqrt(azar1(s * 1.7)) * uHebra.y; vec3 o = (a * cos(an) + b * sin(an)) * ra;
  if (cabello) {
    // A loose arc per strand keeps fine ends separated without kinks.
    vec3 bend = (a * sin(an) - b * cos(an)) * uHebra.z;
    p += o * mix(0.75, 0.48, u) + bend * u * (1.0 - 0.65 * u);
  } else {
    p += o * mix(1.0, 0.38, smoothstep(0.1, 0.9, u));
    p += (vec3(ruido(vec3(s, u * 3.0, 1.0)), ruido(vec3(s, u * 3.0, 5.0)), ruido(vec3(s, u * 3.0, 9.0))) - 0.5) * uHebra.z * u;
  }
  if (ceja) { float lx = sign(punto(g, 0).x) * (0.0022 + 0.0030 * ini) * u * (0.5 + 0.5 * u); p.x += lx; T = normalize(T + vec3(lx * 90.0, 0.0, 0.0)); }
  vec3 V = normalize(uOjo - p), B = normalize(cross(T, V)); float px = length(uOjo - p) * uPx;
  float w = uHebra.x * (1.0 - 0.75 * t * t), ancho = max(w, px * 0.9);
  if (cabello) ancho *= fade * mix(0.85, 1.0, density) * (1.0 - mix(0.80, 0.35, uCuerpo) * smoothstep(0.42, 1.0, t));
  if (pest) { vec3 r0b = punto(g, 0); p += parpado(r0b, uParpado) - r0b; }
  vP = p; vT = T; vK = vec2(u, lado); vR = azar1(s * 3.1); vL = length(p - root);
  if (cabello) vR = 0.10 + vR * 0.62 + 0.25 * (1.0 - density);
  vec3 w3 = p + B * lado * ancho * 0.5 + separacion(uTandaC); if (uPega > 0.0) { vec3 v = uOjo - w3; float d = length(v); w3 += v / d * min(uPega, d * 0.25); }
  gl_Position = uVP * vec4(w3, 1.0);
}
