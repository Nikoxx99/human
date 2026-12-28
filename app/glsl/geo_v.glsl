//@ comun
layout(location = 0) in uvec4 aP;
layout(location = 1) in vec2 aN;
layout(location = 2) in vec2 aT;
layout(location = 3) in vec2 aA;
layout(location = 4) in vec4 aQ;
uniform mat4 uVP;
uniform vec4 uCaja;
uniform vec3 uOjo;
uniform float uPega; // la piel se adelanta hacia la cámara para que nada interior la atraviese
uniform vec4 uVida; // inspiración, latido, cierre de párpados, activo
out vec3 vP; out vec3 vN; out vec3 vT; out vec3 vQ; out vec2 vA;
out float vPz; out vec4 vFicha; out vec4 vEst; out vec4 vInfo;
invariant gl_Position;
vec3 respirar(vec3 p, float tej, float capa) {
  float pecho = smoothstep(1.02, 1.2, p.z) * smoothstep(1.52, 1.34, p.z) * smoothstep(0.2, 0.15, abs(p.x));
  float frente = smoothstep(0.08, -0.12, p.y);
  p.y -= uVida.x * pecho * frente * 0.0065; p.x *= 1.0 + uVida.x * pecho * 0.010;
  float vientre = smoothstep(0.92, 1.02, p.z) * smoothstep(1.2, 1.08, p.z) * frente * smoothstep(0.2, 0.15, abs(p.x));
  p.y -= uVida.x * vientre * 0.004;
  if (tej > 14.5 && tej < 15.5) { vec3 c = vec3(0.012, -0.012, 1.285); vec3 d = p - c; p = c + d * (1.0 - uVida.y * (0.05 + 0.05 * smoothstep(0.0, -0.05, d.z))); }
  return p;
}
void main() {
  int vId = int(aP.w); vPz = float(vId); ivec2 k = celda(vId);
  vFicha = texelFetch(uFicha, k, 0) * 255.0; vEst = texelFetch(uEstado, k, 0); vInfo = texelFetch(uInfo, k, 0);
  vec3 p = uCaja.xyz + vec3(aP.xyz) * uCaja.w;
  vP = p; vN = deOcta(aN * 1.000488); vT = deOcta(aT);
  vA = aA;
  vQ = aQ.xyz;
  if (vFicha.y > 8.5) p = parpado(p, uVida.z);
  if (vFicha.x > 27.5 && vFicha.x < 28.5) p = vInfo.xyz + (p - vInfo.xyz) * vec3(1.075, 1.0, 1.05);
  if (uVida.w > 0.0 && vId < 4000) p = respirar(p, vFicha.x, vFicha.y);
  vec3 w = p + separacion(vId);
  if (uPega > 0.0 && vFicha.y > 8.5) { vec3 v = uOjo - w; float d = length(v); w += v / d * min(uPega, d * 0.25); }
  gl_Position = uVP * vec4(w, 1.0);
}
