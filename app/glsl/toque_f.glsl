//@ comun
uniform usampler2D uG0; uniform sampler2D uProf; uniform int uPuntoX, uPuntoY;
out uvec4 o;
void main() { uint id = texelFetch(uG0, ivec2(uPuntoX, uPuntoY), 0).z & 4095u; float d = texelFetch(uProf, ivec2(uPuntoX, uPuntoY), 0).r; uint z = uint(clamp(d, 0.0, 1.0) * 16777215.0); o = uvec4(d >= 1.0 ? 0u : id, z >> 12u, z & 4095u, 1u); }
