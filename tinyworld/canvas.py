"""Draw crisp shaded shapes and hand-authored pixels."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image

from .geometry import Geometry, Shape
from .material import Material, Style, rgb


def mix(a, b, k):
    return (
        np.asarray(a, dtype=np.float64) * (1 - k) + np.asarray(b, dtype=np.float64) * k
    )


class Frame:
    """Rendered RGBA pixels and a separate boolean emissive mask."""

    def __init__(self, rgba, emissive):
        self.rgba = np.array(rgba, dtype=np.uint8, copy=True)
        self.emissive = np.array(emissive, dtype=bool, copy=True)
        if (
            self.rgba.ndim != 3
            or self.rgba.shape[-1] != 4
            or self.emissive.shape != self.rgba.shape[:2]
        ):
            raise ValueError(
                "Expected RGBA pixels (height, width, 4) and matching emissive mask"
            )

    def save(self, path):
        Image.fromarray(self.rgba).save(Path(path))

    def crop(self, box):
        left, top, right, bottom = box
        h, w = self.rgba.shape[:2]
        if not (0 <= left < right <= w and 0 <= top < bottom <= h):
            raise ValueError("Crop must be a nonempty box within the frame")
        return Frame(
            self.rgba[top:bottom, left:right], self.emissive[top:bottom, left:right]
        )


class Canvas:
    """A pixel canvas. Shapes are painted in call order, back to front."""

    def __init__(self, size=(128, 128), style=None):
        if len(size) != 2 or any(
            isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in size
        ):
            raise ValueError("Canvas size must be two positive integers")
        self.width, self.height = size
        self.geometry = Geometry(size)
        self.style = style or Style()
        self.rim_color = self.style.rim
        self.rim_strength = self.style.rim_strength
        self.outline = self.style.outline
        self.light = np.asarray(self.style.light, dtype=np.float64)
        if (
            self.light.shape != (3,)
            or not np.isfinite(self.light).all()
            or not np.linalg.norm(self.light)
        ):
            raise ValueError("Light must be a finite nonzero 3D vector")
        self.light = self.light / np.linalg.norm(self.light)
        self.bayer = self.geometry.bayer
        shape = (self.height, self.width)
        self.color = np.zeros((*shape, 3))
        self.alpha = np.zeros(shape, dtype=bool)
        self.part = np.full(shape, -1, dtype=np.int32)
        self.group = np.full(shape, -1, dtype=np.int32)
        self.line = np.zeros((*shape, 3))
        self.emissive = np.zeros(shape, dtype=bool)
        self.lines_on = np.zeros(shape, dtype=bool)
        self.rim_on = np.zeros(shape, dtype=bool)
        self.outline_on = np.zeros(shape, dtype=bool)
        self.shaded = np.zeros(shape, dtype=bool)
        self._next = 0
        self._groups = {}

    def _shift(self, a, dx, dy, fill):
        return self.geometry._shift(a, dx, dy, fill)

    def draw(
        self,
        shape: Shape,
        material: Material,
        group: str | None = None,
        lines: bool = True,
        outline: bool = True,
        light_bias: float = 0.0,
        clip: np.ndarray | None = None,
    ):
        """Paint a shape over what is there. Parts of one `group` are never
        lined against each other (an arm's two halves)."""
        mask = shape.mask
        if mask.shape != self.alpha.shape or mask.dtype != bool:
            raise ValueError("Shape mask must be boolean and match the canvas")
        if shape.n is not None and shape.n.shape != (3, self.height, self.width):
            raise ValueError("Shape normals must have shape (3, height, width)")
        if clip is not None and (clip.shape != mask.shape or clip.dtype != bool):
            raise ValueError("Clip must be a matching boolean mask")
        if clip is not None:
            mask = mask & clip
        if not mask.any():
            return
        pid = self._next
        self._next += 1
        gname = group if group is not None else f"_{pid}"
        gid = self._groups.setdefault(gname, len(self._groups))
        if material.emissive:
            n_ramp = len(material._ramp)
            if shape.n is not None and n_ramp > 1:
                v = np.clip(shape.n[2], 0, 1)
                idx = np.clip((v * n_ramp).astype(int), 0, n_ramp - 1)
                col = material._ramp[idx]
            else:
                col = np.broadcast_to(material._ramp[-1], (self.height, self.width, 3))
        else:
            n = shape.n
            if n is None:
                n = np.zeros((3, self.height, self.width))
                n[2] = 1
            lit = np.clip(
                n[0] * self.light[0] + n[1] * self.light[1] + n[2] * self.light[2], 0, 1
            )
            v = material.ambient + (1 - material.ambient) * lit + light_bias
            v = v + self.bayer * material.dither
            n_ramp = len(material._ramp)
            idx = np.clip((v * n_ramp).astype(int), 0, n_ramp - 1)
            col = material._ramp[idx]
            if material.gloss and material._spec is not None:
                spec = (
                    n[2]
                    * 2
                    * (
                        n[0] * self.light[0]
                        + n[1] * self.light[1]
                        + n[2] * self.light[2]
                    )
                    - self.light[2]
                )
                hot = spec + self.bayer * 0.04 > 1 - material.gloss
                col = np.where(hot[..., None], material._spec, col)
        self.color = np.where(mask[..., None], col, self.color)
        self.alpha |= mask
        self.part[mask] = pid
        self.group[mask] = gid
        self.line[mask] = material._line
        self.emissive[mask] = material.emissive
        self.lines_on[mask] = lines and (not material.emissive)
        self.rim_on[mask] = material.rim and (not material.emissive)
        self.outline_on[mask] = outline and (not material.emissive)
        self.shaded[mask] = not material.emissive

    def paint(self, mask, colors, group=None, emissive=False, lines=True, outline=True):
        """Paint RGB pixels under a boolean mask, without palette shading."""
        if (
            mask.shape != self.alpha.shape
            or mask.dtype != bool
            or colors.shape != self.color.shape
        ):
            raise ValueError(
                "Paint requires a matching boolean mask and (height, width, 3) colors"
            )
        pid = self._next
        self._next += 1
        gname = group if group is not None else f"_{pid}"
        gid = self._groups.setdefault(gname, len(self._groups))
        self.color = np.where(mask[..., None], colors, self.color)
        self.alpha |= mask
        self.part[mask] = pid
        self.group[mask] = gid
        self.line[mask] = colors[mask].mean(axis=0) * 0.5 if mask.any() else 0
        self.emissive[mask] = emissive
        self.lines_on[mask] = lines and (not emissive)
        self.rim_on[mask] = False
        self.shaded[mask] = False
        self.outline_on[mask] = outline and (not emissive)

    def render(self) -> Frame:
        """Apply outlines and lighting, returning independent RGBA and emissive arrays."""
        col = self.color.copy()
        a = self.alpha
        same = np.ones((self.height, self.width), dtype=bool)
        ref = self._shift(col, 1, 0, 0)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ncol = self._shift(col, dx, dy, 0)
            npart = self._shift(self.part, dx, dy, -1)
            same &= (npart == self.part) & np.all(ncol == ref, axis=-1)
        lone = same & a & self.shaded & np.any(col != ref, axis=-1)
        col[lone] = ref[lone]
        line_mask = np.zeros((self.height, self.width), dtype=bool)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            npart = self._shift(self.part, dx, dy, -1)
            ngroup = self._shift(self.group, dx, dy, -1)
            nemis = self._shift(self.emissive, dx, dy, False)
            line_mask |= (
                a
                & self.lines_on
                & (npart > self.part)
                & (ngroup != self.group)
                & (npart >= 0)
                & ~nemis
            )
        col[line_mask] = self.line[line_mask]
        outside = ~a
        rim = np.zeros((self.height, self.width), dtype=bool)
        for dx, dy in ((1, 0), (1, -1)):
            rim |= self._shift(outside, -dx, -dy, True)
        rim &= a & self.rim_on & ~line_mask
        rc = rgb(self.rim_color)
        col[rim] = mix(col[rim], rc, self.rim_strength)
        ring = np.zeros((self.height, self.width), dtype=bool)
        src = a & self.outline_on
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ring |= self._shift(src, dx, dy, False)
        ring &= ~a
        oc = rgb(self.outline)
        col[ring] = oc
        alpha = a | ring
        img = np.zeros((self.height, self.width, 4), dtype=np.uint8)
        img[..., :3] = np.clip(col, 0, 255).astype(np.uint8)
        img[..., 3] = np.where(alpha, 255, 0)
        return Frame(img, self.emissive & a)

    def ellipse(self, center, radius, material, *, rotation=0.0, flat=0.0, **paint):
        rx, ry = (radius, radius) if isinstance(radius, (int, float)) else radius
        shape = self.geometry.ellipse(center, rx, ry, rot=rotation, flat=flat)
        self.draw(shape, material, **paint)
        return shape

    def capsule(
        self, start, end, radius, material, *, end_radius=None, flat=0.0, **paint
    ):
        shape = self.geometry.capsule(start, end, radius, end_radius, flat)
        self.draw(shape, material, **paint)
        return shape

    def polygon(self, points, material, *, normal=(0.0, 0.0, 1.0), bulge=0.0, **paint):
        shape = self.geometry.poly(points, normal, bulge)
        self.draw(shape, material, **paint)
        return shape

    def ribbon(self, points, widths, material, *, twist=None, **paint):
        shape = self.geometry.ribbon(points, widths, twist)
        self.draw(shape, material, **paint)
        return shape

    def pixels(self, points, material, **paint):
        shape = self.geometry.dots(points)
        self.draw(shape, material, **paint)
        return shape

    def stamp(self, art, at, palette, **paint):
        mask, colors = self.geometry.stamp(art, at, palette)
        self.paint(mask, colors, **paint)
        return mask
