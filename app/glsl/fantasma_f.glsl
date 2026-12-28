//@ comun
in vec3 vP; in vec3 vN; in vec3 vT; in vec3 vQ; in vec2 vA;
in float vPz; in vec4 vFicha; in vec4 vEst; in vec4 vInfo;
uniform vec3 uOjo; uniform vec4 uCorte; out vec4 o;
void main() { if (dot(vP, uCorte.xyz) > uCorte.w) discard; float f = 1.0 - abs(dot(normalize(vN), normalize(uOjo - vP))); f = pow(f, 5.0);
  // se apaga antes de llegar al plano cercano, para que no se vea el corte
  f *= smoothstep(0.10, 0.34, 1.0 / gl_FragCoord.w); o = vec4(f, f, f, 1.0); }
