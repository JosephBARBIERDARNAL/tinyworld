"""Pixel-center geometry with explicit, independent canvas dimensions."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from .material import rgb


@dataclass
class Shape:
    mask: np.ndarray
    n: np.ndarray | None


class Geometry:
    def __init__(self, size):
        self.width, self.height = size
        self.yy, self.xx = (
            np.mgrid[0 : self.height, 0 : self.width].astype(np.float64) + 0.5
        )
        bayer = (
            np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])
            / 16.0
            - 0.47
        )
        self.bayer = np.tile(bayer, ((self.height + 3) // 4, (self.width + 3) // 4))[
            : self.height, : self.width
        ]

    def _flat(self, mask, normal=(0.0, 0.0, 1.0)):
        n = np.zeros((3, self.height, self.width))
        nv = np.asarray(normal, dtype=np.float64)
        if nv.shape != (3,) or not np.isfinite(nv).all() or not np.linalg.norm(nv):
            raise ValueError("Normal must be a finite nonzero 3D vector")
        nv = nv / np.linalg.norm(nv)
        for i in range(3):
            n[i] = nv[i]
        return Shape(mask, n)

    def capsule(self, a, b, ra, rb=None, flat=0.0) -> Shape:
        """A tapered capsule from a (radius ra) to b (radius rb)."""
        rb = ra if rb is None else rb
        if min(ra, rb) < 0 or not all(math.isfinite(v) for v in (*a, *b, ra, rb, flat)):
            raise ValueError(
                "Capsule coordinates and radii must be finite; radii must be nonnegative"
            )
        ax, ay = a
        bx, by = b
        dx, dy = (bx - ax, by - ay)
        ll = dx * dx + dy * dy
        if ll < 1e-09:
            t = np.zeros_like(self.xx)
        else:
            t = np.clip(((self.xx - ax) * dx + (self.yy - ay) * dy) / ll, 0, 1)
        px = ax + t * dx
        py = ay + t * dy
        r = ra + (rb - ra) * t
        ox = self.xx - px
        oy = self.yy - py
        d2 = ox * ox + oy * oy
        mask = d2 <= r * r
        rr = np.maximum(r, 1e-06)
        nx = ox / rr
        ny = oy / rr
        nz = np.sqrt(np.clip(1 - nx * nx - ny * ny, 0, 1))
        if flat:
            nx, ny = (nx * (1 - flat), ny * (1 - flat))
            nz = nz * (1 - flat) + flat
        return Shape(mask, np.stack([nx, ny, nz]))

    def ellipse(self, c, rx, ry, rot=0.0, flat=0.0) -> Shape:
        if (
            rx <= 0
            or ry <= 0
            or not all(math.isfinite(v) for v in (*c, rx, ry, rot, flat))
        ):
            raise ValueError("Ellipse coordinates must be finite and radii positive")
        cx, cy = c
        cr, sr = (math.cos(rot), math.sin(rot))
        ox = self.xx - cx
        oy = self.yy - cy
        u = (ox * cr + oy * sr) / rx
        v = (-ox * sr + oy * cr) / ry
        mask = u * u + v * v <= 1
        nx = u * cr - v * sr
        ny = u * sr + v * cr
        nz = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
        if flat:
            nx, ny = (nx * (1 - flat), ny * (1 - flat))
            nz = nz * (1 - flat) + flat
        return Shape(mask, np.stack([nx, ny, nz]))

    def _poly_mask(self, pts) -> np.ndarray:
        pts = list(pts)
        if len(pts) < 3 or not all(
            len(p) == 2 and all(math.isfinite(v) for v in p) for p in pts
        ):
            raise ValueError("A polygon needs at least three finite 2D points")
        inside = np.zeros((self.height, self.width), dtype=bool)
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if y1 == y2:
                continue
            cond = (self.yy >= min(y1, y2)) & (self.yy < max(y1, y2))
            xint = x1 + (self.yy - y1) * (x2 - x1) / (y2 - y1)
            inside ^= cond & (self.xx < xint)
        return inside

    def poly(self, pts, normal=(0.0, 0.0, 1.0), bulge=0.0) -> Shape:
        """A polygon, lit as a flat facet facing `normal`; `bulge` rounds it a
        little toward its edges, judged from its bounding box."""
        pts = tuple(pts)
        if not math.isfinite(bulge):
            raise ValueError("Polygon bulge must be finite")
        mask = self._poly_mask(pts)
        s = self._flat(mask, normal)
        if bulge:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            cx, cy = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
            rx, ry = (
                max(1.0, (max(xs) - min(xs)) / 2),
                max(1.0, (max(ys) - min(ys)) / 2),
            )
            ux = np.clip((self.xx - cx) / rx, -1, 1) * bulge
            uy = np.clip((self.yy - cy) / ry, -1, 1) * bulge
            assert s.n is not None
            n = s.n.copy()
            n[0] += ux
            n[1] += uy
            n /= np.linalg.norm(n, axis=0, keepdims=True)
            s = Shape(mask, n)
        return s

    def ribbon(self, points, widths, twist=None) -> Shape:
        """A strip along `points`, `widths[i]` across at each, lit by which way
        each stretch leans (a cloth's folds catch the light as it turns), and
        by `twist[i]` (-1..1) turning it toward or away from the viewer."""
        pts = [np.asarray(p, dtype=np.float64) for p in points]
        if (
            len(pts) < 2
            or len(widths) != len(pts)
            or (twist is not None and len(twist) != len(pts))
        ):
            raise ValueError(
                "A ribbon needs two or more points, with matching widths and twists"
            )
        if not all(p.shape == (2,) and np.isfinite(p).all() for p in pts) or any(
            not math.isfinite(w) or w <= 0 for w in widths
        ):
            raise ValueError("Ribbon points must be finite and widths positive")
        k = len(pts)
        left, right = [], []
        for i in range(k):
            a = pts[max(0, i - 1)]
            b = pts[min(k - 1, i + 1)]
            d = b - a
            d = d / (np.linalg.norm(d) + 1e-09)
            perp = np.array([-d[1], d[0]])
            w = widths[i] / 2
            left.append(pts[i] + perp * w)
            right.append(pts[i] - perp * w)
        mask = self._poly_mask(left + right[::-1])
        n = np.zeros((3, self.height, self.width))
        n[2] = 1.0
        best = np.full((self.height, self.width), np.inf)
        for i in range(k - 1):
            a, b = (pts[i], pts[i + 1])
            d = b - a
            ll = float(d @ d) + 1e-09
            t = np.clip(((self.xx - a[0]) * d[0] + (self.yy - a[1]) * d[1]) / ll, 0, 1)
            dist = (self.xx - a[0] - t * d[0]) ** 2 + (self.yy - a[1] - t * d[1]) ** 2
            closer = dist < best
            best = np.where(closer, dist, best)
            dn = d / math.sqrt(ll)
            tw = 0.0 if twist is None else twist[i] * (1 - t) + twist[i + 1] * t
            n[0] = np.where(closer, dn[0] * 0.6 + tw * 0.7, n[0])
            n[1] = np.where(closer, -abs(dn[0]) * 0.2, n[1])
            n[2] = np.where(closer, 0.8, n[2])
        n /= np.linalg.norm(n, axis=0, keepdims=True)
        return Shape(mask, n)

    def dots(self, points) -> Shape:
        mask = np.zeros((self.height, self.width), dtype=bool)
        for x, y in points:
            xi, yi = (math.floor(x), math.floor(y))
            if 0 <= xi < self.width and 0 <= yi < self.height:
                mask[yi, xi] = True
        return self._flat(mask)

    def stamp(self, art: str, at, palette: dict[str, str]):
        """Hand-drawn pixels: text art, one character per pixel, looked up in
        `palette`; any other character is left empty. Returns (mask, colours)."""
        rows = [r for r in art.strip("\n").split("\n")]
        x0, y0 = (round(at[0]), round(at[1]))
        mask = np.zeros((self.height, self.width), dtype=bool)
        col = np.zeros((self.height, self.width, 3))
        pal = {k: rgb(v) for k, v in palette.items()}
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in pal:
                    x, y = (x0 + i, y0 + j)
                    if 0 <= x < self.width and 0 <= y < self.height:
                        mask[y, x] = True
                        col[y, x] = pal[ch]
        return (mask, col)

    def _shift(self, a, dx, dy, fill):
        out = np.full_like(a, fill)
        if abs(dx) >= self.width or abs(dy) >= self.height:
            return out
        ys = slice(max(0, dy), self.height + min(0, dy))
        yd = slice(max(0, -dy), self.height + min(0, -dy))
        xs = slice(max(0, dx), self.width + min(0, dx))
        xd = slice(max(0, -dx), self.width + min(0, -dx))
        out[ys, xs] = a[yd, xd]
        return out
