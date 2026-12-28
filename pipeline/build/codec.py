"""Formato binario compartido por el cuerpo y las piezas microscópicas."""
import gzip, numpy as np
CAJA = (np.array([-.36, -.17, -.004]), 1.77 / 65535)  # esquina y paso de cuantización (27 µm)


def octa(n):
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9); xy = n[:, :2].copy(); m = n[:, 2] < 0; s = np.where(xy >= 0, 1., -1.); xy[m] = ((1 - np.abs(xy[:, ::-1])) * s)[m]; return xy
def zz16(a):
    d = np.diff(a.astype(np.int64), prepend=0); d = (d + 32768) % 65536 - 32768; return ((d << 1) ^ (d >> 15)).astype(np.uint16) & 0xFFFF
def zz8(a):
    d = np.diff(a.astype(np.int64), prepend=0); d = (d + 128) % 256 - 128; return (((d << 1) ^ (d >> 7)) & 0xFF).astype(np.uint8)
def varint(x):
    x = x.astype(np.int64); n = 1 + (x >= 128) + (x >= 16384) + (x >= 2097152); o = np.zeros((len(x), 4), np.uint8)
    for i in range(4): o[:, i] = ((x >> (7 * i)) & 127) | np.where(i < n - 1, 128, 0)
    return o[np.arange(4)[None] < n[:, None]].tobytes()
def indices(f):
    """Cada índice como distancia al mayor ya visto: casi siempre cabe en un byte."""
    f = f.reshape(-1).astype(np.int64); m = np.maximum.accumulate(np.concatenate([[-1], f[:-1]])) + 1; return m - f
cu = lambda v: np.clip(np.round((v - CAJA[0]) / CAJA[1]), 0, 65535).astype(np.int64)


def codificar(tabla, pos, nor, tan, ao, ten, qs, i0, i1):
    """Cabecera, tabla de piezas y planos de bytes en diferencias: así gzip comprime cerca del triple."""
    pos, nor, tan, ao, ten, qs = map(np.concatenate, (pos, nor, tan, ao, ten, qs)); i0b, i1b = varint(np.concatenate(i0)), varint(np.concatenate(i1)); planos = b''
    for c in [pos[:, 0], pos[:, 1], pos[:, 2], nor[:, 0], nor[:, 1], qs[:, 0], qs[:, 1], qs[:, 2]]: z = zz16(c); planos += (z & 255).astype(np.uint8).tobytes() + (z >> 8).astype(np.uint8).tobytes()
    for c in [tan[:, 0], tan[:, 1], ao, ten]: planos += zz8(c).tobytes()
    cab = np.array([0x324D5548, len(tabla), len(pos), sum(x[4] for x in tabla), sum(x[5] for x in tabla), len(i0b), len(i1b), 0], '<u4').tobytes()
    return cab + np.array(tabla, '<u4').tobytes() + planos + i0b + i1b


def lejos(f):
    """El nivel lejano no introduce vértices en orden: se codifica como diferencia con el índice anterior."""
    d = np.diff(f.reshape(-1).astype(np.int64), prepend=0); return np.where(d >= 0, d * 2, -d * 2 - 1)


def guardar(ruta, raw):
    gz = gzip.compress(raw, 9, mtime=0); open(ruta, 'wb').write(gz); return len(raw), len(gz)
