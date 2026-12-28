//@ comun
//@ recorte
in vec3 vP; in vec3 vN; in vec3 vT; in vec3 vQ; in vec2 vA;
in float vPz; in vec4 vFicha; in vec4 vEst; in vec4 vInfo;
void main() { if (vFicha.x > 29.5 && vFicha.x < 30.5) discard; if (presente(vP, vEst, vInfo, vFicha, gl_FragCoord.xy) < 0.0) discard; }
