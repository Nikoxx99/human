from geometry import blue, cos, faces, gold, line, np, path, red, sin, stack, tau

title = "Piel con vello"
scale = 4300


def slab(s, k, x, y, bottom, top, c):
    v = stack(x, y, top)
    m, n = x.shape
    j = np.arange(x.size).reshape(m, n)
    border = np.concatenate([j[0, :-1], j[:-1, -1], j[-1, :0:-1], j[:0:-1, 0]])
    f = faces(m, n, wrap=False)
    g = faces(2, len(border))
    side = np.concatenate([border + x.size, border])[g]
    s.add(
        k,
        np.vstack((v, stack(x, y, bottom))),
        np.vstack((f, f[:, ::-1] + x.size, side)),
        c,
        noise=0.052,
    )


def make(s):
    epi = s.part(
        "Epidermis",
        "Epidermis",
        "piel",
        "Los queratinocitos se renuevan en la base y ascienden hasta formar una barrera contra el exterior.",
    )
    derm = s.part(
        "Dermis",
        "Dermis",
        "organo",
        "El colágeno le da resistencia a la piel. Las papilas de la dermis se intercalan con las crestas de la epidermis.",
    )
    fat = s.part(
        "Hipodermis",
        "Tela subcutanea",
        "grasa",
        "Aquí los adipocitos se agrupan en lobulillos y almacenan grasa que ayuda a amortiguar golpes y a conservar el calor.",
    )
    hair = s.part(
        "Pelo",
        "Pilus",
        "pelo",
        "El tallo que sobresale de la piel está formado por células queratinizadas. El pelo crece desde el bulbo.",
    )
    follicle = s.part(
        "Folículo piloso",
        "Folliculus pili",
        "piel",
        "Esta invaginación de la epidermis rodea la raíz del pelo. En su base, las células de la matriz originan el tallo.",
    )
    seb = s.part(
        "Glándula sebácea",
        "Glandula sebacea",
        "grasa",
        "Vierte sebo en el folículo. Esta mezcla de lípidos lubrica el pelo y la superficie de la piel.",
    )
    sweat = s.part(
        "Glándula sudorípara ecrina",
        "Glandula sudorifera eccrina",
        "organo",
        "Su porción enrollada produce sudor. Un conducto lo lleva al poro y, al evaporarse, ayuda a enfriar la piel.",
    )
    art = s.part(
        "Plexo arterial",
        "Plexus arteriosus cutaneus",
        "arteria",
        "Las arteriolas de la dermis llevan sangre a las redes capilares de las papilas y los anexos de la piel.",
    )
    ven = s.part(
        "Plexo venoso",
        "Plexus venosus cutaneus",
        "vena",
        "Las vénulas reciben la sangre de los capilares dérmicos y la conducen hacia venas más profundas.",
    )
    nerve = s.part(
        "Terminación nerviosa libre",
        "Terminatio nervosa libera",
        "nervio",
        "Estas ramificaciones llegan hasta la epidermis. Algunas responden al calor, al frío o a estímulos dolorosos.",
    )
    erect = s.part(
        "Músculo erector del pelo",
        "Musculus arrector pili",
        "musculo",
        "Este músculo liso une el folículo con la dermis superficial. Al contraerse levanta el pelo y produce piel de gallina.",
    )
    collagen = s.part(
        "Haces de colágeno",
        "Fasciculi collageni",
        "tendon",
        "Los haces de colágeno se entrecruzan en la dermis y resisten tensiones en varias direcciones.",
    )
    cor = s.part(
        "Estrato córneo",
        "Stratum corneum",
        "piel",
        "Las células aplanadas de esta capa y los lípidos que las rodean limitan la pérdida de agua.",
    )
    rng = s.rng
    x, y = np.meshgrid(line(-0.97, 0.97, 127), line(-0.51, 0.53, 61))
    follicles = [
        (-0.51, -0.435, 0.24),
        (0.35, -0.435, 0.27),
        (-0.14, 0.19, 0.18),
        (0.72, 0.13, 0.26),
        (-0.66, 0.36, 0.095),
    ]

    def relief(x, y):
        return (
            0.57
            + 0.006 * sin(26 * x + 4 * cos(9 * y) + y * 29)
            + 0.004 * sin(87 * y - 51 * x + 2 * sin(35 * x))
            + 0.003 * cos(129 * x + y * 76 + 3 * cos(16 * y + 23 * x))
        )

    def join(x, y):
        return (
            0.455
            + 0.033 * sin(53 * x + 3 * sin(y * 14))
            + 0.012 * sin(94 * x - 17 * y)
            + 0.014 * sin(38 * y + x * 17)
        )

    surface = relief(x, y) + rng.normal(0, 0.002, (61, 127))
    for a, b, _ in follicles:
        surface -= 0.028 * np.exp(-((x - a) ** 2 + (y - b) ** 2) / 0.0017)
    slab(s, cor, x, y, surface - 0.016, surface, "d69a74")
    slab(s, epi, x, y, join(x, y), surface - 0.017, "b4654d")
    # Expose the appendages on a recessed cut just under the epidermal ridges.
    x, y = np.meshgrid(line(-0.97, 0.97, 127), line(-0.383, 0.53, 48))
    slab(
        s,
        derm,
        x,
        y,
        -0.385 + 0.023 * cos(17 * x + 6 * y),
        join(x, y) - 0.002,
        "df927c",
    )
    for side in [-1, 1, 0]:
        for i in range(56 if side else 102):
            t = line(0, 1, 17)
            z = (
                rng.uniform(-0.267, 0.28)
                + 0.035 * sin(5 * t + i)
                + 0.015 * cos(12 * t + 0.23 * i)
                + rng.uniform(-0.23, 0.23) * (t - 0.5)
            )
            depth = 0.007 * cos(11 * t + i)
            if side:
                p = stack(
                    (0.97 + depth) * side, rng.uniform(-0.35, 0.22) + t * 0.265, z
                )
            else:
                p = stack(rng.uniform(-0.93, 0.66) + t * 0.267, 0.53 + depth, z)
            s.tube(collagen, p, 0.003 + 0.006 * sin(t * 3.14), "f1af90", 6)
    for j in range(85):
        a = rng.uniform(-0.92, 0.68)
        t = line(0, 1, 17)
        z = (
            rng.uniform(-0.32, 0.32)
            + 0.053 * sin(5 * t + j)
            + 0.036 * cos(11 * t + 0.2 * j)
        )
        s.tube(
            collagen,
            stack(a + t * rng.uniform(0.19, 0.29), -0.383 + 0.006 * sin(t * 9 + j), z),
            0.005 + 0.005 * sin(t * 3.14),
            "f3b89a",
            6,
        )
    for k in range(3):
        for i in range(12):
            for j in range(6):
                p = [
                    -0.885
                    + i * 0.158
                    + rng.uniform(-0.035, 0.035)
                    + 0.038 * sin(2 * j + 4 * k),
                    -0.41 + j * 0.164 + rng.uniform(-0.039, 0.039),
                    -0.451 - k * 0.134 + rng.uniform(-0.045, 0.05),
                ]
                s.ball(
                    fat,
                    p,
                    rng.uniform(0.07, 0.121, 3),
                    rng.choice(["e8ae56", "f0bc66", "e6a04c", "f2c672"]),
                    12,
                    8,
                    rough=0.07,
                )
    for i, (a, b, slope) in enumerate(follicles):

        def shaft(z, a=a, b=b, slope=slope, i=i):
            return stack(
                a
                + slope * (z - 0.57)
                + 0.032 * sin((z - 0.57) * 3)
                + 0.094 * cos(i * 4) * (z - 0.57) ** 2,
                b + 0.018 * sin((z - 0.57) * 5),
                z,
            )

        z = line(-0.303, 0.546, 34)
        r = 0.045 + 0.025 * np.exp(-(((z + 0.246) / 0.078) ** 2)) + 0.012 * sin(5 * z)
        s.tube(follicle, shaft(z), r, "ad664e", 14, soft=0.32)
        s.ball(
            follicle,
            shaft(-0.276),
            [0.07, 0.068, 0.095],
            "9b5948",
            13,
            9,
            axis=(slope, 0, 1),
        )
        z = line(-0.217, rng.uniform(0.84, 1.147), 45)
        s.tube(
            hair,
            shaft(z),
            0.016 * (1 - 0.8 * np.maximum(z - 0.58, 0) ** 2 / 0.37),
            "3d2722",
            10,
            soft=0.3,
        )
        if i >= 2:
            continue
        for j in range(14):
            p = shaft(0.208) + [
                rng.uniform(0.009, 0.099),
                rng.uniform(-0.034, 0.029),
                rng.uniform(-0.068, 0.08),
            ]
            s.ball(seb, p, rng.uniform(0.031, 0.053, 3), "e8c18f", 9, 7, rough=0.085)
        for j in range(6):
            u = line(0, 1, 14)
            p = (
                shaft(-0.04) * (1 - u[:, None])
                + [a + 0.189, -0.425, 0.391] * u[:, None]
            )
            p[:, 0] += 0.008 * j + 0.009 * sin(u * 5)
            s.tube(erect, p, 0.004 + 0.005 * sin(u * 3.14), "a44339", 6)
    for j, a in enumerate([-0.082, 0.718]):
        u = line(0, 1, 224)
        b = tau * 8 * u
        r = 0.052 + 0.024 * cos(2.7 * b + j)
        z = -0.234 + 0.17 * u + 0.034 * sin(2.7 * b)
        p = stack(a + r * cos(b), -0.45 + r * sin(b), z)
        s.tube(sweat, p, 0.014, "d98b66", 9, soft=0.3)
        t = line(0, 1, 92)
        q = stack(
            p[-1, 0] + 0.012 * sin(51 * t) + 0.018 * sin(17 * t),
            p[-1, 1] + 0.01 * sin(42 * t),
            p[-1, 2] + (0.58 - p[-1, 2]) * t,
        )
        s.tube(sweat, q, 0.009, "eed1a1", 8)
        s.ball(sweat, q[-1], [0.012, 0.012, 0.005], "8e5645")
    for side, k, c in [(-1, art, red), (1, ven, blue)]:
        for level in [-0.334, 0.29]:
            x = line(-0.97, 0.97, 87)

            def trunk(x, level=level, side=side):
                return stack(
                    x,
                    -0.527 + 0.011 * cos(11 * x + level) + 0.009 * side,
                    level + side * 0.025 + 0.014 * sin(14 * x) + 0.009 * cos(29 * x),
                )

            s.tube(k, trunk(x), 0.021 if level < 0 else 0.009, c, 10)
            if level < 0:
                for a in [-0.867, -0.261, 0.165, 0.569, 0.916]:
                    z = line(level, 0.289, 32)
                    x = (
                        a
                        + 0.024 * sin(17 * z + a * 12)
                        + 0.017 * cos(27 * z - a * 5)
                        + side * 0.018
                    )
                    t = line(0, 1, len(z))[:, None]
                    connection = (1 - t) * trunk(x) + t * trunk(x, level=0.29)
                    connection[:, 1] += 0.015 * sin(15 * z) * sin(t[:, 0] * tau / 2)
                    s.tube(
                        k,
                        connection,
                        0.009 + 0.002 * side,
                        c,
                        8,
                    )
            else:
                for a in line(-0.911, 0.909, 16):
                    u = line(0, 1, 17)
                    x = a + side * 0.017 * cos(u * tau / 4) + 0.006 * sin(u * 12)
                    start = trunk(x[0])
                    z = start[2] + (join(a, -0.47) - 0.025 - start[2]) * sin(
                        u * tau / 4
                    )
                    y = start[1] * (1 - u) - 0.47 * u + 0.004 * sin(4 * u)
                    s.tube(
                        k,
                        stack(x, y, z),
                        0.004,
                        c,
                        6,
                    )
    for a in [-0.394, 0.473, 0.839]:
        z = line(-0.55, 0.34, 36)
        p = stack(
            a + 0.023 * sin(12 * z) + 0.021 * cos(16 * z),
            -0.499 + 0.012 * cos(11 * z) + 0.11 * np.clip((-z - 0.34) / 0.21, 0, 1),
            z,
        )
        s.tube(nerve, p, 0.011, gold, 8)
        for j in range(5):
            end = p[-1] + [rng.uniform(-0.109, 0.109), 0.066, rng.uniform(0.13, 0.18)]
            q = path(
                [
                    p[-1],
                    p[-1] + [0.013 * (j - 2), 0.01, 0.055],
                    end - [0.01, 0.02, 0.035],
                    end,
                ],
                22,
            )
            s.tube(nerve, q, line(0.006, 0.002, 22), gold, 6)
    # At the edges of the cut, the dermal plexuses return to the specimen.
    for sign in [-1, 1]:
        for side, k, c in [(-1, art, red), (1, ven, blue)]:
            for level in [-0.334, 0.29]:
                x = sign * 0.967
                z = level + side * 0.025 + 0.014 * sin(14 * x) + 0.009 * cos(29 * x)
                y = -0.527 + 0.011 * cos(11 * x + level) + 0.009 * side
                q = path(
                    [
                        [x, y, z],
                        [sign * 0.988, y + 0.026, z],
                        [sign * 0.972, -0.41, z + 0.018],
                        [sign * 0.968, -0.23, z + 0.025],
                        [sign * 0.98, 0.04, z - 0.024],
                        [sign * 0.939, 0.21, z + 0.015],
                    ],
                    32,
                )
                s.tube(k, q, 0.018 if level < 0 else 0.008, c, 8)
