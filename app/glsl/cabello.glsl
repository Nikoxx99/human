// Dos lóbulos primarios y uno secundario teñido, con luz que atraviesa la hebra.
vec3 cabello(vec3 c, vec3 T, vec3 V, vec3 L, vec3 color, float som, float azaroso, vec3 Nr) {
  float tl = clamp(dot(T, L), -1.0, 1.0), tv = clamp(dot(T, V), -1.0, 1.0);
  float sl = sqrt(1.0 - tl * tl), d = asin(tl) + asin(tv);
  float sh = (azaroso - 0.5) * 0.085, lv = dot(L, V);
  // Squaring explicitly keeps both sides of each lobe defined in GLSL.
  vec3 x = (d + vec3(0.10 + sh, -0.14 + sh, -0.05)) / vec3(0.165, 0.32, 0.26);
  vec3 lobe = exp(-x * x);
  float fresnel = 0.046 + 0.954 * pow(max(0.5 - 0.5 * lv, 0.0), 5.0);
  float wrap = clamp(dot(Nr, L) * 0.58 + 0.42, 0.0, 1.0);
  float back = max(-lv, 0.0);
  vec3 diffuse = c * (0.22 + 0.38 * wrap);
  vec3 sheen = (c + 0.009) * lobe.x * (0.42 + fresnel) + c * lobe.y * 1.06;
  vec3 through = c * lobe.z * 2.6 * back * back * back;
  return ((diffuse + sheen * (0.64 + 0.36 * wrap)) * sl + through) * color * som;
}
