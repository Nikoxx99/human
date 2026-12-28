// Dos lóbulos primarios y uno secundario teñido, con luz que atraviesa la hebra.
vec3 cabello(vec3 c, vec3 T, vec3 V, vec3 L, vec3 color, float som, float azaroso, vec3 Nr) {
  float tl = dot(T, L), tv = dot(T, V), sl = sqrt(max(1.0 - tl * tl, 0.0)), sv = sqrt(max(1.0 - tv * tv, 0.0)); float cd = sl * sv - tl * tv; // cos(θd)
  float d1 = asin(clamp(tl, -1.0, 1.0)) + asin(clamp(tv, -1.0, 1.0)); float sh = (azaroso - 0.5) * 0.10;
  float r1 = exp(-pow((d1 + 0.10 + sh) / 0.13, 2.0)), r2 = exp(-pow((d1 - 0.14 + sh) / 0.26, 2.0)); float fr = 0.046 + 0.954 * pow(1.0 - max(0.5 * (1.0 + dot(L, V)), 0.0), 5.0);
  float tras = exp(-pow((d1 - 0.05) / 0.22, 2.0)) * pow(max(-dot(L, V), 0.0), 3.0);
  float dif = sl * (0.35 + 0.65 * clamp(dot(Nr, L) * 0.6 + 0.4, 0.0, 1.0)); vec3 r = c * dif * 0.55 + (c * 1.5 + 0.005) * r1 * 0.9 * (0.4 + fr) * sl + c * r2 * 1.5 * sl + c * tras * 3.2; return r * color * som;
}
