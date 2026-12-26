"""A small ray tracer for triangle meshes: soft light, shadows, reflections, wood and denim. No graphics card needed.

python tools/render.py still OUT.jpg [WIDTH] [view]      one picture, views are in VIEWS
python tools/render.py film NAME DIR [WIDTH]             frames of a film (turn, cut, explode), finished frames are kept

World: X to the right (the handle), Y away from the front side, Z up, millimetres.
"""
from __future__ import annotations

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from numba import njit, prange
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from shear import linkage as lk  # noqa: E402
from shear.assembly import machine  # noqa: E402
from shear.parts import CORRECTED, Design  # noqa: E402

TEAL = np.array((0.0, 0.2159, 0.2159))
FLOOR = -39.8649
# colour, reflection of a smooth metal (0 to 1), blur of the reflection, texture (0 none, 1 wood, 2 denim, 3 brushed)
LOOK = {
    "base": ((.62, .035, .03), .055, .10, 0), "lower_blade": ((.42, .44, .47), .55, .07, 3), "blade": ((.46, .48, .51), .60, .06, 3),
    "link": ((.10, .17, .38), .0, .5, 2), "lever": ((.20, .09, .48), .10, .08, 0), "handle": ((.42, .20, .08), .05, .15, 1),
    "hold_down": ((.62, .20, .47), .08, .08, 0), "bolt": ((.80, .56, .16), .45, .12, 0), "nut": ((.80, .56, .16), .45, .12, 0),
    "washer": ((.70, .70, .70), .5, .10, 0), "sheet": ((.66, .70, .74), .40, .16, 3),
    "line": ((.95, .95, .90), .0, .5, 0),
}
KINDS = list(LOOK)


@lru_cache(4)
def meshes(d: Design = CORRECTED):
    """Triangles of all pieces at lever angle 0: name, kind, what it moves with, corners (n, 3, 3), normals (n, 3, 3)."""
    out, cache = [], {}
    for i in machine(d):
        tri, nor = [], []
        for f in i.shape.Faces():
            v, t = f.tessellate(.05, .12)
            p = np.array([q.toTuple() for q in v])
            t = np.array(t)
            p = np.stack([-p[:, 2], -p[:, 0], p[:, 1]], 1)           # base frame to world
            a = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]])
            n = np.zeros_like(p)
            for k in range(3):
                np.add.at(n, t[:, k], a)
            n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
            tri.append(p[t])
            nor.append(n[t])
        out.append((i.name, i.kind, i.moves_with, np.concatenate(tri), np.concatenate(nor)))
        cache[i.name] = 1
    return out


def _spin(p, centre, angle, shift=(0.0, 0.0), is_normal=False):
    c, s = math.cos(angle), math.sin(angle)
    x, z = p[..., 0], p[..., 2]
    if is_normal:
        return np.stack([c * x - s * z, p[..., 1], s * x + c * z], -1)
    x, z = x - centre[0], z - centre[1]
    return np.stack([c * x - s * z + centre[0] + shift[0], p[..., 1], s * x + c * z + centre[1] + shift[1]], -1)


def scene(lever=0.0, sheet=None, spread=0.0, d: Design = CORRECTED, lift=0.0):
    """Arrays for the tracer. lever in radians, sheet: list of (corners, normals), spread: 0 together, 1 exploded."""
    m = lk.Linkage(d)
    p, p0 = m.pose(lever), m.pose(0.0)
    T, N, K = [], [], []
    for name, kind, moves, t, n in meshes(d):
        if moves == "lever":
            args = (lk.LEVER_PIVOT, lever)
        elif moves == "blade":
            args = (lk.BLADE_PIVOT, p.blade - p0.blade)
        elif moves == "link":
            args = (p0.top, p.link - p0.link, tuple(p.top - p0.top))
        else:
            args = (np.zeros(2), 0.0, (0.0, lift if moves == "hold_down" else 0.0))
        q = _spin(t, *args)
        if spread:
            q = q + np.array(EXPLODED(name, kind)) * spread
        T.append(q)
        N.append(_spin(n, args[0], args[1], is_normal=True))
        K.append(np.full(len(t), KINDS.index(kind)))
    more = [(*q, "sheet") for q in sheet or []] + ([(*q, "line") for q in _axes(d, m, p, spread)] if spread > .02 else [])
    for t, n, kind in more:
        T.append(t)
        N.append(n)
        K.append(np.full(len(t), KINDS.index(kind)))
    # texture coordinates of wood and denim have to move with their part: position at angle 0
    U = [t for *_, t, _ in meshes(d)] + [q[0] for q in more]
    return np.concatenate(T), np.concatenate(N), np.concatenate(K), np.concatenate(U)


def _axes(d: Design, m: lk.Linkage, p: lk.Pose, spread: float):
    """Thin white rods from every bolt to its nut in the exploded view."""
    at = {"blade pivot": lk.BLADE_PIVOT, "lever pivot": lk.LEVER_PIVOT, "link, upper": p.top, "link, lower": p.low, "hold-down": (-100.0, 123.0751),
          "handle": lk.turn(lk.HANDLE_BOLT, lk.LEVER_PIVOT, p.lever), "lower blade 1": (-100.2619, 13.0751), "lower blade 2": (-50.2619, 13.0751)}
    ends: dict[str, list[float]] = {}
    for name, kind, _, t, _ in meshes(d):
        if kind in ("bolt", "nut"):
            where = name.split(" ", 1)[1]
            ends.setdefault(where, []).append(float(t[..., 1].mean()) + EXPLODED(name, kind)[1] * spread)
    for where, (a, b) in ends.items():
        x, z = at[where]
        r = .55
        c = np.array([(x - r, z - r), (x + r, z - r), (x + r, z + r), (x - r, z + r)])
        for i in range(4):
            q, w = c[i], c[(i + 1) % 4]
            g = np.array([[(q[0], a, q[1]), (q[0], b, q[1])], [(w[0], a, w[1]), (w[0], b, w[1])]])
            yield _grid(g)


def EXPLODED(name: str, kind: str) -> tuple[float, float, float]:
    """How far a piece goes in the exploded view. Front is negative Y."""
    front = {"blade": -50, "link": -165, "lever": -105, "hold_down": -180, "lower_blade": 75, "base": 0, "handle": -62}
    if kind in front:
        z = {"hold_down": 0, "lower_blade": 0, "link": 0}.get(kind, 0)
        return (0.0, float(front[kind]), float(z))
    where = name.split(" ", 1)[1]
    back = {"blade pivot": 60, "lever pivot": 60, "link, upper": -40, "link, lower": 45, "handle": 25, "lower blade 1": 130, "lower blade 2": 130, "hold-down": 60}[where]
    ahead = {"blade pivot": -110, "lever pivot": -165, "link, upper": -230, "link, lower": -230, "handle": -165, "lower blade 1": -60, "lower blade 2": -60, "hold-down": -250}[where]
    if kind == "nut":
        return (0.0, float(back), 0.0)
    if where == "hold-down" and kind == "washer":
        return (0.0, -60.0, 0.0)
    return (0.0, float(ahead + (48 if kind == "washer" else 0)), 0.0)


# ---------------------------------------------------------------------------------------------------- bounding volumes
@njit(cache=True)
def _build(lo, hi, leaf=4):
    n = lo.shape[0]
    order = np.arange(n)
    cen = (lo + hi) / 2
    nlo, nhi = np.zeros((2 * n, 3)), np.zeros((2 * n, 3))
    info = np.zeros((2 * n, 3), np.int64)                                 # left child or -1, first, count
    stack = [(0, 0, n)]
    used = 1
    while stack:
        node, a, b = stack.pop()
        for k in range(3):
            nlo[node, k], nhi[node, k] = 1e18, -1e18
        cl, ch = np.full(3, 1e18), np.full(3, -1e18)
        for i in range(a, b):
            o = order[i]
            for k in range(3):
                nlo[node, k], nhi[node, k] = min(nlo[node, k], lo[o, k]), max(nhi[node, k], hi[o, k])
                cl[k], ch[k] = min(cl[k], cen[o, k]), max(ch[k], cen[o, k])
        if b - a <= leaf:
            info[node] = (-1, a, b - a)
            continue
        ax = int(np.argmax(ch - cl))
        part = order[a:b][np.argsort(cen[order[a:b], ax])]
        order[a:b] = part
        # best place among 8 by surface area
        m = b - a
        best, cut = 1e30, m // 2
        for q in range(1, 9):
            c = max(1, min(m - 1, m * q // 9))
            s = 0.0
            for u, v in ((0, c), (c, m)):
                l0, l1, l2, h0, h1, h2 = 1e18, 1e18, 1e18, -1e18, -1e18, -1e18
                for i in range(u, v):
                    o = part[i]
                    l0, l1, l2 = min(l0, lo[o, 0]), min(l1, lo[o, 1]), min(l2, lo[o, 2])
                    h0, h1, h2 = max(h0, hi[o, 0]), max(h1, hi[o, 1]), max(h2, hi[o, 2])
                x, y, z = h0 - l0, h1 - l1, h2 - l2
                s += (x * y + y * z + z * x) * (v - u)
            if s < best:
                best, cut = s, c
        info[node] = (used, a, b - a)
        stack.append((used, a, a + cut))
        stack.append((used + 1, a + cut, b))
        used += 2
    return order, nlo[:used], nhi[:used], info[:used]


@njit(fastmath=True, cache=True)
def _trace(V, E1, E2, nlo, nhi, info, ox, oy, oz, dx, dy, dz, tmax, first):
    """Nearest triangle: distance, number, barycentric u and v. first: any hit is enough."""
    ix = 1 / dx if abs(dx) > 1e-12 else 1e12
    iy = 1 / dy if abs(dy) > 1e-12 else 1e12
    iz = 1 / dz if abs(dz) > 1e-12 else 1e12
    best, who, bu, bv = tmax, -1, 0.0, 0.0
    stack = np.empty(64, np.int64)
    stack[0], n = 0, 1
    while n:
        n -= 1
        q = stack[n]
        ax, bx = (nlo[q, 0] - ox) * ix, (nhi[q, 0] - ox) * ix
        ay, by = (nlo[q, 1] - oy) * iy, (nhi[q, 1] - oy) * iy
        az, bz = (nlo[q, 2] - oz) * iz, (nhi[q, 2] - oz) * iz
        t0 = max(min(ax, bx), min(ay, by), min(az, bz))
        t1 = min(max(ax, bx), max(ay, by), max(az, bz))
        if t0 > t1 or t1 < 0 or t0 > best:
            continue
        c = info[q, 0]
        if c >= 0:
            # nearer child on top of the stack
            d0 = (nlo[c, 0] + nhi[c, 0]) * dx + (nlo[c, 1] + nhi[c, 1]) * dy + (nlo[c, 2] + nhi[c, 2]) * dz
            d1 = (nlo[c + 1, 0] + nhi[c + 1, 0]) * dx + (nlo[c + 1, 1] + nhi[c + 1, 1]) * dy + (nlo[c + 1, 2] + nhi[c + 1, 2]) * dz
            stack[n], stack[n + 1] = (c + 1, c) if d0 < d1 else (c, c + 1)
            n += 2
            continue
        for k in range(info[q, 1], info[q, 1] + info[q, 2]):
            px, py, pz = dy * E2[k, 2] - dz * E2[k, 1], dz * E2[k, 0] - dx * E2[k, 2], dx * E2[k, 1] - dy * E2[k, 0]
            det = E1[k, 0] * px + E1[k, 1] * py + E1[k, 2] * pz
            if abs(det) < 1e-12:
                continue
            inv = 1 / det
            tx, ty, tz = ox - V[k, 0], oy - V[k, 1], oz - V[k, 2]
            u = (tx * px + ty * py + tz * pz) * inv
            if u < 0 or u > 1:
                continue
            rx, ry, rz = ty * E1[k, 2] - tz * E1[k, 1], tz * E1[k, 0] - tx * E1[k, 2], tx * E1[k, 1] - ty * E1[k, 0]
            v = (dx * rx + dy * ry + dz * rz) * inv
            if v < 0 or u + v > 1:
                continue
            t = (E2[k, 0] * rx + E2[k, 1] * ry + E2[k, 2] * rz) * inv
            if 1e-4 < t < best:
                best, who, bu, bv = t, k, u, v
                if first:
                    return best, who, bu, bv
    return best, who, bu, bv


@njit(fastmath=True, cache=True)
def _noise(x, y, z):
    v = math.sin(x * 12.9898 + y * 78.233 + z * 37.719) * 43758.5453
    return v - math.floor(v)


@njit(fastmath=True, cache=True)
def _value(x, y, z):
    """Smooth noise between 0 and 1."""
    a, b, c = math.floor(x), math.floor(y), math.floor(z)
    u, v, w = x - a, y - b, z - c
    u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w)
    s = 0.0
    for i in range(2):
        for j in range(2):
            for k in range(2):
                s += (u if i else 1 - u) * (v if j else 1 - v) * (w if k else 1 - w) * _noise(a + i, b + j, c + k)
    return s


@njit(fastmath=True, cache=True)
def _paint(kind, r, g, b, x, y, z):
    if kind == 1:                                                         # wood: rings of a trunk along the handle
        a = x * .871611 + z * .490198
        c = -x * .490198 + z * .871611
        q = c * .13 + 2.6 * _value(a * .009, c * .06, y * .06) + y * .05
        ring = .5 + .5 * math.sin(q * 6.2832)
        grain = _value(a * .04, c * 2.3, y * 2.3)
        k = .74 + .30 * ring * ring + .42 * (grain - .5)
        return r * k * 1.1, g * k, b * k * .9
    if kind == 2:                                                         # denim: diagonal threads
        q = (x + z) * .9
        k = .80 + .50 * (q - math.floor(q) > .55) * (.6 + .8 * _noise(math.floor(x * 1.2), math.floor(z * 1.2), 1.0))
        return r * k, g * k, b * k
    if kind == 3:
        k = .93 + .14 * _value(x * .03, y * 2.0, z * 3.0)
        return r * k, g * k, b * k
    return r, g, b


@njit(fastmath=True, cache=True)
def _sky(dx, dy, dz, lx, ly, lz):
    """What a smooth surface mirrors: a bright soft box, a light strip and a dim room."""
    s = .16 + .34 * max(dz, 0.0)
    c = dx * lx + dy * ly + dz * lz
    if c > .80:
        s += 2.6 * min((c - .80) / .06, 1.0)
    if dz > .02 and dz < .42 and dy < 0:
        s += .75
    return s


@njit(parallel=True, fastmath=True, cache=True)
def _image(V, E1, E2, N, U0, U1, U2, KI, nlo, nhi, info, look, cam, right, up, ahead, light, w, h, zoom, spp, rays, floor, seed):
    out = np.zeros((h, w, 12), np.float32)             # colour 0-2, light 3, mirror 4-6, normal 7-9, distance 10, floor 11
    ln = math.sqrt(light[0] ** 2 + light[1] ** 2 + light[2] ** 2)
    sx, sy, sz = light[0] / ln, light[1] / ln, light[2] / ln
    for i in prange(h):
        np.random.seed(seed + i)
        for j in range(w):
            for s in range(spp):
                u = ((j + (s % 2 + np.random.random()) / 2) / w - .5) * 2 * zoom
                v = (.5 - (i + (s // 2 % 2 + np.random.random()) / 2) / h) * 2 * zoom * h / w
                dx, dy, dz = ahead[0] + u * right[0] + v * up[0], ahead[1] + u * right[1] + v * up[1], ahead[2] + u * right[2] + v * up[2]
                m = 1 / math.sqrt(dx * dx + dy * dy + dz * dz)
                dx, dy, dz = dx * m, dy * m, dz * m
                t, k, bu, bv = _trace(V, E1, E2, nlo, nhi, info, cam[0], cam[1], cam[2], dx, dy, dz, 1e9, False)
                tf = (floor - cam[2]) / dz if dz < -1e-6 else 1e9
                on_floor = tf < t
                if k < 0 and not on_floor:
                    out[i, j, 3] += 1.0
                    out[i, j, 11] += 1
                    out[i, j, 10] += 9e3
                    out[i, j, 9] += 1
                    continue
                if on_floor:
                    t, nx, ny, nz = tf, 0.0, 0.0, 1.0
                    out[i, j, 11] += 1
                    r = g = b = mirror = blur = 0.0
                else:
                    a0 = 1 - bu - bv
                    nx, ny, nz = a0 * N[k, 0] + bu * N[k, 3] + bv * N[k, 6], a0 * N[k, 1] + bu * N[k, 4] + bv * N[k, 7], a0 * N[k, 2] + bu * N[k, 5] + bv * N[k, 8]
                    m = 1 / math.sqrt(nx * nx + ny * ny + nz * nz + 1e-18)
                    nx, ny, nz = nx * m, ny * m, nz * m
                    if nx * dx + ny * dy + nz * dz > 0:
                        nx, ny, nz = -nx, -ny, -nz
                    q = look[KI[k]]
                    mirror, blur = q[3], q[4]
                    px, py, pz = a0 * U0[k, 0] + bu * U1[k, 0] + bv * U2[k, 0], a0 * U0[k, 1] + bu * U1[k, 1] + bv * U2[k, 1], a0 * U0[k, 2] + bu * U1[k, 2] + bv * U2[k, 2]
                    r, g, b = _paint(int(q[5]), q[0], q[1], q[2], px, py, pz)
                x, y, z = cam[0] + t * dx + nx * .02, cam[1] + t * dy + ny * .02, cam[2] + t * dz + nz * .02
                # soft box
                seen = 0.0
                for _ in range(rays):
                    lx, ly, lz = light[0] + (np.random.random() - .5) * light[3] - x, light[1] + (np.random.random() - .5) * light[3] - y, light[2] + (np.random.random() - .5) * light[3] * .3 - z
                    m = 1 / math.sqrt(lx * lx + ly * ly + lz * lz)
                    lx, ly, lz = lx * m, ly * m, lz * m
                    c = nx * lx + ny * ly + nz * lz
                    if c > 0:
                        _, hit, _, _ = _trace(V, E1, E2, nlo, nhi, info, x, y, z, lx, ly, lz, 1e9, True)
                        if hit < 0:
                            seen += c
                seen /= rays
                # light from everywhere
                open_ = 0.0
                for _ in range(rays):
                    while True:
                        ax, ay, az = np.random.random() * 2 - 1, np.random.random() * 2 - 1, np.random.random() * 2 - 1
                        n2 = ax * ax + ay * ay + az * az
                        if .01 < n2 < 1:
                            break
                    m = 1 / math.sqrt(n2)
                    ax, ay, az = nx * 1.01 + ax * m, ny * 1.01 + ay * m, nz * 1.01 + az * m
                    m = 1 / math.sqrt(ax * ax + ay * ay + az * az)
                    ax, ay, az = ax * m, ay * m, az * m
                    below = az < 0 and z - floor < 220 and not on_floor
                    _, hit, _, _ = _trace(V, E1, E2, nlo, nhi, info, x, y, z, ax, ay, az, 130.0, True)
                    if hit >= 0:
                        open_ += .05
                    else:
                        open_ += .45 if below else .72 + .28 * az
                open_ /= rays
                if on_floor:
                    c = sz
                    out[i, j, 3] += .62 * seen / c + .38 * open_ / .92
                    out[i, j, 9] += 1
                    out[i, j, 10] += t
                    continue
                # mirror
                c = -(nx * dx + ny * dy + nz * dz)
                f = mirror + (1 - mirror) * .5 * (1 - c) ** 5
                if f > .01:
                    rx, ry, rz = dx + 2 * c * nx, dy + 2 * c * ny, dz + 2 * c * nz
                    rx, ry, rz = rx + blur * (np.random.random() - .5), ry + blur * (np.random.random() - .5), rz + blur * (np.random.random() - .5)
                    m = 1 / math.sqrt(rx * rx + ry * ry + rz * rz)
                    rx, ry, rz = rx * m, ry * m, rz * m
                    _, hit, _, _ = _trace(V, E1, E2, nlo, nhi, info, x, y, z, rx, ry, rz, 1e9, False)
                    if hit >= 0:
                        q = look[KI[hit]]
                        e = max(N[hit, 0] * sx + N[hit, 1] * sy + N[hit, 2] * sz, 0.0) * .55 + .28
                        e0, e1, e2 = q[0] * e, q[1] * e, q[2] * e
                    elif rz < -.02:
                        e0, e1, e2 = .02, .15, .15
                    else:
                        e0 = e1 = e2 = _sky(rx, ry, rz, sx, sy, sz)
                    tint = 1.0 if mirror < .3 else 0.0
                    out[i, j, 4] += f * e0 * (tint + (1 - tint) * min(r * 1.35, 1.0))
                    out[i, j, 5] += f * e1 * (tint + (1 - tint) * min(g * 1.35, 1.0))
                    out[i, j, 6] += f * e2 * (tint + (1 - tint) * min(b * 1.35, 1.0))
                for n, value in enumerate((r * (1 - f), g * (1 - f), b * (1 - f), 1.12 * seen + .42 * open_)):
                    out[i, j, n] += value
                out[i, j, 7] += nx
                out[i, j, 8] += ny
                out[i, j, 9] += nz
                out[i, j, 10] += t
            for k in range(12):
                out[i, j, k] /= spp
    return out


@njit(parallel=True, fastmath=True, cache=True)
def _smooth(a, first, count, passes, soft):
    """Takes the grain out of the light: average over neighbours on the same surface, in growing steps."""
    h, w = a.shape[:2]
    light = a[:, :, first:first + count].copy()
    kernel = (.0625, .25, .375, .25, .0625)
    for q in range(passes):
        step = 1 << q
        new = light.copy()
        for i in prange(h):
            total = np.zeros(count)
            for j in range(w):
                total[:] = 0
                weight = 0.0
                for u in range(-2, 3):
                    for v in range(-2, 3):
                        y, x = i + u * step, j + v * step
                        if not (0 <= y < h and 0 <= x < w) or abs(a[y, x, 11] - a[i, j, 11]) > .3:
                            continue
                        n = a[i, j, 7] * a[y, x, 7] + a[i, j, 8] * a[y, x, 8] + a[i, j, 9] * a[y, x, 9]
                        if n < .85:
                            continue
                        diff = 0.0
                        for c in range(count):
                            diff += abs(light[y, x, c] - light[i, j, c])
                        k = kernel[u + 2] * kernel[v + 2] * n**16 * math.exp(-abs(a[y, x, 10] - a[i, j, 10]) * .10 - diff * soft * (1 + 2.0 * q))
                        for c in range(count):
                            total[c] += k * light[y, x, c]
                        weight += k
                if weight > 0:
                    for c in range(count):
                        new[i, j, c] = total[c] / weight
        light = new
    return light


def _creases(a, strength=.42):
    """Factor below 1 where two faces meet at an angle or where one piece stands in front of another."""
    n, d, f = a[..., 7:10], a[..., 10], a[..., 11]
    n = n / (np.linalg.norm(n, axis=2, keepdims=True) + 1e-9)
    e = np.zeros(d.shape)
    for ax in (0, 1):
        q = np.clip((np.abs(np.diff(n, axis=ax)).max(2) - .22) / .3, 0, 1)
        jump = np.abs(np.diff(d, axis=ax))
        q = np.maximum(q, np.clip((jump - 4) / 6, 0, 1))
        both = np.minimum(*(f[1:], f[:-1]) if ax == 0 else (f[:, 1:], f[:, :-1])) > .5
        q[both] = 0
        pad = ((0, 1), (0, 0)) if ax == 0 else ((0, 0), (0, 1))
        e = np.maximum(e, np.pad(q, pad))
    return 1 - strength * e * (f < .6)


def look_at(target, distance, azimuth, elevation):
    """Azimuth 0 looks at the front side, positive goes around to the right (to the handle)."""
    a, e = math.radians(azimuth), math.radians(elevation)
    ahead = np.array((-math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), -math.sin(e)))
    right = np.array((math.cos(a), math.sin(a), 0.0))
    return np.array(target, float) - distance * ahead, right, np.cross(right, ahead), ahead


def picture(geometry, view, w, h, zoom=.2, spp=4, rays=1, seed=1, passes=4, background=TEAL, floor=FLOOR, lamp=-560.0) -> Image.Image:
    """view: target, distance, azimuth, elevation. zoom: half of the width of the picture at the distance 1. lamp: how far to the right it hangs."""
    T, N, K, U = geometry
    lo, hi = T.min(1), T.max(1)
    order, nlo, nhi, info = _build(lo, hi)
    T, N, K, U = T[order], N[order], K[order], U[order]
    look = np.array([(*LOOK[k][0], *LOOK[k][1:]) for k in KINDS], np.float64)
    cam, right, up, ahead = look_at(*view)
    # the lamp goes with the camera and hangs to one side, so that every view has a bright and a dark side
    side = right * lamp + np.array((0, 0, 900.0)) - np.array((ahead[0], ahead[1], 0)) * 520
    light = np.array((*(side + np.array((-20, -120, 60))), 420.0))
    a = _image(T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0], N.reshape(-1, 9), U[:, 0], U[:, 1], U[:, 2], K, nlo, nhi, info, look,
               cam, right, up, ahead, light, w, h, zoom, spp, rays, floor, seed)
    lit = _smooth(a, 3, 1, passes, 1.6)
    mirror = _smooth(a, 4, 3, 2, 1.2)
    f = a[..., 11:12]
    c = (a[..., :3] * lit * np.array((1.05, 1.0, .95)) + mirror) * _creases(a)[..., None] + f * background * np.clip(lit, 0, 1.0)
    c = np.where(c < .7, c, .7 + .3 * (1 - np.exp(-(c - .7) / .3)))
    return Image.fromarray((np.clip(c, 0, 1) ** (1 / 2.2) * 255 + .5).astype(np.uint8))


# ------------------------------------------------------------------------------------------------------- sheet of metal
def _grid(p):
    """Two triangles for every cell of a grid of points, with normals from the neighbours."""
    n, m = p.shape[:2]
    a = np.stack([p[:-1, :-1], p[1:, :-1], p[1:, 1:]], 2).reshape(-1, 3, 3)
    b = np.stack([p[:-1, :-1], p[1:, 1:], p[:-1, 1:]], 2).reshape(-1, 3, 3)
    t = np.concatenate([a, b])
    g = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
    g /= np.linalg.norm(g, axis=2, keepdims=True) + 1e-12
    na = np.stack([g[:-1, :-1], g[1:, :-1], g[1:, 1:]], 2).reshape(-1, 3, 3)
    nb = np.stack([g[:-1, :-1], g[1:, 1:], g[:-1, 1:]], 2).reshape(-1, 3, 3)
    return t, np.concatenate([na, nb])


def plate(top, t):
    """A sheet of the thickness t below a grid of points: both sides and the four edges."""
    low = top - np.array((0, 0, t))
    parts = [_grid(top), _grid(low)]
    for a, b in ((top[0], low[0]), (top[-1], low[-1]), (top[:, 0], low[:, 0]), (top[:, -1], low[:, -1])):
        parts.append(_grid(np.stack([a, b])))
    return np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts])


CUT_Y = -(116.7656 + 7.94 + .05)
FALL = 43.075 + 31.9249


def sheet(m: lk.Linkage, lever: float, t=1.5, fallen=0.0, x0=-75.5, x1=lk.LOWER_BLADE_X[1], front=95.0, back=62.0):
    """The sheet at one moment. The part behind the cut follows the blade, `fallen` (0 to 1) lets it drop onto the foot."""
    z = lk.LOWER_EDGE + t
    x = np.linspace(x0, x1, 60)
    a = np.zeros((60, 2, 3))
    a[..., 0], a[..., 2] = x[:, None], z
    a[..., 1] = np.array((CUT_Y - front, CUT_Y))
    edge = np.interp(x, *m.edge(m.pose(lever).blade).T)
    drop = np.maximum(z - edge, 0)
    s = np.linspace(0, back, 14)
    b = np.zeros((60, 14, 3))
    if fallen <= 0:
        tilt = np.radians(np.clip(drop * 2.6, 0, 24))
        b[..., 0] = x[:, None]
        b[..., 1] = CUT_Y + .1 + s * np.cos(tilt)[:, None]
        b[..., 2] = z - drop[:, None] - s * np.sin(tilt)[:, None] * .6
    else:
        d0 = drop.mean()
        q = min(fallen / .8, 1.0) ** 2
        tilt = math.radians(18 * (1 - q) + 16 * math.sin(math.pi * min(fallen / .8, 1)))
        c = s - back / 2
        b[..., 0] = x[:, None]
        b[..., 1] = CUT_Y + .1 + back / 2 + c * math.cos(tilt) + 6 * q
        b[..., 2] = z - d0 - (FALL - d0) * q - c * math.sin(tilt)
        if fallen > .8:
            b[..., 2] += 2.5 * abs(math.sin((fallen - .8) / .2 * math.pi)) * (1 - (fallen - .8) / .2)
    return [plate(a, t), plate(b, t)]


VIEWS = {
    "front": (((38, -120, 92), 1500, 24, 20), .178), "back": (((20, -120, 88), 1500, 214, 22), .178),
    "side": (((5, -120, 62), 1500, 0, 6), .215), "cut": (((-35, -115, 48), 1500, 222, 32), .095),
    "explode": (((0, -140, 62), 1900, 42, 26), .235),
}


def main():
    if sys.argv[1] == "still":
        out, w = Path(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 1200
        name = sys.argv[4] if len(sys.argv) > 4 else "front"
        lever = math.radians(float(sys.argv[5]) if len(sys.argv) > 5 else 12)
        spp = int(sys.argv[6]) if len(sys.argv) > 6 else 8
        view, zoom = VIEWS[name]
        m = lk.Linkage()
        g = scene(lever, None if name == "explode" else sheet(m, lever), 1.0 if name == "explode" else 0.0, lift=0 if name == "explode" else 6.5)
        out.parent.mkdir(parents=True, exist_ok=True)
        picture(g, view, w, w * 2 // 3, zoom, spp, 1 if spp < 8 else 2).save(out, **({"quality": 93, "subsampling": 0} if out.suffix == ".jpg" else {}))
        return
    from films import frames
    frames(sys.argv[2], Path(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 1000)


if __name__ == "__main__":
    main()
