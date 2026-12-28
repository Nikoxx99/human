from geometry import (
    blue,
    color,
    cos,
    frame,
    line,
    np,
    path,
    polar,
    red,
    sin,
    stack,
    tau,
    unit,
)

title = "Alvéolos pulmonares"
scale = 960


def make(s):
    terminal = s.part(
        "Bronquiolo terminal",
        "Bronchiolus terminalis",
        "organo",
        "Es el último segmento que solo conduce aire. Su pared carece de cartílago y de alvéolos.",
    )
    duct = s.part(
        "Conducto alveolar",
        "Ductus alveolaris",
        "membrana",
        "Los alvéolos se abren a lo largo de este conducto, que lleva el aire a los sacos alveolares.",
    )
    wall = s.part(
        "Tabique alveolar",
        "Septum interalveolare",
        "membrana",
        "Separa los espacios aéreos vecinos y contiene una red de capilares y fibras elásticas.",
    )
    cap = s.part(
        "Capilar pulmonar",
        "Vas capillare pulmonale",
        "arteria",
        "Aquí la sangre recibe oxígeno del aire alveolar y libera dióxido de carbono.",
    )
    pneu = s.part(
        "Neumocito de tipo I",
        "Pneumocytus typus I",
        "organo",
        "Estas células planas cubren la mayor parte de la superficie alveolar. El oxígeno y el dióxido de carbono atraviesan su delgado citoplasma.",
    )
    secret = s.part(
        "Neumocito de tipo II",
        "Pneumocytus typus II",
        "organo",
        "Produce surfactante, una mezcla que reduce la tensión superficial y ayuda a mantener abierto el alvéolo al espirar.",
    )
    blood = s.part(
        "Glóbulo rojo",
        "Erythrocytus",
        "sangre",
        "Al pasar por el capilar, la hemoglobina del glóbulo rojo capta oxígeno y lo transporta hacia los tejidos.",
    )
    art = s.part(
        "Arteriola pulmonar",
        "Arteriola pulmonalis",
        "arteria",
        "Trae sangre con poco oxígeno desde las ramas de la arteria pulmonar hasta la red capilar.",
    )
    ven = s.part(
        "Vénula pulmonar",
        "Venula pulmonalis",
        "vena",
        "Conduce sangre oxigenada desde los capilares alveolares hacia las venas pulmonares.",
    )
    smooth = s.part(
        "Músculo liso bronquiolar",
        "Musculus levis",
        "musculo",
        "La contracción de las células musculares de la pared reduce el diámetro del bronquiolo.",
    )
    resp = s.part(
        "Bronquiolo respiratorio",
        "Bronchiolus respiratorius",
        "organo",
        "En su pared aparecen los primeros alvéolos. Este segmento conduce aire y también participa en el intercambio de gases.",
    )

    def airway(z):
        return stack(-0.32 * z + 0.046 * sin(7 * z), 0.07 * cos(6 * z) + 0.017, z)

    for k, start, end, r1, r2 in [
        (terminal, 0.61, 1.05, 0.127, 0.169),
        (resp, 0.275, 0.61, 0.095, 0.126),
        (duct, -0.39, 0.275, 0.081, 0.094),
    ]:
        z = line(start, end, 25)[:, None]
        a = np.arange(56) * tau / 56
        r = line(r1, r2, 25)[:, None] * (
            1 + 0.037 * sin(5 * a + 6 * z) + 0.019 * sin(13 * a + 3 * z)
        )
        s.wall(
            k,
            airway(z) + polar(r, a),
            airway(z) + polar(r * 0.73, a),
            "e6aa90",
            [0, 0, 1],
        )
        if k == terminal:
            for i in range(12):
                a = line(0, tau, 42)
                z = (
                    start
                    + 0.033 * (i + 1)
                    + 0.014 * sin(2 * a + i * 0.2)
                    + 0.006 * cos(3 * a - i * 0.5)
                )
                r = (r1 + (z - start) / (end - start) * (r2 - r1)) * (
                    1 + 0.034 * sin(5 * a + 6 * z)
                )
                s.tube(
                    smooth,
                    airway(z) + polar(r, a, z * 0),
                    0.008 * (1 + 0.21 * cos(4 * a + i)),
                    "b66354",
                    7,
                )
    for sign, k, c in [(-1, art, blue), (1, ven, red)]:
        z = line(-0.27, 0.973, 44)
        s.tube(
            k,
            airway(z)
            + stack(sign * (0.141 + 0.059 * z), -0.087 + 0.063 * sin(z * 7), 0),
            (0.034 + 0.012 * z) * (1 + 0.073 * sin(12 * z + sign)),
            c,
            12,
        )
    centers = [
        (0.018, -0.746, -0.285, 0.405),
        (-0.482, -0.122, -0.434, 0.323),
        (0.536, -0.028, -0.449, 0.337),
        (-0.456, 0.394, -0.207, 0.326),
        (0.14, 0.417, -0.314, 0.376),
        (-0.487, -0.217, 0.136, 0.277),
        (0.428, -0.112, 0.126, 0.317),
        (0.012, 0.326, 0.165, 0.287),
        (-0.03, -0.294, 0.272, 0.201),
    ]
    for i, (x, y, z, r) in enumerate(centers):
        p = np.array([x, y, z])
        start = airway(max(z, -0.33) + 0.102)
        end = p + unit(start - p) * r * 0.97
        if i != 0:
            s.tube(
                duct,
                path([start, 0.53 * start + 0.47 * end + [0, 0, 0.016], end], 15),
                0.079,
                "e1a281",
                12,
            )
        for sign, k, c in [(-1, art, blue), (1, ven, red)]:
            q = start + np.array([0.144 * sign, -0.085, 0])
            dest = p + unit(q - p + [0.19 * sign, 0, 0.15]) * r * 1.045
            s.tube(
                k,
                path(
                    [q, 0.56 * q + 0.44 * dest + [sign * 0.06, -0.035, 0.047], dest], 15
                ),
                0.021,
                c,
                9,
            )
        dome(s, p, r, i, wall, cap, pneu, secret, blood, duct, start)


def dome(s, p, r, i, wall, cap, pneu, secret, blood, duct, start):
    hero = i == 0
    rng = s.rng
    basis = frame([0.16, -1, 0.259] if hero else unit(p + [0, -0.1, -0.08]))

    def surface(a, b, gain=1):
        d = polar(cos(b), a, sin(b))
        u, v, w = np.moveaxis(d, -1, 0)
        ampl = (
            1
            + 0.054 * sin(u * 6 + v * 3 + i)
            + 0.045 * cos(4 * v + 4 * w)
            + 0.028 * sin(7 * w + 3 * u + i)
        )
        return p + (d * (ampl * gain * r)[..., None]) @ basis

    u = 0.345 if hero else 1.563
    a = np.arange(56 if hero else 32) * tau / (56 if hero else 32)
    b = line(-1.297, u, 26 if hero else 17)[:, None]
    s.wall(wall, surface(a, b), surface(a, b, 0.954), "e5a38b", noise=0.062)
    if hero:
        u0 = line(0, 1, 18)[:, None, None]

        def duct_wall(inner):
            mouth = surface(a, -1.297, 0.954 if inner else 1)
            far = start + polar(0.062 if inner else 0.08, a) @ basis
            flare = unit(mouth - mouth.mean(0))
            return (
                far * (1 - u0)
                + mouth * u0
                + (0.004 if inner else 0.006) * flare * u0**6
                - 0.014 * flare * sin(u0 * tau / 2)
                + 0.003 * basis[2] * u0**5
            )

        s.wall(duct, duct_wall(False), duct_wall(True), "d5917b")
    # Capillary plexus of staggered arcs with shared transverse anastomoses.
    count = 11 if hero else 10
    step = (u + 1.228) / count
    for j in range(count):
        base = -1.194 + step * j

        def latitude(a, j=j, base=base):
            amplitude = 0.55 + 0.45 * cos(base)
            # Rings shrink toward the pole; damp the waves so they stay round cells.
            if not hero and base > 0:
                amplitude *= min(1, cos(base) / 0.62) ** 1.6
            return base + amplitude * (
                0.062 * sin(5 * a + 0.53 * j + i)
                + 0.049 * cos(a * 9 + j * 0.6)
                + 0.024 * sin(13 * a - j * 0.86)
            )

        for l in range(4):
            a = line(tau * l / 4, tau * (l + 1) / 4, 18 if hero else 12)
            gain = 1.004
            c = color("ac3130") * (0.5 + 0.5 * sin(a[:, None])) + color("694059") * (
                0.5 - 0.5 * sin(a[:, None])
            )
            s.tube(
                cap,
                surface(a, latitude(a), gain),
                r * 0.022 * (1 + 0.17 * sin(11 * a + i)),
                c[:, None],
                6,
            )
        if not j:
            continue
        segments = 12 if hero else max(5, int(16 * cos(base)))
        for l in range(segments):
            a = tau * (l + 0.5 * (j % 2) + rng.uniform(-0.26, 0.26)) / segments
            t = line(0, 1, 7)
            theta = a + 0.046 * sin(4 * t + j)
            b = (1 - t) * latitude(theta, j - 1, base - step) + t * latitude(theta)
            s.tube(
                cap,
                surface(theta, b, gain),
                r * 0.021 * (1 + 0.13 * sin(5 * t + l)),
                "a23942" if sin(a) > 0 else "763b54",
                6,
            )
    if not hero:
        # Continue the mesh over the dome rather than ending at a polar ring.
        hub = 0.06 * np.array([cos(i * 2.1), sin(i * 2.1)])
        for h in range(3):
            a = h * tau / 3 + i * 0.672 + 0.35 * sin(3.7 * h + i)
            rim = (tau / 4 - latitude(a)) * np.array([cos(a), sin(a)])
            t = line(0, 1, 9)[:, None]
            bend = 0.03 * sin(t * tau / 2) * np.array([-sin(a), cos(a)])
            x, y = (rim * (1 - t) + hub * t + bend).T
            q = tau / 4 - np.hypot(x, y)
            s.tube(cap, surface(np.arctan2(y, x), q, 1.005), r * 0.020, "8b3c49", 6)
        return
    for j in range(84):
        a = rng.uniform(0, tau)
        b = np.arcsin(rng.uniform(-0.947, 0.201))
        q = surface(a, b, 0.948)
        axis = unit(q - p)
        if j % 6:
            s.ball(pneu, q, [0.041, 0.031, 0.01], "d98a7c", 10, 6, axis=axis)
            s.ball(
                pneu, q - 0.007 * axis, [0.015, 0.01, 0.006], "914a4d", 7, 5, axis=axis
            )
        else:
            s.ball(
                secret,
                q,
                [0.031, 0.029, 0.035],
                "eacbae",
                12,
                8,
                axis=axis,
                rough=0.088,
            )
            for l in range(11):
                h = unit(rng.normal(size=3) - axis)
                s.ball(secret, q + h * 0.031, 0.005, "ead4b3", 5, 4)
    # Open the capillary along the exposed lip to see erythrocytes in its lumen.
    a = line(0, tau, 145)
    q = surface(a, u, 1.006)
    axis = unit(np.gradient(q, axis=0))
    radial = unit(q - p)
    normal = unit(np.cross(radial, axis))
    angles = line(tau * 0.49, tau * 1.01, 12)
    contour = np.concatenate([polar(0.02, angles), polar(0.016, angles[::-1])])
    vessel = (
        q[:, None]
        + radial[:, None] * contour[:, 0, None]
        + normal[:, None] * contour[:, 1, None]
    )
    s.grid(cap, vessel[:-1], "b05a53", loop=True, flip=True)
    for j in range(0, 144, 2):
        if rng.random() < 0.18:
            continue
        h = q[j] + rng.uniform(-0.006, 0.006) * axis[j]
        s.ball(
            blood,
            h,
            [0.013, 0.013, 0.005],
            "b72726",
            10,
            8,
            axis=axis[j] + rng.uniform(0.25, 1.52) * basis[2],
            rbc=True,
        )
