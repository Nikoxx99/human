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

title = "Nervio periférico"
scale = 820


def make(s):
    epi = s.part(
        "Epineuro",
        "Epineurium",
        "tendon",
        "El tejido conectivo que envuelve el nervio también ocupa el espacio entre sus fascículos.",
    )
    peri = s.part(
        "Perineuro",
        "Perineurium",
        "membrana",
        "Varias capas de células planas rodean cada fascículo y regulan el paso de sustancias hacia su interior.",
    )
    art = s.part(
        "Arteriola del nervio",
        "Arteriola nervi",
        "arteria",
        "Las arteriolas se ramifican dentro del nervio y alimentan los capilares de los fascículos.",
    )
    ven = s.part(
        "Vénula del nervio",
        "Venula nervi",
        "vena",
        "Las vénulas recogen la sangre de los capilares que nutren el nervio.",
    )
    endo = s.part(
        "Endoneuro",
        "Endoneurium",
        "tendon",
        "Una red delicada de colágeno sostiene cada fibra nerviosa dentro del fascículo.",
    )
    axon = s.part(
        "Axón",
        "Axon",
        "nervio",
        "Esta prolongación de la neurona conduce impulsos hacia otras neuronas, músculos o glándulas.",
    )
    myelin = s.part(
        "Vaina de mielina",
        "Vagina myelini",
        "membrana",
        "La membrana de una célula de Schwann se enrolla alrededor de un tramo del axón y forma capas aislantes.",
    )
    schwann = s.part(
        "Célula de Schwann",
        "Neurolemmocytus",
        "nervio",
        "Cada célula de Schwann que produce mielina cubre un solo segmento de un axón periférico. Su núcleo queda por fuera de la mielina.",
    )
    node = s.part(
        "Nodo de Ranvier",
        "Nodus neurofibrae",
        "nervio",
        "En este breve intervalo entre vainas de mielina, los canales de sodio permiten regenerar el impulso nervioso.",
    )
    s.orientation = rotate(25, -32, 0)
    s.warp = bend
    rng = s.rng
    base = -1.09
    fascia(s, epi, art, ven, 0.546, base, -0.59)
    centers, outline = pack(8, 0.514, 23)
    hero = np.argmin(centers[:, 1] + 0.4 * centers[:, 0])
    for j, o in enumerate(centers):
        main = j == hero
        end = -0.024 if main else rng.uniform(-0.47, -0.24)
        border = outline(j, 60)
        shell(
            s,
            peri,
            o,
            border * 0.978,
            base + 0.004,
            end,
            0.011,
            "ead2a7",
            17 if main else 9,
        )
        a = np.arange(60) * tau / 60

        def radius(q, a=a, border=border):
            return np.interp(q, a, np.linalg.norm(border, axis=1), period=tau)

        if main:
            for i in range(46):
                z = line(-0.66, end - 0.015, 24)
                angle = (
                    tau * i / 46
                    + 0.13 * sin(z * 7 + i * 0.52)
                    + 0.3 * z
                    + 0.04 * sin(23 * z + i * 0.42)
                )
                s.tube(
                    peri,
                    polar(0.981 * radius(angle), angle, z) + [*o, 0],
                    0.0026,
                    "f8d6a4",
                    5,
                )
            for i in range(4):
                z = line(-0.66, end - 0.015, 25)
                angle = (
                    tau * i / 4
                    + 0.43 * sin(z * 4 + i * 0.552)
                    + 0.055 * sin(z * 23 + i * 0.37)
                )
                s.tube(
                    art if i % 2 else ven,
                    polar(0.993 * radius(angle), angle, z) + [*o, 0],
                    0.005,
                    red if i % 2 else blue,
                    7,
                )
        pts, poly = pack(31 if main else 21, seed=45 + j)
        lead = np.argmin(np.linalg.norm(pts - [-0.1, -0.43], axis=1))
        for i, p in enumerate(pts):
            theta = np.arctan2(*p[::-1])
            origin = o + 0.873 * p * radius(theta)
            r = np.linalg.norm(poly(i, 16), axis=1).min() * radius(theta) * 0.81
            r *= rng.uniform(0.74, 1.07)
            tip = end + rng.uniform(0.021, 0.081)
            if main:
                tip += 0.13 + 0.23 * (p[1] + 0.4) + rng.uniform(0.015, 0.156)
            if main and i == lead:
                large(s, origin, r, axon, myelin, schwann, node)
                continue
            z = line(base + 0.012, tip, 15 if main else 6)[:, None]
            a = np.arange(10) * tau / 10
            gap = rng.uniform(0.48, 0.74)
            ax = r * gap

            def strand(z, origin=origin, r=r, i=i, j=j):
                return stack(
                    origin[0] + 0.19 * r * cos(z * 14 + i),
                    origin[1] + 0.17 * r * sin(z * 12 + j + i),
                    z,
                )

            if i % 6:
                u = strand(z)
                s.wall(
                    myelin,
                    u + polar(r * (1 + 0.061 * sin(z * 17 + 2 * a + j)), a),
                    u + polar(ax * 0.99, a),
                    rng.choice(["edcf98", "f1deac", "e8d8b9", "ebd2af"]),
                    [0, 0, 1],
                )
                if main:
                    xyz = strand(tip * 0.65) + polar(r, theta)
                    s.ball(
                        schwann,
                        xyz,
                        [r * 0.39, r * 0.34, r * 1.28],
                        "a57966",
                        10,
                        7,
                        tangent=True,
                    )
            else:
                ax *= 0.74
            zz = line(base, tip + rng.uniform(0.002, 0.028), 14 if main else 5)
            s.tube(
                axon,
                strand(zz),
                ax * (1 + 0.062 * cos(17 * zz + i)),
                "cb7939",
                9,
                soft=0.08,
            )
            if i % 3 == 0:
                s.tube(
                    endo,
                    strand(zz) + polar(r if i % 6 else ax, theta + 0.23 * zz),
                    0.0024,
                    "efc7a0",
                    5,
                )


def large(s, o, r, axon, myelin, schwann, node):
    # A continuous membrane winds five turns around each internode.
    def center(z):
        u = np.clip(z - 0.31, 0, None)
        return stack(
            o[0] - 0.24 * u + 0.04 * sin(u * 7), o[1] - 0.14 * u - 0.05 * sin(4 * u), z
        )

    def radius(z):
        return r + (0.077 - r) * np.clip((z - 0.345) / 0.216, 0, 1)

    intervals = [(-0.05, 0.522), (0.549, 0.812), (0.851, 1.083)]
    for j, (start, end) in enumerate(intervals):
        z = line(start, end, 22)[:, None]
        a = line(0, 5 * tau, 171)
        profile = 0.19 + 0.81 * np.sin(
            np.clip(np.minimum(z - start, end - z) / 0.061, 0, 1) * tau / 4
        )
        if j == 2:
            profile = 0.25 + 0.75 * np.sin(np.clip((z - start) / 0.049, 0, 1) * tau / 4)
        w = z - 0.089 * (a / (tau * 5)) * np.clip((z - 0.935) / 0.148, 0, 1)
        rr = radius(w) * (
            1 + profile * (0.027 * sin(3 * a + 15 * w) + 0.023 * cos(2 * a - 22 * w))
        )
        outer = center(w) + polar(rr * (0.602 + (0.071 + 0.071 * a / tau) * profile), a)
        inner = center(w) + polar(rr * (0.602 + (0.004 + 0.071 * a / tau) * profile), a)
        layers = np.concatenate([outer, inner[:, ::-1]], axis=1)
        rgb = (
            color("ead4ad")
            * (1 + 0.11 * sin(a * 0.5 + j) - 0.09 * cos(a * 0.2))[:, None]
        )
        s.channel(myelin, layers, np.vstack([rgb, rgb[::-1] * 0.88]), [0, 0, 1])
        mid = end - [0.092, 0.14, 0.129][j]
        a = [-1.74, -0.56, -1.37][j]
        pos = center(mid) + polar(radius(mid) * 0.907, a)
        s.ball(
            schwann,
            pos,
            [0.029, 0.020, 0.082],
            "d2a17b",
            17,
            10,
            axis=center(mid + 0.01) - center(mid - 0.01),
        )
        s.ball(
            schwann,
            pos + polar(0.015, a),
            [0.016, 0.013, 0.038 + 0.006 * j],
            "764552",
            15,
            9,
            axis=center(mid + 0.01) - center(mid - 0.01),
        )
        zz = line(start, end, 18)

        def core(k, z, r, c):
            a0 = np.arange(26) * tau / 26
            s.capped(
                k,
                center(z[:, None]) + polar(radius(z[:, None]) * r, a0),
                c,
                [0, 0, 1],
                bevel=True,
            )

        core(axon, zz, 0.58, "c7742b")
        if j < 2:
            zz = line(end - 0.001, intervals[j + 1][0] + 0.001, 8)
            core(node, zz, 0.585, "ad5127")
    z = line(1.082, 1.174, 8)
    core(axon, z, 0.58, "c7742b")
    # Expose small longitudinal bundles in the axoplasm at the final cut.
    pts, _ = pack(21, 0.038, 44)
    for offset in pts:
        z = line(1.169, s.rng.uniform(1.177, 1.183), 3)
        s.tube(axon, center(z) + [*offset, 0], 0.0041, "ecac58", 7, soft=0.24)
