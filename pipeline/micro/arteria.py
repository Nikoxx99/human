from geometry import cos, line, np, polar, rotate, sin, stack, tau, unit

title = "Arteria muscular"
scale = 620


def make(s):
    adv = s.part(
        "Túnica adventicia",
        "Tunica adventitia",
        "tendon",
        "El colágeno de la capa exterior sostiene la arteria y la une al tejido que la rodea.",
    )
    media = s.part(
        "Túnica media",
        "Tunica media",
        "musculo",
        "La contracción del músculo liso estrecha la arteria y regula el flujo de sangre.",
    )
    elastic = s.part(
        "Lámina elástica interna",
        "Lamina elastica interna",
        "tendon",
        "Esta lámina ondulada de elastina separa la túnica íntima de la media y permite que la pared se distienda.",
    )
    intima = s.part(
        "Túnica íntima",
        "Tunica intima",
        "membrana",
        "Es la capa más interna de la pared arterial. Incluye el endotelio y el tejido conectivo que lo sostiene.",
    )
    endo = s.part(
        "Endotelio",
        "Endothelium",
        "membrana",
        "Una sola capa de células planas está en contacto con la sangre y regula el intercambio con la pared del vaso.",
    )
    muscle = s.part(
        "Célula muscular lisa",
        "Myocytus levis",
        "musculo",
        "Estas células alargadas se disponen alrededor de la luz. Cada una tiene un núcleo central.",
    )
    rbc = s.part(
        "Glóbulo rojo",
        "Erythrocytus",
        "sangre",
        "El disco bicóncavo se deforma al pasar por los capilares. La hemoglobina de su interior transporta oxígeno.",
    )
    wbc = s.part(
        "Glóbulo blanco",
        "Leucocytus",
        "organo",
        "Los leucocitos contribuyen a la defensa del cuerpo. Algunos atraviesan el endotelio para llegar a los tejidos.",
    )
    platelet = s.part(
        "Plaqueta",
        "Thrombocytus",
        "sangre",
        "Este fragmento celular se adhiere a la pared lesionada del vaso y ayuda a detener el sangrado.",
    )
    elastout = s.part(
        "Lámina elástica externa",
        "Lamina elastica externa",
        "tendon",
        "Esta capa de fibras elásticas marca el límite entre la túnica media y la adventicia.",
    )
    rng = s.rng
    s.orientation = rotate(28, -33, 4)

    def warp(v):
        x, y, z = v.T
        return stack(
            x + 0.031 * cos(z * 3) + 0.009 * sin(9 * y + 2 * z),
            y + 0.032 * sin(z * 4) + 0.008 * cos(11 * x + z),
            z + 0.015 * sin(5 * x + 3 * y),
        )

    s.warp = warp
    a = np.arange(168) * tau / 168
    base = -0.95

    def tip(theta, index):
        step = [0, 0.132, 0.245, 0.64, 0.727][index]
        return (
            0.9
            - step
            - (0.93 - 0.047 * index)
            * (0.5 + 0.5 * np.tanh(4 * (cos(theta + 1.5) - 0.42)))
            + 0.028 * cos(3 * theta + 0.2 * index)
        )

    def wave(theta, z):
        return 0.015 * sin(
            23 * theta + 1.8 * z + 0.4 * sin(4 * theta + z * 5)
        ) + 0.004 * sin(46 * theta + z)

    for k, index, out, inn, c, n in [
        (adv, 4, 0.725, 0.614, "dcb59f", 16),
        (elastout, 3, 0.611, 0.588, "e5ad7a", 9),
        (media, 2, 0.585, 0.435, "a33732", 20),
        (elastic, 1, 0.434, 0.404, "edac72", 16),
        (intima, 0, 0.402, 0.373, "ca6a57", 21),
    ]:
        z = (
            base
            + index * 0.002
            + (tip(a, index) - base - index * 0.002) * line(0, 1, n)[:, None]
        )
        d = wave(a, z)

        def radius(r, d=d, z=z):
            return r + (d if r < 0.46 else 0.004 * cos(14 * a + z * 4))

        s.wall(
            k,
            polar(radius(out), a, z),
            polar(radius(inn), a, z),
            c,
            [0, 0, 1] if k != media else polar(1, a + tau / 4),
        )
    for i in range(120):
        angle = tau * i / 120
        u = line(0, 1, 22)
        z = base + 0.015 + u * (tip(angle, 4) - base - 0.035)
        q = (
            angle
            + 0.16 * sin(z * 4 + i * 0.24)
            + 0.023 * sin(z * 15 + i * 0.19)
            + 0.21 * (i % 2 - 0.5) * z
        )
        z = np.minimum(z, tip(q, 4) - 0.006)
        s.tube(
            adv,
            polar(0.725 + 0.004 * cos(14 * q + z * 4), q, z),
            rng.uniform(0.002, 0.006),
            "edc8ac",
            6,
        )
    # Offset spindle rows wind around the media, tapering at the cut edges.
    for i in range(36):
        for j in range(8):
            angle = (j + rng.uniform(-0.17, 0.17) + 0.46 * (i % 2)) * tau / 8
            a = angle + line(-0.398, 0.398, 19)
            z = (
                base
                + 0.035
                + i * 0.046
                + 0.04 * (a - angle)
                + 0.009 * sin(7 * a + i * 0.3)
            )
            mask = z < tip(a, 2) - 0.014
            if mask.sum() < 5:
                continue
            a, z = a[mask], z[mask]
            r = (
                0.005
                + (0.016 + 0.002 * sin(j + i)) * sin(line(0.02, 3.12, len(a))) ** 0.55
            )
            s.tube(
                muscle,
                polar(0.584 + 0.004 * cos(14 * a + z * 4), a, z),
                r,
                rng.choice(["bd4837", "b24038", "cb5844"]),
                8,
            )
            m = len(a) // 2
            s.ball(
                muscle,
                polar(0.602, a[m], z[m]),
                [0.008, 0.008, 0.045],
                "753438",
                8,
                5,
                axis=polar(1, a[m] + tau / 4, 0.05),
            )
    for i in range(32):
        a = tau * i / 32
        for z in np.arange(
            base + 0.07 + rng.uniform(0, 0.13), tip(a, 0) - 0.068, 0.153
        ):
            s.ball(
                endo,
                polar(0.374 + wave(a, z), a, z),
                [0.013, 0.012, rng.uniform(0.036, 0.062)],
                "b6514b",
                8,
                5,
                tangent=True,
            )
    cells = []
    for i in range(1250):
        p = (
            polar(
                0.29 * rng.random() ** 0.5,
                rng.uniform(0, tau),
                rng.uniform(-0.88, 0.79),
            )
            if i >= 2
            else np.array([[0.11, -0.157, 0.337], [-0.157, 0.103, -0.313]])[i]
        )
        r = 0.087 if i < 2 else rng.uniform(0.039, 0.055)
        if any(np.linalg.norm(p - q) < r + rr for q, rr in cells):
            continue
        cells.append((p, r))
        if i < 2:
            s.ball(wbc, p, r * 0.91, "efdbbf", 23, 16, rough=0.077)
            for d in unit(rng.normal(size=(63, 3))):
                s.ball(wbc, p + d * r * 0.87, 0.014, "f2d4ad", 6, 4, rough=0.11)
        else:
            s.ball(
                rbc,
                p,
                [
                    r * (1 + 0.055 * sin(i)),
                    r * (1 - 0.055 * sin(i)),
                    r * (0.34 + 0.025 * cos(i)),
                ],
                rng.choice(["bd1722", "ac1923", "cf2926", "a11925"]),
                13,
                10,
                rough=0.008,
                axis=rng.normal(size=3),
                rbc=True,
            )
        if len(cells) >= 225:
            break
    for i in range(65):
        p = polar(
            0.32 * rng.random() ** 0.5, rng.uniform(0, tau), rng.uniform(-0.89, 0.81)
        )
        if all(np.linalg.norm(p - q) > rr + 0.018 for q, rr in cells):
            s.ball(
                platelet,
                p,
                [0.021, 0.018, 0.012],
                "eab183",
                9,
                6,
                axis=rng.normal(size=3),
                rough=0.15,
            )
