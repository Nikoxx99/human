from geometry import blue, cos, line, np, polar, red, rotate, sin, stack, tau

title = "Hueso compacto y esponjoso"
scale = 1320


def trabeculae(s, k):
    """Isosurface of an irregular, plate-and-rod trabecular network.
    Each mixed cube yields one vertex at the mean of its edge crossings.
    """
    coords = [line(0.018, 0.966, 30), line(-0.551, 0.569, 35), line(-0.714, 0.488, 39)]
    x, y, z = np.meshgrid(*coords, indexing="ij")
    a = 14 * x + 1.41 * sin(7 * y + 3 * z) + 0.49 * sin(19 * z)
    b = 14 * y + 0.75 * cos(9 * z + 6 * x) + 0.41 * cos(24 * x + 5 * y)
    d = 11 * z + 1.25 * cos(7 * x + 4 * y) + 0.28 * sin(15 * y + 15 * z)
    v = (
        sin(a) * cos(b)
        + sin(b) * cos(d)
        + sin(d) * cos(a)
        + 0.23 * sin(9 * x + 13 * y + 3 * z)
    )
    field = v - 0.75 + 0.16 * cos(5 * z + 7 * x) + 0.38 * np.exp(-10 * (x - 0.05))
    field = np.minimum(
        field,
        24
        * np.minimum.reduce(
            [x - 0.034, 0.939 - x, y + 0.529, 0.547 - y, z + 0.694, 0.465 - z]
        ),
    )
    inside = field > 0
    # Eliminate checkerboard faces before dualization.
    for _ in range(20):
        clean = True
        for i in range(3):
            j = (i + 1) % 3
            u = (
                (inside == np.roll(inside, (1, 1), (i, j)))
                & (inside != np.roll(inside, 1, i))
                & (inside != np.roll(inside, 1, j))
            )
            u = u | np.roll(u, -1, i)
            if np.any(u):
                clean = False
            inside[u] = False
            field[u] = -0.05
        if clean:
            break
    points = np.zeros((*field.shape, 3))
    n = np.zeros_like(field)
    quads = []
    xyz = stack(x, y, z)
    for i in range(3):
        j, l = (i + 1) % 3, (i + 2) % 3
        ids = np.argwhere(inside != np.roll(inside, -1, i))
        start = tuple(ids.T)
        end = tuple((ids + np.eye(3, dtype=int)[i]).T)
        f = field[start] / (field[start] - field[end])
        hit = xyz[start] + f.clip(0.04, 0.96)[:, None] * (xyz[end] - xyz[start])
        q = []
        for u, w in [(0, 0), (-1, 0), (-1, -1), (0, -1)]:
            b = ids.copy()
            b[:, j] += u
            b[:, l] += w
            points[tuple(b.T)] += hit
            n[tuple(b.T)] += 1
            q.append(np.ravel_multi_index(tuple(b.T), field.shape))
        q = np.array(q).T
        q[~inside[start]] = q[~inside[start], ::-1]
        quads.extend([q[:, [0, 1, 2]], q[:, [2, 3, 0]]])
    ids, f = np.unique(np.concatenate(quads), return_inverse=True)
    v = points.reshape(-1, 3)[ids] / n.ravel()[ids, None]
    f = f.reshape(-1, 3)
    # Remove isolated chips left at the six faces of the specimen.
    groups = np.arange(len(v))
    while True:
        prev = groups.copy()
        np.minimum.at(groups, f.ravel(), np.roll(groups[f], 1, axis=1).ravel())
        groups = groups[groups]
        if np.array_equal(prev, groups):
            break
    keep = np.bincount(groups)[groups[f[:, 0]]] > 80
    ids, f = np.unique(f[keep], return_inverse=True)
    s.add(k, v[ids], f.reshape(-1, 3), "e5cda6", noise=0.064)


def make(s):
    peri = s.part(
        "Periostio",
        "Periosteum",
        "tendon",
        "Esta membrana vascularizada recubre la superficie externa del hueso, salvo en las zonas cubiertas por cartílago articular.",
    )
    compact = s.part(
        "Hueso compacto",
        "Substantia compacta",
        "hueso",
        "Las osteonas y las laminillas que quedan entre ellas forman una corteza densa que resiste la flexión.",
    )
    lam = s.part(
        "Laminillas de la osteona",
        "Lamellae osteoni",
        "hueso",
        "Las capas de matriz mineralizada rodean el conducto central. La orientación del colágeno cambia entre laminillas.",
    )
    hav = s.part(
        "Conducto de Havers",
        "Canalis centralis osteoni",
        "membrana",
        "Por el centro de cada osteona pasan pequeños vasos sanguíneos y fibras nerviosas.",
    )
    vol = s.part(
        "Conducto de Volkmann",
        "Canalis perforans",
        "hueso",
        "Atraviesa las laminillas y comunica los vasos del periostio y de la médula con los conductos centrales.",
    )
    lac = s.part(
        "Laguna de osteocito",
        "Lacuna ossea",
        "medula",
        "Cada laguna aloja un osteocito. Sus prolongaciones se comunican con las de otras células por canalículos diminutos.",
    )
    art = s.part(
        "Arteriola ósea",
        "Arteriola",
        "arteria",
        "Lleva sangre a la red capilar que nutre el tejido óseo.",
    )
    ven = s.part(
        "Vénula ósea",
        "Venula",
        "vena",
        "Drena la sangre de los capilares de las osteonas.",
    )
    net = s.part(
        "Trabéculas",
        "Trabeculae osseae",
        "hueso",
        "Estas láminas y barras de hueso forman una red que distribuye las cargas y deja espacio para la médula ósea.",
    )
    marrow = s.part(
        "Médula ósea",
        "Medulla ossium",
        "medula",
        "Ocupa los espacios entre las trabéculas. En la médula roja se forman las células de la sangre.",
    )
    rng = s.rng
    s.orientation = rotate(28, -6, -12)

    def warp(v):
        x, y, z = v.T
        return stack(
            x + 0.25 * y * y + 0.013 * cos(8 * z + 4 * y) + 0.003 * sin(35 * y + 9 * z),
            y * (0.957 + 0.126 * x)
            + 0.011 * sin(7 * z + 4 * x)
            + 0.005 * sin(29 * x + 13 * z),
            z + 0.008 * sin(15 * x + 9 * y) + 0.004 * sin(43 * y + 5 * x),
        )

    s.warp = warp
    base = -0.696

    def rectangle(k, x0, x1, y0, y1, h, c):
        a = np.arange(72) * tau / 72
        contour = stack(
            (x0 + x1) / 2 + (x1 - x0) * 0.5 * np.sign(cos(a)) * abs(cos(a)) ** 0.25,
            (y0 + y1) / 2 + (y1 - y0) * 0.5 * np.sign(sin(a)) * abs(sin(a)) ** 0.25,
        )
        s.capped(k, stack(*contour.T, line(base, h, 24)[:, None]), c, [0, 0, 1])

    rectangle(peri, -1.015, -0.945, -0.556, 0.555, 0.487, "dab496")
    rectangle(compact, -0.942, 0.058, -0.549, 0.549, 0.354, "d7b892")
    for i in range(28):
        z = line(base, 0.483, 19)
        y = -0.512 + i * 0.038 + 0.012 * sin(12 * z + i * 0.6)
        s.tube(peri, stack(-1.014, y, z), 0.005, "e9d2ae", 6)
    for row in range(7):
        for i in range(2):
            x = -0.94 + i * 0.53
            t = line(0, 1, 34)
            p = stack(
                x + 0.51 * t,
                0.548 + 0.004 * sin(t * 13 + row),
                -0.59 + 0.136 * row + 0.026 * sin(11 * t + i),
            )
            s.tube(compact, p, 0.006, "e7c89e", 6)
    for i in range(3):
        for j in range(3):
            o = np.array([-0.772 + 0.326 * i, -0.355 + 0.349 * j]) + rng.uniform(
                -0.012, 0.012, 2
            )
            top = 0.397 + 0.024 * j + rng.uniform(-0.026, 0.029)
            if i == 1 and j == 0:
                top = 0.744

            def ring(z, r, n=42, i=i, j=j, o=o):
                a = np.arange(n) * tau / n
                return polar(
                    r
                    * (
                        1
                        + 0.035 * sin(3 * a + i)
                        + 0.024 * cos(5 * a + j)
                        + 0.011 * sin(a * 8 + z * 4)
                    ),
                    a,
                    z,
                ) + [*o, 0]

            for l in range(6):
                r = 0.048 + l * 0.018
                h = top - 0.021 * l if i == 1 and j == 0 else top - 0.003 * l
                z = line(0.342, h, 7)[:, None]
                s.wall(
                    lam,
                    ring(z, r + 0.0178),
                    ring(z, r),
                    ["ecd3ac", "d4b288", "f3d9b6", "e4c098"][l % 4],
                )
                for m in range(3 + l):
                    a = m * tau / (3 + l) + rng.uniform(-0.22, 0.22) + 0.51 * l
                    p = polar(
                        (r + 0.01)
                        * (1 + 0.035 * sin(3 * a + i) + 0.024 * cos(5 * a + j)),
                        a,
                        h,
                    ) + [
                        *o,
                        0,
                    ]
                    s.ball(
                        lac,
                        p,
                        [0.0042, 0.0037, 0.011],
                        "774438",
                        7,
                        4,
                        axis=polar(1, a + tau / 4),
                    )
                    for sign in [-1, 1]:
                        u = line(0, 1, 4)
                        s.tube(
                            lac,
                            p
                            + polar(sign * 0.014 * u, a + 0.17 * sin(5 * u), 0.001 * u),
                            0.00084,
                            "996549",
                            4,
                        )
            z = line(0.342, top + 0.004, 9)[:, None]
            s.wall(hav, ring(z, 0.0478), ring(z, 0.039), "9e5f4a")
            for offset, k, c, r in [
                (-0.016, art, red, 0.012),
                (0.014, ven, blue, 0.015),
            ]:
                z = line(
                    0.263 if j == 0 else 0.346, top + rng.uniform(0.031, 0.068), 22
                )
                s.tube(
                    k,
                    stack(
                        o[0] + offset + 0.004 * sin(18 * z),
                        o[1] + 0.008 * cos(21 * z),
                        z,
                    ),
                    r,
                    c,
                    10,
                )
    for i in range(3):
        x = -0.772 + 0.326 * i
        # Longitudinal window through the cortex. The vessels turn into
        # the intact upper portions of the corresponding central canals.
        a = line(-0.17, tau / 2 + 0.17, 18)
        z = line(base + 0.014, 0.287, 23)[:, None]
        for j in range(5):
            r = 0.047 + j * 0.018
            section = np.concatenate([polar(r + 0.0176, a), polar(r, a[::-1])])
            v = section + stack(x, -0.578, z)
            s.channel(lam, v, ["d1aa80", "e6c69f"][j % 2], [0, 0, 1])
        section = np.concatenate([polar(0.046, a), polar(0.039, a[::-1])])
        s.channel(hav, section + stack(x, -0.579, z), "af7257", [0, 0, 1])
        for k, c, dx in [(art, red, -0.017), (ven, blue, 0.018)]:
            z = line(base + 0.012, 0.263, 31)
            p = stack(x + dx + 0.005 * sin(21 * z), -0.584 + 0.004 * sin(14 * z), z)
            t = line(0.05, 1, 20)
            turn = stack(
                x + dx,
                -0.584 + 0.228 * (1 - cos(tau * t / 4)),
                0.263 + 0.028 * sin(tau * t / 2),
            )
            s.tube(k, np.vstack([p, turn]), 0.014, c, 10)
    for level in [-0.416, 0.013]:
        x = line(-1.01, 0.048, 42)
        z = level + 0.094 * sin(4 * x + level * 6) + 0.014 * cos(13 * x + level)
        a = line(-0.22, tau / 2 + 0.22, 21)
        section = np.concatenate([polar(0.054, a), polar(0.044, a[::-1])])
        section = stack(section[:, 2], section[:, 1], -section[:, 0])
        s.channel(vol, stack(x, -0.595, z)[:, None] + section, "c29470", [1, 0, 0])
        for k, c, shift in [(art, red, -0.016), (ven, blue, 0.016)]:
            p = stack(x, -0.604, z + shift)
            s.tube(k, p, 0.012, c, 12)
    trabeculae(s, net)
    for i in range(165):
        p = rng.uniform([0.104, -0.421, -0.603], [0.838, 0.451, -0.143])
        s.ball(
            marrow,
            p,
            rng.uniform(0.059, 0.107, 3),
            rng.choice(["92362f", "9a3b36", "bd6848", "d19960"]),
            10,
            7,
            rough=0.13,
        )
