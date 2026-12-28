// Each surface carries a constant finish in its alignment byte.
#ifndef LIGERA
void tejidoMicro(inout Mat t, vec3 p, vec3 N, vec3 T, vec3 c, vec4 m, float px) {
  float align = step(0.5, m.a);
  float finish = floor(min(m.a, 1.0 - m.a) * 255.0 + 0.5);
  float wet = mod(finish, 8.0) / 7.0, wrap = floor(finish / 8.0) / 3.0;
  // Fixed specimen axes from pipeline/micro. Never use the eight-bit tangent
  // as a texture coordinate, even when projecting the fiber direction.
  vec3 axis = vec3(0.0, 0.0, 1.0);
  if (uFoco.z == 1.0) axis = vec3(0.54208, -0.33785, 0.76942);
  if (uFoco.z == 4.0) axis = vec3(-0.48027, -0.42262, 0.76859);
  if (uFoco.z == 5.0) axis = vec3(-0.44697, -0.50187, 0.74050);
  vec3 q = p - vec3(0.0, 0.0, 1.0);
  float fiber = align * step(0.5, finish) * (1.0 - smoothstep(0.48, 0.90, abs(dot(N, axis))));
  float stretch = fiber * smoothstep(0.45, 0.92, abs(dot(T, axis)));
  vec3 along = q - axis * dot(q, axis) * 0.94;
  vec4 broad = ruidoF(q, 1160.0);
  float lo = visible(1160.0, px), mid = visible(2050.0, px) * stretch;
  float hi = visible(6700.0, px);
  vec4 meanNoise = vec4(0.5, 0.0, 0.0, 0.0);
  vec4 strand = mid > 0.0 ? ruidoF(along + broad.x * 0.00012, 2050.0) : meanNoise;
  vec4 grain = hi > 0.0 ? ruidoF(q, 6700.0) : meanNoise;
  float relief = mix(1.0, 0.31, wet);
  vec3 slope = broad.yzw * (0.105 * lo) + grain.yzw * (0.21 * hi);
  slope += (strand.yzw - axis * dot(strand.yzw, axis)) * (0.41 * mid);
  t.N = normalize(N - (slope - N * dot(slope, N)) * relief);
  float stain = (broad.x - 0.5) * lo, ridges = (strand.x - 0.5) * mid;
  float grit = (grain.x - 0.5) * hi;
  t.color = c * (1.0 + (0.37 * stain + 0.68 * ridges + 0.46 * grit) * relief);
  t.paso = vec3(0.065, 0.040, 0.025) + wrap * vec3(0.44, 0.225, 0.160);
  t.fibra = fiber * mix(0.74, 0.14, wet);
  t.f0 = mix(0.036, 0.026, wet);
  // Broaden and attenuate the film highlight as its relief becomes subpixel.
  t.rugoso = mix(0.56, 0.28, wet) + 0.065 * stain + 0.075 * wet * (1.0 - hi);
  t.barniz = wet * wet * (0.21 * lo + 0.39 * hi);
}
#endif
