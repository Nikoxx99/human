//@ comun
//@ recorte
in vec3 vP; in vec3 vT; in vec2 vK; in float vR; in float vL;
uniform int uTandaC; uniform vec4 uHebra; uniform vec4 uPresencia; uniform vec3 uOjo;
layout(location = 0) out uvec4 o0;
layout(location = 1) out vec4 o1;
void main() {
  if (presente(vP, uPresencia, vec4(0.0, 0.0, 1.6, 0.3), vec4(31.0, 10.0, 0.0, 0.0), gl_FragCoord.xy) < 0.0) discard;
  vec3 T = normalize(vT), V = normalize(uOjo - vP), N = normalize(V - T * dot(V, T)); vec3 B = cross(T, N); N = normalize(N + B * vK.y * 0.7);
  uvec2 c = uvec2(aOcta(T) * 127.0 + 128.0);
  o0 = uvec4(uvec2(aOcta(N) * 32767.0 + 32768.0), uint(uTandaC), c.x | (c.y << 8u));
  o1 = vec4(mix(uHebra.w, 1.0, smoothstep(0.0, 0.7, vK.x)), vK.x, vR, 0.5);
}
