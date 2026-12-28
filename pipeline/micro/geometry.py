"""Parametric surfaces. All profiles run counterclockwise seen from their tip."""

import json

import numpy as np
from numpy import cos, pi, sin
from numpy import linspace as line

tau = 2 * pi
red, blue, gold = "ac3030", "585581", "e7b264"


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-14)


def color(c):
    return (
        np.array(list(bytes.fromhex(c)), float) if isinstance(c, str) else np.asarray(c)
    )


def stack(*args):
    return np.stack(np.broadcast_arrays(*args), -1)


def polar(r, a, z=0):
    return stack(r * cos(a), r * sin(a), z)


def frame(axis):
    z = unit(np.array(axis, float))
    x = unit(np.cross(np.eye(3)[np.argmin(abs(z))], z))
    return np.array((x, np.cross(z, x), z))


def rotate(x=0, y=0, z=0):
    m = np.eye(3)
    for i, a in enumerate(np.radians([x, y, z])):
        j, k = (i + 1) % 3, (i + 2) % 3
        m[[j, k]] = [[cos(a), -sin(a)], [sin(a), cos(a)]] @ m[[j, k]]
    return m.T


def faces(h, w, loop=False, wrap=True):
    a = np.arange(h * w).reshape(h, w)
    b = np.roll(a, -1, axis=1)
    c, d = np.roll(a, -1, axis=0), np.roll(b, -1, axis=0)
    q = np.stack([a, b, c, b, d, c], -1)
    return q[: h if loop else h - 1, : w if wrap else w - 1].reshape(-1, 3)


def path(points, n):
    """Cubic Hermite interpolation with reflected end controls."""
    p = np.asarray(points)
    t = line(0, len(p) - 1, n)
    i = np.minimum(t.astype(int), len(p) - 2)
    s = (t - i)[:, None]
    d = np.gradient(p, axis=0)
    return p[i] + s * (
        (1 - s) ** 2 * d[i] + s * ((3 - 2 * s) * (p[i + 1] - p[i]) - (1 - s) * d[i + 1])
    )


def pack(n, radius=1, seed=19, count=8000):
    """Monte Carlo Lloyd relaxation inside a disk, then rounded Voronoi contours."""
    rng = np.random.default_rng(seed)
    q = polar(np.sqrt(rng.random(count)), tau * rng.random(count))[:, :2]
    p = q[:n].copy()
    for _ in range(6):
        labels = np.argmin(
            (q * q).sum(1)[:, None] - 2 * q @ p.T + (p * p).sum(1), axis=1
        )
        p = np.array([q[labels == i].mean(0) for i in range(n)])

    def section(i, sides):
        a = np.arange(sides) * tau / sides
        u = stack(cos(a), sin(a))
        v = p - p[i]
        r = np.min(
            np.where(
                np.arange(n) == i, 5, np.sum(v * v, 1) / np.maximum(2 * u @ v.T, 1e-9)
            ),
            axis=1,
        )
        s = u @ p[i]
        r = np.minimum(r, np.sqrt(s * s + 1 - p[i] @ p[i]) - s)
        for _ in range(2):
            r = (np.roll(r, 1) + 2 * r + np.roll(r, -1)) / 4
        return u * r[:, None] * radius

    return radius * p, section


class Specimen:
    def __init__(self):
        self.parts, self.pieces = [], []
        self.rng = np.random.default_rng(42)
        self.orientation = np.eye(3)
        self.warp = None

    def part(self, name, latin, material, text):
        self.parts.append(
            {"nombre": name, "latin": latin, "mat": material, "texto": text}
        )
        return len(self.parts) - 1

    def add(self, k, v, f, c, t=0, noise=0.035):
        v = np.asarray(v, float)
        rgb = np.broadcast_to(color(c), v.shape).reshape(-1, 3)
        t = np.broadcast_to(t, v.shape).reshape(-1, 3)
        v = v.reshape(-1, 3)
        gain = 1 + noise * (
            0.45 * self.rng.normal(size=(len(v), 1)) + 0.7 * self.rng.normal()
        )
        self.pieces.append((v, f, k, t, rgb * gain))

    def grid(self, k, v, c, t=0, loop=False, wrap=True, flip=False, noise=0.035):
        f = faces(*v.shape[:2], loop, wrap)
        self.add(k, v, f[:, ::-1] if flip else f, c, t, noise)

    def tube(self, k, p, r, c, n=8, *, tangent=True, soft=0, shape=None, noise=0.04):
        """Sweep a disk along a centerline, minimizing twist using parallel transport."""
        p = np.asarray(p)
        z = unit(np.gradient(p, axis=0))
        x = np.empty_like(z)
        x[0] = frame(z[0])[0]
        for i in range(1, len(x)):
            x[i] = x[i - 1] - z[i] * (x[i - 1] @ z[i])
            x[i] /= np.linalg.norm(x[i])
        y = np.cross(z, x)
        if shape is None:
            a = np.arange(n) * tau / n
            shape = stack(cos(a), sin(a))
        else:
            n = len(shape)
        u = shape[:, 0, None] * x[:, None] + shape[:, 1, None] * y[:, None]
        r = np.broadcast_to(r, (len(p),))[:, None, None]
        v = p[:, None] + r * u
        if soft:
            v = np.concatenate(
                [
                    p[:1, None]
                    + u[:1] * r[:1] * (1 - soft)
                    - z[:1, None] * r[:1] * soft,
                    v,
                    p[-1:, None]
                    + u[-1:] * r[-1:] * (1 - soft)
                    + z[-1:, None] * r[-1:] * soft,
                ]
            )
            z = np.pad(z, ((1, 1), (0, 0)), mode="edge")
            if not isinstance(c, str) and np.ndim(c) == 3:
                c = np.pad(c, ((1, 1), (0, 0), (0, 0)), mode="edge")
        self.capped(k, v, c, z[:, None] if tangent else 0, noise)

    def capped(self, k, v, c, t=0, noise=0.04, bevel=False):
        if bevel:
            pad = []
            for i, j in [(0, 1), (-1, -2)]:
                center = v[i].mean(0)
                distance = np.linalg.norm(v[i] - center, axis=1).mean() * 0.036
                pad.append(
                    0.937 * v[i]
                    + 0.063 * center
                    + distance * unit(center - v[j].mean(0))
                )
            if not isinstance(c, str) and np.ndim(c) == 3:
                c = np.pad(
                    np.broadcast_to(c, v.shape), ((1, 1), (0, 0), (0, 0)), mode="edge"
                )
            v = np.concatenate([[pad[0]], v, [pad[1]]])
        h, n = v.shape[:2]
        j = np.arange(n)
        f = np.concatenate(
            [
                faces(h, n),
                stack((j + 1) % n, j, h * n),
                stack(j, (j + 1) % n, n) + (h - 1) * n + [0, 0, 1],
            ]
        )

        def ends(a):
            b = np.broadcast_to(a, v.shape)
            return np.concatenate((b.reshape(-1, 3), b[[0, -1]].mean(1)))

        self.add(k, ends(v), f, ends(color(c)), unit(ends(t)), noise)

    def wall(self, k, outer, inner, c, t=0, noise=0.04):
        """Closed annular solid with two inset bevels on each cut face."""

        def lip(a, b):
            return np.stack([a * 0.89 + b * 0.11, a * 0.11 + b * 0.89])

        v = np.concatenate(
            [outer, lip(outer[-1], inner[-1]), inner[::-1], lip(inner[0], outer[0])]
        )
        self.grid(k, v, c, t, loop=True, noise=noise)

    def channel(self, k, v, c, t):
        """Close the cut faces of a curved strip without spanning the hollow."""
        h, w = v.shape[:2]
        n = w // 2
        ids = np.arange(w).reshape(2, n)
        ids[1] = ids[1, ::-1]
        cap = ids.ravel()[faces(2, n, wrap=False)]
        self.add(k, v, np.vstack((faces(h, w), cap[:, ::-1], cap + w * (h - 1))), c, t)

    def ball(
        self,
        k,
        p,
        r,
        c,
        n=9,
        h=6,
        *,
        axis=(0, 0, 1),
        rough=0.02,
        tangent=False,
        rbc=False,
    ):
        a = np.arange(n)[None, :] * tau / n
        b = line(-pi / 2, pi / 2, h + 1)[1:-1, None]
        v = np.vstack([polar(cos(b), a, sin(b)).reshape(-1, 3), [0, 0, -1], [0, 0, 1]])
        if rbc:
            d = (v[:, :2] ** 2).sum(1)
            v[:, 2] *= 0.32 + 2.32 * d - 0.97 * d * d
        v *= 1 + rough * self.rng.normal(size=(len(v), 1))
        j = np.arange(n)
        f = np.concatenate(
            [
                faces(h - 1, n),
                stack((j + 1) % n, j, (h - 1) * n),
                stack(j, (j + 1) % n, n + 1) + (h - 2) * n,
            ]
        )
        self.add(
            k, (v * r) @ frame(axis) + p, f, c, unit(np.asarray(axis)) if tangent else 0
        )

    def save(self, base, title, scale):
        V, F, K, T, C = zip(*self.pieces)
        v, t, c = map(np.concatenate, (V, T, C))
        f = np.concatenate(
            [a + i for a, i in zip(F, np.cumsum([0] + list(map(len, V))))]
        )
        part = np.repeat(K, list(map(len, F)))
        if self.warp:
            t = unit(self.warp(v + t * 0.0001) - self.warp(v))
            v = self.warp(v)
        v = v @ self.orientation
        v = (v - (v.max(0) + v.min(0)) / 2) * 1.98 / np.ptp(v, axis=0).max()
        x, y, z = v.T
        c *= (
            1
            + 0.026 * sin(20 * x + 7 * sin(4 * y) + 18 * z)
            + 0.017 * cos(51 * y + 34 * z + sin(18 * x))
            + 0.011 * sin(101 * x + 44 * z + 3 * sin(9 * y))
        )[:, None]
        np.savez(
            base,
            v=v.astype("f4"),
            f=f.astype("i4"),
            part=part.astype("u2"),
            t=(t @ self.orientation).astype("f4"),
            col=np.clip(c, 1, 255).astype("u1"),
        )
        base.with_suffix(".json").write_text(
            json.dumps(
                {"titulo": title, "escala_um": scale, "partes": self.parts},
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf8",
        )
        print(
            base.name,
            len(v),
            len(f),
            dict(enumerate(np.bincount(part).tolist())),
            flush=True,
        )
