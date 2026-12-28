"""Formato binario compartido por el cuerpo y las piezas microscópicas (HUM3 / HUMQ)."""
import gzip, shutil, struct, subprocess, numpy as np

CAJA = (np.array([-.36, -.17, -.004]), 1.77 / 65535)  # esquina y paso de cuantización (27 µm)
MAGIC_MESH = 0x334D5548  # "HUM3"
MAGIC_HAIR = 0x514D5548  # "HUMQ"
# Tissues whose shaders actually read the vertex tangent attribute T.
T_USES_T = frozenset({3, 4, 5, 6, 7, 8, 9, 11, 15, 16, 24, 36, 40})


def octa(n):
    n = n / np.maximum(np.abs(n).sum(1, keepdims=True), 1e-9); xy = n[:, :2].copy(); m = n[:, 2] < 0; s = np.where(xy >= 0, 1., -1.); xy[m] = ((1 - np.abs(xy[:, ::-1])) * s)[m]; return xy


def _put_vi(buf, x):
    while x >= 128:
        buf.append((x & 127) | 128)
        x >>= 7
    buf.append(x)


def _zz_u(d):
    return (d << 1) if d >= 0 else ((-d) << 1) - 1


def _encode_i0(tris_list, nv):
    """16-slot edge-FIFO + vertex-FIFO + HWM index coder; records parallelogram predictors for new vertices."""
    codes = bytearray(); extra = bytearray()
    pred_a = np.full(nv, 65535, np.int64)
    pred_b = np.full(nv, 65535, np.int64)
    pred_d = np.full(nv, 65535, np.int64)
    voff = 0
    for tri, pnv in tris_list:
        efifo = [(-1, -1, -1)] * 16; epos = 0
        vfifo = [-1] * 16; vpos = 0
        hwm = 0
        for a, b, c in tri:
            a, b, c = int(a), int(b), int(c)
            hit = -1; opp = -1
            for rot in range(3):
                u0, u1 = (b, a) if rot == 0 else (c, b) if rot == 1 else (a, c)
                for s in range(15):
                    eu, ew, ed = efifo[(epos - 1 - s) & 15]
                    if eu == u0 and ew == u1:
                        hit = s; opp = ed
                        if rot == 1: a, b, c = b, c, a
                        elif rot == 2: a, b, c = c, a, b
                        break
                if hit >= 0: break
            if hit >= 0:
                ec = hit
            else:
                ec = 15
                for x in (a, b):
                    d = hwm - x; _put_vi(extra, d)
                    if d == 0: hwm += 1
            if c == hwm:
                cc = 0
                if hit >= 0:
                    pred_a[voff + c] = a; pred_b[voff + c] = b; pred_d[voff + c] = opp
                hwm += 1
            else:
                vh = -1
                for s in range(14):
                    if vfifo[(vpos - 1 - s) & 15] == c: vh = s; break
                if vh >= 0:
                    cc = 1 + vh
                else:
                    cc = 15
                    d = hwm - c; _put_vi(extra, d)
                    if d == 0: hwm += 1
            codes.append((ec << 4) | cc)
            for eu, ew, ed in ((a, b, c), (b, c, a), (c, a, b)):
                efifo[epos] = (eu, ew, ed); epos = (epos + 1) & 15
            for u in (a, b, c):
                vfifo[vpos] = u; vpos = (vpos + 1) & 15
        voff += pnv
    return bytes(codes) + bytes(extra), pred_a, pred_b, pred_d


def _encode_i1(tris_list):
    """16-slot edge-FIFO + vertex-FIFO + zigzag delta coder for LOD1 indices."""
    codes = bytearray(); extra = bytearray()
    for tri in tris_list:
        efifo = [(-1, -1)] * 16; epos = 0
        vfifo = [-1] * 16; vpos = 0
        ant = 0
        for a, b, c in tri:
            a, b, c = int(a), int(b), int(c)
            hit = -1
            for rot in range(3):
                u0, u1 = (b, a) if rot == 0 else (c, b) if rot == 1 else (a, c)
                for s in range(15):
                    if efifo[(epos - 1 - s) & 15] == (u0, u1):
                        hit = s
                        if rot == 1: a, b, c = b, c, a
                        elif rot == 2: a, b, c = c, a, b
                        break
                if hit >= 0: break
            if hit >= 0:
                ec = hit
            else:
                ec = 15
                for x in (a, b):
                    _put_vi(extra, _zz_u(x - ant)); ant = x
            vh = -1
            for s in range(15):
                if vfifo[(vpos - 1 - s) & 15] == c: vh = s; break
            if vh >= 0:
                cc = vh
            else:
                cc = 15
                _put_vi(extra, _zz_u(c - ant)); ant = c
            codes.append((ec << 4) | cc)
            for eu, ew in ((a, b), (b, c), (c, a)):
                efifo[epos] = (eu, ew); epos = (epos + 1) & 15
            for u in (a, b, c):
                vfifo[vpos] = u; vpos = (vpos + 1) & 15
    return bytes(codes) + bytes(extra)


cu = lambda v: np.clip(np.round((v - CAJA[0]) / CAJA[1]), 0, 65535).astype(np.int64)


def codificar(tabla, pos, nor, tan, ao, ten, qs, i0, i1):
    """HUM3: header, piece table, edge-FIFO indices (i0, i1), and omitted-zero parallelogram byte planes."""
    pos, nor, tan, ao, ten, qs = map(np.concatenate, (pos, nor, tan, ao, ten, qs))
    nv = len(pos)
    tris0 = [(np.asarray(t, np.int64).reshape(-1, 3), int(row[3])) for t, row in zip(i0, tabla)]
    tris1 = [np.asarray(t, np.int64).reshape(-1, 3) for t in i1]
    i0b, pred_a, pred_b, pred_d = _encode_i0(tris0, nv)
    i1b = _encode_i1(tris1)

    p16 = [
        pos[:, 0].astype(np.int64) & 65535, pos[:, 1].astype(np.int64) & 65535, pos[:, 2].astype(np.int64) & 65535,
        nor[:, 0].astype(np.int64) & 65535, nor[:, 1].astype(np.int64) & 65535,
        qs[:, 0].astype(np.int64) & 65535, qs[:, 1].astype(np.int64) & 65535, qs[:, 2].astype(np.int64) & 65535,
    ]
    p8 = [
        tan[:, 0].astype(np.int64) & 255, tan[:, 1].astype(np.int64) & 255,
        ao.astype(np.int64) & 255, ten.astype(np.int64) & 255,
    ]

    # Zero tangents on tissues that never read T (bit-identical rendered pixels).
    has_t = np.zeros(nv, bool)
    voff = 0
    for row in tabla:
        tej, pnv = int(row[1]), int(row[3])
        if tej == 40:
            has_t[voff:voff + pnv] = p8[3][voff:voff + pnv] >= 128
        elif tej in T_USES_T:
            has_t[voff:voff + pnv] = True
        voff += pnv

    hp = pred_d != 65535
    ga = np.empty(nv, np.int64); gb = np.empty(nv, np.int64); gd = np.empty(nv, np.int64)
    voff = 0
    for row in tabla:
        pnv = int(row[3])
        ga[voff:voff + pnv] = voff + pred_a[voff:voff + pnv]
        gb[voff:voff + pnv] = voff + pred_b[voff:voff + pnv]
        gd[voff:voff + pnv] = voff + pred_d[voff:voff + pnv]
        voff += pnv
    ia = np.where(hp, ga, 0); ib = np.where(hp, gb, 0); id_ = np.where(hp, gd, 0)

    planes = []
    for j in range(3):
        v = p16[j]; prev = np.concatenate([[0], v[:-1]])
        pr = np.where(hp, (v[ia] + v[ib] - v[id_]) & 65535, prev)
        d = (v - pr + 32768) % 65536 - 32768
        z = ((d << 1) ^ (d >> 15)) & 0xFFFF
        planes.append((z & 255).astype(np.uint8)); planes.append((z >> 8).astype(np.uint8))
    for j in range(3, 5):
        v = np.where(p16[j] >= 32768, p16[j] - 65536, p16[j]); prev = np.concatenate([[0], v[:-1]])
        pr = np.where(hp, (v[ia] + v[ib]) >> 1, prev)
        d = (v - pr + 32768) % 65536 - 32768
        z = ((d << 1) ^ (d >> 15)) & 0xFFFF
        planes.append((z & 255).astype(np.uint8)); planes.append((z >> 8).astype(np.uint8))
    for j in range(5, 8):
        v = p16[j]; prev = np.concatenate([[0], v[:-1]])
        pr = np.where(hp, v[ia], prev)
        d = (v - pr + 32768) % 65536 - 32768
        z = ((d << 1) ^ (d >> 15)) & 0xFFFF
        planes.append((z & 255).astype(np.uint8)); planes.append((z >> 8).astype(np.uint8))
    for j in range(2):
        v = np.where(has_t, p8[j], 0); prev = np.concatenate([[0], v[:-1]])
        pr = np.where(hp, v[ia], prev)
        d = (v - pr + 128) % 256 - 128
        planes.append((((d << 1) ^ (d >> 7)) & 0xFF).astype(np.uint8))
    ao_all_255 = bool((p8[2] == 255).all())
    if ao_all_255:
        planes.append(np.zeros(nv, np.uint8))
    else:
        v = p8[2]; prev = np.concatenate([[0], v[:-1]])
        pr = np.where(hp, v[ia], prev)
        d = (v - pr + 128) % 256 - 128
        planes.append((((d << 1) ^ (d >> 7)) & 0xFF).astype(np.uint8))
    v = p8[3]; prev = np.concatenate([[0], v[:-1]])
    pr = np.where(hp, v[ia], prev)
    d = (v - pr + 128) % 256 - 128
    planes.append((((d << 1) ^ (d >> 7)) & 0xFF).astype(np.uint8))

    pmask = (1 << 20) if ao_all_255 else 0
    pb = bytearray()
    for bit, pl in enumerate(planes):
        if np.any(pl):
            pmask |= (1 << bit)
            pb += pl.tobytes()

    cab = struct.pack('<8I', MAGIC_MESH, len(tabla), nv, sum(int(x[4]) for x in tabla), sum(int(x[5]) for x in tabla), len(i0b), len(i1b), pmask)
    return cab + np.array(tabla, '<u4').tobytes() + i0b + i1b + bytes(pb)


def codificar_pelo(q, clases):
    """HUMQ: 2nd-order linear curve prediction along each hair guide."""
    n, kpts, _ = q.shape
    planos = bytearray()
    for e in range(3):
        d = np.zeros((n, kpts), np.int64)
        d[0, 0] = q[0, 0, e]
        d[1:, 0] = q[1:, 0, e] - q[:-1, 0, e]
        d[:, 1] = q[:, 1, e] - q[:, 0, e]
        for k in range(2, kpts):
            d[:, k] = q[:, k, e] - (2 * q[:, k - 1, e] - q[:, k - 2, e])
        d = (d + 32768) % 65536 - 32768
        w = (((d << 1) ^ (d >> 15)) & 0xFFFF).astype(np.uint16).T.reshape(-1)
        planos += (w & 255).astype(np.uint8).tobytes() + (w >> 8).astype(np.uint8).tobytes()
    return struct.pack('<4I', MAGIC_HAIR, n, kpts, 0) + np.asarray(clases, np.uint8).tobytes() + bytes(planos)


def guardar(ruta, raw):
    if shutil.which('pigz'):
        gz = subprocess.run(['pigz', '-11', '-c', '-n'], input=raw, capture_output=True, check=True).stdout
    else:
        gz = gzip.compress(raw, 9, mtime=0)
    with open(ruta, 'wb') as f:
        f.write(gz)
    return len(raw), len(gz)
