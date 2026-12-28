from bundles import bend, fascia, shell
from geometry import (
    blue,
    color,
    cos,
    line,
    np,
    pack,
    polar,
    red,
    rotate,
    sin,
    stack,
    tau,
)

title = "Músculo esquelético"
scale = 1600


def make(s):
    epi = s.part(
        "Epimisio",
        "Epimysium",
        "tendon",
        "Esta envoltura de tejido conectivo rodea el músculo y se continúa con el tendón.",
    )
    peri = s.part(
        "Perimisio",
        "Perimysium",
        "membrana",
        "Separa los fascículos musculares. Por aquí pasan vasos y nervios que llegan a las fibras.",
    )
    art = s.part(
        "Arteriola",
        "Arteriola",
        "arteria",
        "Lleva sangre a los capilares que rodean las fibras musculares.",
    )
    ven = s.part(
        "Vénula",
        "Venula",
        "vena",
        "Recoge la sangre que sale de los capilares del músculo.",
    )
    cell = s.part(
        "Fibra muscular",
        "Myofibra striata skeletalis",
        "musculo",
        "Cada fibra es una célula alargada con muchos núcleos. Varias fibras forman un fascículo.",
    )
    nuc = s.part(
        "Núcleo periférico",
        "Nucleus",
        "organo",
        "En la fibra muscular esquelética madura, los núcleos suelen estar justo debajo de la membrana celular.",
    )
    cap = s.part(
        "Capilar",
        "Vas capillare",
        "arteria",
        "Los capilares siguen el trayecto de las fibras y les entregan oxígeno y nutrientes.",
    )
    sarc = s.part(
        "Sarcolema",
        "Sarcolemma",
        "membrana",
        "La membrana de la fibra conduce la señal eléctrica que inicia la contracción.",
    )
    myo = s.part(
        "Miofibrilla",
        "Myofibrilla",
        "musculo",
        "Los sarcómeros se encadenan en cada miofibrilla. Sus bandas alineadas dan al músculo su aspecto estriado.",
    )
    zline = s.part(
        "Disco Z",
        "Discus Z",
        "tendon",
        "Cada sarcómero se extiende de un disco Z al siguiente. Los filamentos finos se anclan a estos discos.",
    )
    aband = s.part(
        "Banda A",
        "Discus anisotropicus",
        "musculo",
        "Su ancho corresponde a la longitud de los filamentos gruesos. En sus extremos se superponen la actina y la miosina.",
    )
    iband = s.part(
        "Banda I",
        "Discus isotropicus",
        "musculo",
        "Esta franja clara contiene filamentos finos y se acorta durante la contracción. El disco Z la divide en dos.",
    )
    thick = s.part(
        "Filamento grueso",
        "Myofilamentum crassum",
        "musculo",
        "Las cabezas de miosina se unen a la actina y tiran de ella hacia el centro del sarcómero.",
    )
    thin = s.part(
        "Filamento fino",
        "Myofilamentum tenue",
        "tendon",
        "Dos cadenas de actina se enrollan en hélice. Durante la contracción se deslizan entre los filamentos gruesos.",
    )
    fasc = s.part(
        "Fascículo muscular",
        "Fasciculus muscularis",
        "musculo",
        "Este grupo de fibras comparte una envoltura de perimisio por la que pasan vasos y nervios.",
    )
    unit = s.part(
        "Sarcómero",
        "Sarcomerum",
        "musculo",
        "Es la unidad contráctil de la miofibrilla. Al deslizarse la actina sobre la miosina, los discos Z se acercan.",
    )
    mline = s.part(
        "Línea M",
        "Linea M",
        "musculo",
        "En el centro del sarcómero, varias proteínas mantienen alineados los filamentos gruesos.",
    )
    rng = s.rng
    s.orientation = rotate(18, 36, -3)
    s.warp = bend
    base = -1.13
    fascia(s, epi, art, ven, 0.573, base, -0.72)
    centers, outline = pack(7, 0.544, 19)
    hero = np.argmin(centers[:, 1])
    for j, o in enumerate(centers):
        main = j == hero
        border = outline(j, 56)
        end = -0.155 if main else rng.uniform(-0.635, -0.52)
        shell(
            s,
            peri,
            o,
            border * 0.976,
            base + 0.005,
            end,
            0.009,
            "e2ad95",
            17 if main else 8,
        )
        a = np.arange(56) * tau / 56
        radial = np.linalg.norm(border, axis=1)

        def radius(angle, a=a, radial=radial):
            return np.interp(angle % tau, a, radial, period=tau)

        if main:
            for h in range(10):
                z = line(-0.735, end, 29)
                ang = tau * h / 10 + 0.16 * cos(8 * z + h) + 0.055 * sin(22 * z + h)
                s.tube(
                    art if h % 2 else ven,
                    polar(0.977 * radius(ang), ang, z) + [*o, 0],
                    0.0075,
                    red if h % 2 else blue,
                    8,
                )
                for branch in [6, 16]:
                    u = line(0, 1, 12)
                    angle = (
                        ang[branch] + 0.31 * u + 0.048 * sin(u * 8 + h) - 0.048 * sin(h)
                    )
                    d = 0.977 * radius(angle) - 0.014 * u**5
                    p = polar(d, angle, z[branch] + 0.147 * u + 0.016 * sin(7 * u))
                    s.tube(cap, p + [*o, 0], 0.0037 - 0.002 * u, "972938", 5)
        pts, poly = pack(26 if main else 23, seed=j + 5)
        chosen = np.argmin(np.linalg.norm(pts - [0.13, -0.52], axis=1))
        for i, q in enumerate(pts):
            special = i == chosen and main
            d = poly(i, 14) * 0.915
            b = q + d
            xy = o + b * radius(np.arctan2(b[:, 1], b[:, 0]))[:, None] * 0.905
            origin = xy.mean(0)
            h = end + rng.uniform(0.028, 0.086) + (0.153 + 0.073 * q[1] if main else 0)
            if special:
                h = 0.285
            z = line(base + 0.009, h, 55 if main else 9)[:, None]
            az = np.arange(14)[None, :] * tau / 14
            xy = (
                origin
                + (xy - origin)
                * (1 + 0.028 * sin(10 * z + 3 * az) + 0.013 * cos(25 * z + 5 * az))[
                    ..., None
                ]
            )
            v = stack(xy[:, :, 0], xy[:, :, 1], z + 0.001 * cos(az * 3 + i))
            c = color(rng.choice(["a34037", "ae4037", "b3463b", "98352f", "b95647"]))
            # Keep the striation in object space, phase locked across adjacent fibers.
            value = 1 + 0.05 * cos(3 * az + j) + 0.035 * sin(5 * az + i)
            if main:
                value = value + 0.17 * sin(88 * z + 0.38 * cos(az + i)) * np.clip(
                    (z + 0.235) * 18, 0, 1
                )
            s.capped(
                cell if main else fasc, v, value[..., None] * c, [0, 0, 1], bevel=True
            )
            if main:
                for k in range(2):
                    m = rng.integers(14)
                    p = v[rng.integers(44, 53), m]
                    s.ball(nuc, p, [0.008, 0.009, 0.029], "663648", 9, 6, tangent=True)
                if not special:
                    p = v[30:, rng.integers(14)].copy()
                    p[:, 0] += 0.003 * sin(31 * p[:, 2])
                    s.tube(cap, p, 0.0042, "882330", 6)
                    if q[1] < -0.2:
                        p = v[36:, 10].copy()
                        p[:, 0] += 0.004 * sin(36 * p[:, 2] + i)
                        s.tube(cap, p, 0.004, "891f32", 6)
            if special:
                detail(
                    s,
                    origin,
                    h,
                    sarc,
                    nuc,
                    myo,
                    zline,
                    aband,
                    iband,
                    thick,
                    thin,
                    unit,
                    mline,
                )


def detail(s, o, h, sarc, nuc, myo, zline, aband, iband, thick, thin, unit, mline):
    # The successive cut faces magnify the fibril and finally its terminal lattice.
    a = np.arange(64) * tau / 64
    z = line(h - 0.025, 0.52, 31)[:, None]
    r = 0.038 + 0.065 * np.clip((z - h) / 0.235, 0, 1) ** 1.15
    v = polar(r, a, z + 0.011 * sin(a * 2) + 0.005 * cos(a * 5)) + [*o, 0]
    s.wall(sarc, v, polar(r - 0.004, a, v[:, :, 2]) + [*o, 0], "ba5141", [0, 0, 1])
    for i in range(28):
        z = line(h - 0.016, 0.5, 22)
        u = tau * i / 28 + 0.02 * sin(31 * z + i)
        radius = 0.038 + 0.065 * np.clip((z - h) / 0.235, 0, 1) ** 1.15
        s.tube(sarc, polar(radius, u, z) + [*o, 0], 0.0015, "df8164", 5)
    for j in [12, 28, 46, 57]:
        s.ball(
            nuc,
            v[19, j],
            [0.012, 0.01, 0.037],
            "613544",
            12,
            7,
            axis=v[20, j] - v[18, j],
        )
    pts, poly = pack(43, 0.096, 27)
    chosen = np.argmin(np.linalg.norm(pts - [0.018, -0.06], axis=1))
    for j, p in enumerate(pts):
        z = line(0.27, 0.669 if j == chosen else s.rng.uniform(0.558, 0.652), 43)[
            :, None
        ]
        multiplier = 0.325 + 0.675 * np.clip((z - h) / 0.235, 0, 1) ** 1.15
        x, y = (o + multiplier[..., None] * (p + poly(j, 10) * 0.92)).transpose(2, 0, 1)
        # Alternating I and A bands, with a narrow Z disc through each light band.
        phase = tau * (z - 0.666) / 0.055 + 0.23 * sin(j)
        disc = np.maximum(0, cos(phase)) ** 8
        intensity = 1.0 + np.clip((z - 0.48) * 31, 0, 1) * (
            0.42 * cos(phase) - 0.62 * disc + 0.082 * cos(2 * phase)
        )
        s.capped(
            myo,
            stack(x, y, z),
            color("b54d41") * intensity[..., None],
            [0, 0, 1],
            noise=0.009,
            bevel=True,
        )
    o = o + pts[chosen]
    a = np.arange(36) * tau / 36

    def band(k, start, end, c):
        z = line(start, end, 5)[:, None]
        r = 0.014 + 0.038 * np.clip((z - 0.66) / 0.09, 0, 1) ** 1.5
        v = polar(
            r * (1 + 0.035 * sin(a * 7 + 8 * z) + 0.019 * cos(a * 11 + 2 * z)),
            a,
            z + 0.0012 * sin(a * 3 + 8 * z),
        )
        s.capped(unit if end < 0.767 else k, v + [*o, 0], c, [0, 0, 1], bevel=True)

    for j in range(3):
        z = 0.666 + 0.1 * j
        band(zline, z, z + 0.005, "542335")
        band(iband, z + 0.0047, z + 0.019, "eaa37b")
        band(aband, z + 0.0187, z + 0.044, "99332e")
        band(aband, z + 0.0437, z + 0.051, "cd6351")
        band(mline, z + 0.0507, z + 0.054, "8c352e")
        band(aband, z + 0.0537, z + 0.061, "cd6351")
        band(aband, z + 0.0607, z + 0.086, "99332e")
        band(iband, z + 0.0857, z + 0.1003, "eaa37b")
    band(zline, 0.966, 0.972, "542335")
    lattice = (
        np.array([(i + 0.5 * j, 0.866 * j) for i in range(-3, 4) for j in range(-3, 4)])
        * 0.017
    )
    for p in lattice:
        if np.linalg.norm(p) < 0.039:
            z = line(1.006, 1.082, 14)
            s.tube(thick, stack(*(o + p), z), 0.0037, "a73533", 9, soft=0.48)
            for i in range(10):
                a = i * 2.4 + 127 * p[0] - 81 * p[1]
                u = line(0, 1, 5)
                s.tube(
                    thick,
                    polar(0.003 + 0.004 * u, a + 0.5 * u, 1.009 + i * 0.007 + 0.004 * u)
                    + [*o + p, 0],
                    0.001 + 0.0008 * u,
                    "d26f4a",
                    5,
                )
        for b in [-1, 1]:
            q = p + [0, b * 0.0098]
            if np.linalg.norm(q) > 0.045:
                continue
            for phase in [0, np.pi]:
                z = line(0.97, 1.055, 24)
                s.tube(
                    thin,
                    polar(0.00094, phase + z * 198, z) + [*o + q, 0],
                    0.00114,
                    "f4bf87",
                    5,
                )
