//@ comun
uniform usampler2D uGuias;
uniform mat4 uVP; uniform vec4 uCaja; uniform vec3 uOjo; uniform float uPx, uPega, uParpado;
uniform int uTramos, uTandaA, uTandaB, uTandaC;  // primera guía, hebras por guía, identificador
uniform vec4 uHebra;   // grosor, dispersión, ondulación, sombra
out vec3 vP; out vec3 vT; out vec2 vK; out float vR; out float vL;
vec3 punto(int g, int k) { return uCaja.xyz + vec3(texelFetch(uGuias, ivec2((g & 511) * 8 + k, g >> 9), 0).xyz) * uCaja.w; }
vec3 curva(int g, float t) {
  float x = t * 7.0; int i = int(min(floor(x), 6.0)); float f = x - float(i);
  vec3 a = punto(g, max(i - 1, 0)), b = punto(g, i), c = punto(g, i + 1), d = punto(g, min(i + 2, 7));
  return 0.5 * (2.0 * b + (c - a) * f + (2.0 * a - 5.0 * b + 4.0 * c - d) * f * f + (3.0 * b - a - 3.0 * c + d) * f * f * f);
}
void main() {
  int g = uTandaA + gl_InstanceID / uTandaB, h = gl_InstanceID % uTandaB; float s = float(g * 17 + h) + 0.5;
  bool ceja = uTandaC == 3104, pest = uTandaC == 3105, vello = uTandaC == 3106;
  // si la hebra mide menos de un píxel se dibujan menos, no más finas
  float pg = length(uOjo - punto(g, 0)) * uPx * 0.9; if (azar1(s * 2.3) > max(uHebra.x / max(uHebra.x, pg), vello ? 0.05 : 0.16) * 1.6) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  float t = float(gl_VertexID >> 1) / float(uTramos), lado = float(gl_VertexID & 1) * 2.0 - 1.0;
  float largo = mix(0.72, 1.0, azar1(s * 0.37)) * (pest ? 0.56 : vello ? 0.75 : 1.0);
  // la ceja nace rala y corta junto a la nariz, y se afina hacia la sien
  float ini = 0.0; if (ceja) { float x = abs(punto(g, 0).x) + (azar1(s * 5.3) - 0.5) * 0.007; ini = 1.0 - smoothstep(0.0130, 0.0240, x); float borde = (1.0 - ini * 0.85) * mix(1.0, 0.55, smoothstep(0.042, 0.054, x)); if (azar1(s * 7.9) > borde) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; } largo *= mix(0.62, 0.95, borde); }
  float u = t * largo;
  vec3 p = curva(g, u), p2 = curva(g, min(u + 0.03, 1.0)), p1 = curva(g, max(u - 0.03, 0.0)); vec3 T = normalize(p2 - p1);
  vec3 r0 = normalize(punto(g, 1) - punto(g, 0)), a = normalize(cross(r0, abs(r0.z) < 0.9 ? vec3(0, 0, 1) : vec3(1, 0, 0))), b = cross(r0, a);
  float an = azar1(s) * 6.2831, ra = sqrt(azar1(s * 1.7)) * uHebra.y; vec3 o = (a * cos(an) + b * sin(an)) * ra;
  float junta = mix(1.0, 0.38, smoothstep(0.1, 0.9, u)); p += o * junta;
  p += (vec3(ruido(vec3(s, u * 3.0, 1.0)), ruido(vec3(s, u * 3.0, 5.0)), ruido(vec3(s, u * 3.0, 9.0))) - 0.5) * uHebra.z * u;
  if (ceja) { float lx = sign(punto(g, 0).x) * (0.0022 + 0.0030 * ini) * u * (0.5 + 0.5 * u); p.x += lx; T = normalize(T + vec3(lx * 90.0, 0.0, 0.0)); }
  vec3 V = normalize(uOjo - p), B = normalize(cross(T, V)); float px = length(uOjo - p) * uPx;
  float w = uHebra.x * (1.0 - 0.75 * t * t), ancho = max(w, px * 0.9);
  if (pest) { vec3 r0b = punto(g, 0); p += parpado(r0b, uParpado) - r0b; }
  vP = p; vT = T; vK = vec2(u, lado); vR = azar1(s * 3.1); vL = length(p - punto(g, 0));
  vec3 w3 = p + B * lado * ancho * 0.5 + separacion(uTandaC); if (uPega > 0.0) { vec3 v = uOjo - w3; float d = length(v); w3 += v / d * min(uPega, d * 0.25); }
  gl_Position = uVP * vec4(w3, 1.0);
}
