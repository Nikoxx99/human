"""Repacks existing assets/datos/*.gz.bin into HUM3/HUMQ with pigz -11 and verifies bit-exact roundtrip."""
import glob, gzip, os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from codec import MAGIC_HAIR, MAGIC_MESH, T_USES_T, codificar, codificar_pelo, guardar


def read_hum2(raw):
    _, npz, nv, n0, n1, bi0, bi1, _ = struct.unpack('<8I', raw[:32])
    tabla = [list(struct.unpack('<6I', raw[32 + k * 24:32 + (k + 1) * 24])) for k in range(npz)]
    base = 32 + npz * 24
    def unzz16(lo, hi):
        z = lo.astype(np.int64) | (hi.astype(np.int64) << 8)
        d = (z >> 1) ^ -(z & 1)
        return np.cumsum(d) & 65535
    def unzz8(b):
        z = b.astype(np.int64)
        d = (z >> 1) ^ -(z & 1)
        return np.cumsum(d) & 255
    p16 = [unzz16(np.frombuffer(raw, np.uint8, nv, base + nv * 2 * j), np.frombuffer(raw, np.uint8, nv, base + nv * (2 * j + 1))) for j in range(8)]
    p8 = [unzz8(np.frombuffer(raw, np.uint8, nv, base + nv * (16 + j))) for j in range(4)]
    pos = base + nv * 20
    def dec_vi(buf, count):
        out = np.empty(count, np.int64); at = 0
        for k in range(count):
            v = 0; s = 0
            while True:
                b = buf[at]; at += 1; v |= (b & 127) << s
                if b < 128: break
                s += 7
            out[k] = v
        return out
    v0 = dec_vi(raw[pos:], n0)
    v1 = dec_vi(raw[pos + bi0:], n1)
    tris0, tris1 = [], []
    o0 = o1 = 0
    for row in tabla:
        pn0, pn1 = row[4], row[5]
        hwm = 0; a = np.empty(pn0, np.int64)
        for k in range(pn0):
            v = v0[o0 + k]; x = hwm - v
            if v == 0: hwm = x + 1
            a[k] = x
        tris0.append(a.reshape(-1, 3)); o0 += pn0
        ant = 0; b = np.empty(pn1, np.int64)
        for k in range(pn1):
            v = v1[o1 + k]
            ant = ant + (v >> 1) if (v & 1) == 0 else ant - (v >> 1) - 1
            b[k] = ant
        tris1.append(b.reshape(-1, 3)); o1 += pn1
    return tabla, p16, p8, tris0, tris1


def decode_hum3_exact(raw):
    """Reference decoder matching app/malla.blood step-for-step."""
    magic, npz, nv, n0, n1, bi0, bi1, pmask = struct.unpack('<8I', raw[:32])
    assert magic == MAGIC_MESH
    tabla = [list(struct.unpack('<6I', raw[32 + k * 24:32 + (k + 1) * 24])) for k in range(npz)]
    i0_off = 32 + npz * 24
    i1_off = i0_off + bi0
    base_p = i1_off + bi1
    poff = [0] * 20
    cur = base_p
    for bit in range(20):
        if pmask & (1 << bit):
            poff[bit] = cur; cur += nv
    assert cur == len(raw), f"len mismatch {cur} vs {len(raw)}"

    def read_vi(at):
        v = 0; s = 0
        while True:
            b = raw[at]; at += 1; v |= (b & 127) << s
            if b < 128: return v, at
            s += 7

    pred = np.full((nv, 3), 65535, np.int64)
    tris0 = []
    code_at = i0_off; extra_at = i0_off + n0 // 3
    voff = 0
    for row in tabla:
        pnv, pn0 = row[3], row[4]
        efifo = [(0, 0, 0)] * 16; epos = 0
        vfifo = [0] * 16; vpos = 0
        hwm = 0
        out = np.empty((pn0 // 3, 3), np.int64)
        for k in range(pn0 // 3):
            code = raw[code_at]; code_at += 1
            ec, cc = code >> 4, code & 15
            if ec < 15:
                slot = (epos + 15 - ec) & 15
                b, a, opp = efifo[slot]
            else:
                v, extra_at = read_vi(extra_at); a = hwm - v
                if v == 0: hwm += 1
                v, extra_at = read_vi(extra_at); b = hwm - v
                if v == 0: hwm += 1
                opp = 65535
            if cc == 0:
                c = hwm; hwm += 1
                if ec < 15:
                    pred[voff + c] = (a, b, opp)
            elif cc < 15:
                c = vfifo[(vpos + 16 - cc) & 15]
            else:
                v, extra_at = read_vi(extra_at); c = hwm - v
                if v == 0: hwm += 1
            out[k] = (a, b, c)
            for eu, ew, ed in ((a, b, c), (b, c, a), (c, a, b)):
                efifo[epos] = (eu, ew, ed); epos = (epos + 1) & 15
            for u in (a, b, c):
                vfifo[vpos] = u; vpos = (vpos + 1) & 15
        tris0.append(out); voff += pnv
    assert extra_at == i1_off

    tris1 = []
    code_at = i1_off; extra_at = i1_off + n1 // 3
    for row in tabla:
        pn1 = row[5]
        efifo = [(0, 0)] * 16; epos = 0
        vfifo = [0] * 16; vpos = 0
        ant = 0
        out = np.empty((pn1 // 3, 3), np.int64)
        for k in range(pn1 // 3):
            code = raw[code_at]; code_at += 1
            ec, cc = code >> 4, code & 15
            if ec < 15:
                b, a = efifo[(epos + 15 - ec) & 15]
            else:
                v, extra_at = read_vi(extra_at)
                ant = ant + (v >> 1) if (v & 1) == 0 else ant - (v >> 1) - 1; a = ant
                v, extra_at = read_vi(extra_at)
                ant = ant + (v >> 1) if (v & 1) == 0 else ant - (v >> 1) - 1; b = ant
            if cc < 15:
                c = vfifo[(vpos + 15 - cc) & 15]
            else:
                v, extra_at = read_vi(extra_at)
                ant = ant + (v >> 1) if (v & 1) == 0 else ant - (v >> 1) - 1; c = ant
            out[k] = (a, b, c)
            for eu, ew in ((a, b), (b, c), (c, a)):
                efifo[epos] = (eu, ew); epos = (epos + 1) & 15
            for u in (a, b, c):
                vfifo[vpos] = u; vpos = (vpos + 1) & 15
        tris1.append(out)
    assert extra_at == base_p

    p16 = [np.empty(nv, np.int64) for _ in range(8)]
    p8 = [np.empty(nv, np.int64) for _ in range(4)]
    ao255 = bool(pmask & (1 << 20))
    prev16 = [0] * 8; prev8 = [0] * 4
    voff = 0
    for row in tabla:
        pnv = row[3]
        for lv in range(pnv):
            gi = voff + lv
            pa, pb, pd = pred[gi]
            has_p = pd != 65535
            for j in range(8):
                if has_p:
                    if j < 3:
                        pr = (p16[j][voff + pa] + p16[j][voff + pb] - p16[j][voff + pd]) & 65535
                    elif j < 5:
                        na = p16[j][voff + pa]; na = na - 65536 if na >= 32768 else na
                        nb = p16[j][voff + pb]; nb = nb - 65536 if nb >= 32768 else nb
                        pr = ((na + nb) >> 1) & 65535
                    else:
                        pr = p16[j][voff + pa]
                else:
                    pr = prev16[j]
                lo = raw[poff[j * 2] + gi] if (pmask & (1 << (j * 2))) else 0
                hi = raw[poff[j * 2 + 1] + gi] if (pmask & (1 << (j * 2 + 1))) else 0
                z = lo | (hi << 8)
                dz = (z >> 1) ^ -(z & 1)
                val = (pr + dz) & 65535
                p16[j][gi] = val; prev16[j] = val
            for j in range(4):
                if j == 2 and ao255:
                    val = 255
                else:
                    pr = p8[j][voff + pa] if has_p else prev8[j]
                    b = raw[poff[16 + j] + gi] if (pmask & (1 << (16 + j))) else 0
                    dz = (b >> 1) ^ -(b & 1)
                    val = (pr + dz) & 255
                p8[j][gi] = val; prev8[j] = val
        voff += pnv
    return tabla, p16, p8, tris0, tris1


def canonical_tris(t):
    """Canonical cyclic rotation per triangle (preserves winding)."""
    out = np.empty_like(t)
    for k, (a, b, c) in enumerate(t):
        if a <= b and a <= c: out[k] = (a, b, c)
        elif b <= a and b <= c: out[k] = (b, c, a)
        else: out[k] = (c, a, b)
    return out


def repack_all():
    raiz = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    datos = os.path.join(raiz, 'assets', 'datos')
    tot_old = tot_new = 0
    for path in sorted(glob.glob(os.path.join(datos, '*.gz.bin'))):
        name = os.path.basename(path)
        old_gz = open(path, 'rb').read()
        raw = gzip.decompress(old_gz)
        magic = struct.unpack('<I', raw[:4])[0]
        if magic == 0x324D5548:  # HUM2 -> HUM3
            tabla, p16, p8, tris0, tris1 = read_hum2(raw)
            pos_l, nor_l, tan_l, ao_l, ten_l, qs_l = [], [], [], [], [], []
            voff = 0
            for row in tabla:
                pnv = row[3]
                s = slice(voff, voff + pnv)
                pos_l.append(np.stack([p16[0][s], p16[1][s], p16[2][s]], 1))
                nor_l.append(np.stack([p16[3][s], p16[4][s]], 1))
                qs_l.append(np.stack([p16[5][s], p16[6][s], p16[7][s]], 1))
                tan_l.append(np.stack([p8[0][s], p8[1][s]], 1))
                ao_l.append(p8[2][s]); ten_l.append(p8[3][s])
                voff += pnv
            new_raw = codificar(tabla, pos_l, nor_l, tan_l, ao_l, ten_l, qs_l, tris0, tris1)
            # Bit-exact verification
            t2, q16, q8, r0, r1 = decode_hum3_exact(new_raw)
            assert t2 == tabla
            for j in range(8):
                assert np.array_equal(p16[j], q16[j]), f"{name} p16[{j}] mismatch"
            assert np.array_equal(p8[2], q8[2]), f"{name} ao mismatch"
            assert np.array_equal(p8[3], q8[3]), f"{name} ten mismatch"
            voff = 0
            for row in tabla:
                tej, pnv = row[1], row[3]
                s = slice(voff, voff + pnv)
                if tej == 40:
                    m = p8[3][s] >= 128
                    assert np.array_equal(p8[0][s][m], q8[0][s][m]) and np.array_equal(p8[1][s][m], q8[1][s][m])
                elif tej in T_USES_T:
                    assert np.array_equal(p8[0][s], q8[0][s]) and np.array_equal(p8[1][s], q8[1][s])
                voff += pnv
            for k in range(len(tabla)):
                assert np.array_equal(canonical_tris(tris0[k]), canonical_tris(r0[k])), f"{name} i0 piece {k}"
                assert np.array_equal(canonical_tris(tris1[k]), canonical_tris(r1[k])), f"{name} i1 piece {k}"
            _, new_sz = guardar(path, new_raw)
        elif magic == 0x504D5548:  # HUMP -> HUMQ
            _, npelo, kpts, _ = struct.unpack('<4I', raw[:16])
            C = np.frombuffer(raw, np.uint8, npelo, 16)
            base = 16 + npelo; total = npelo * kpts
            Q = np.zeros((npelo, kpts, 3), np.int64)
            for e in range(3):
                lo = base + total * 2 * e; ant = 0
                for k in range(kpts):
                    for i in range(npelo):
                        at = lo + k * npelo + i
                        z = int(raw[at]) | (int(raw[at + total]) << 8)
                        d = (z >> 1) ^ -(z & 1)
                        prev = ant if k == 0 else Q[i, k - 1, e]
                        v = (prev + d) & 65535
                        if k == 0: ant = v
                        Q[i, k, e] = v
            new_raw = codificar_pelo(Q, C)
            # Verify bit-exact hair decode
            m2, n2, k2, _ = struct.unpack('<4I', new_raw[:16])
            assert m2 == MAGIC_HAIR and n2 == npelo and k2 == kpts
            Q2 = np.zeros((npelo, kpts, 3), np.int64)
            for e in range(3):
                lo = base + total * 2 * e; ant = 0
                for k in range(kpts):
                    for i in range(npelo):
                        at = lo + k * npelo + i
                        z = int(new_raw[at]) | (int(new_raw[at + total]) << 8)
                        d = (z >> 1) ^ -(z & 1)
                        if k == 0: prev = ant
                        elif k == 1: prev = Q2[i, 0, e]
                        else: prev = (2 * Q2[i, k - 1, e] - Q2[i, k - 2, e]) & 65535
                        v = (prev + d) & 65535
                        if k == 0: ant = v
                        Q2[i, k, e] = v
            assert np.array_equal(Q, Q2), "pelo bit-exact mismatch"
            _, new_sz = guardar(path, new_raw)
        elif magic in (MAGIC_MESH, MAGIC_HAIR):
            _, new_sz = guardar(path, raw)
        else:
            _, new_sz = guardar(path, raw)
        tot_old += len(old_gz); tot_new += new_sz
        print(f'{name:22s} {len(old_gz):8d} -> {new_sz:8d} ({(new_sz/len(old_gz)-1)*100:+5.1f}%) OK')
    print(f'TOTAL ALL: {tot_old/1048576:.2f} MB -> {tot_new/1048576:.2f} MB ({(tot_new/tot_old-1)*100:+5.1f}%)')


if __name__ == '__main__':
    repack_all()
