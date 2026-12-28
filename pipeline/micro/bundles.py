"""Shared connective tissue and longitudinal vasculature for the nerve and muscle."""

from geometry import blue, cos, line, np, polar, red, sin, stack, tau, unit


def shell(s, k, o, shape, start, end, thick, c, steps=11, wave=0.015):
    a = np.arange(len(shape))[None, :] * tau / len(shape)
    u = line(0, 1, steps)[:, None]
    z = (
        start
        + (end - start) * u
        + wave
        * (sin(3 * a + o[0] * 18) + 0.34 * sin(8 * a + 0.7) + 0.13 * cos(13 * a))
        * (0.5 + 0.5 * u)
    )
    d = shape * (1 + 0.012 * sin(5 * a + u * 2) + 0.006 * cos(9 * a + u * 3))[..., None]
    v = stack(*(o + d).transpose(2, 0, 1), z)
    w = stack(*(o + d - thick * unit(d)).transpose(2, 0, 1), z)
    s.wall(k, v, w, c, (0, 0, 1))


def fascia(s, layer, vessel, vein, r, base, tip):
    a = np.arange(144) * tau / 144
    shape = stack(cos(a), sin(a)) * r
    shell(s, layer, [0, 0], shape, base, tip, 0.022, "ddba9e", 26, 0.044)
    for j in range(90):
        z = line(base + 0.025, tip - 0.06, 16)
        a = (
            j * tau / 90
            + 0.029 * sin(2.1 * j)
            + (0.30 if j % 2 else -0.19) * z
            + 0.032 * sin(12 * z + j)
        )
        p = polar(
            r
            * (
                1
                + 0.012 * sin(5 * a + (z - base) * 2 / (tip - base))
                + 0.006 * cos(9 * a + (z - base) * 3 / (tip - base))
            ),
            a,
            z,
        )
        s.tube(layer, p, 0.0021 * (1 + 0.24 * sin(25 * z + j)), "e6c4a8", 5)
    rng = np.random.default_rng(344)
    for j in range(5):
        for sign, k, c in [(-1, vessel, red), (1, vein, blue)]:
            z = line(base + 0.002, tip - 0.046, 32)
            a = (
                tau * j / 5
                - 1.38
                + 0.04 * sign
                + 0.31 * sin(3 * z + j)
                + 0.055 * sin(16 * z + j)
                + 0.024 * cos(24 * z + sign)
            )
            depth = r * (
                1
                + 0.012 * sin(5 * a + (z - base) * 2 / (tip - base))
                + 0.006 * cos(9 * a + (z - base) * 3 / (tip - base))
            )
            s.tube(
                k,
                polar(depth + 0.003 - 0.026 * line(0, 1, 32) ** 9, a, z),
                (0.010 if sign > 0 else 0.008) * (1 + 0.06 * sin(25 * z)),
                c,
                9,
            )
            for i in rng.choice(np.arange(4, 23), 4, replace=False):
                u = line(0, 1, 13)
                q = (
                    a[i]
                    + sign * rng.uniform(0.11, 0.37) * u
                    + 0.022 * sin(u * 9 + i)
                    - 0.022 * sin(i)
                )
                h = z[i] + rng.uniform(0.052, 0.139) * sin(2 * u) + 0.014 * sin(6 * u)
                d = r * (
                    1
                    + 0.012 * sin(5 * q + (h - base) * 2 / (tip - base))
                    + 0.006 * cos(9 * q + (h - base) * 3 / (tip - base))
                )
                s.tube(
                    k, polar(d + 0.002 - 0.018 * u**6, q, h), 0.005 - 0.003 * u, c, 6
                )


def bend(v):
    x, y, z = v.T
    return stack(
        x + 0.034 * sin(4 * z + y) + 0.005 * cos(19 * y + 6 * z),
        y + 0.03 * cos(5 * z + x) + 0.006 * sin(11 * x + 9 * z),
        z,
    )
