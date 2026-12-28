//@ base
in vec2 vUV; out vec4 o; uniform sampler2D uAct; uniform vec4 uAnt;
void main() { vec2 t = 1.0 / vec2(textureSize(uAct, 0)); vec3 c = vec3(0.0); for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) { vec3 s = textureLod(uAct, min(vUV * uAnt.xy + (vec2(i, j) * 2.0 - 1.0) * t, uAnt.xy - t), 0.0).rgb; c += s / (1.0 + max(s.r, max(s.g, s.b))); } c *= 0.25; c = c / max(1.0 - max(c.r, max(c.g, c.b)), 0.02); o = vec4(c, 1.0); }
