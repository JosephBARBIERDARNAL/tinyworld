"""Verification-only adapter for unchanged Afterward drawing recipes.

The installed tinyworld package never imports or depends on Afterward. This
adapter gives its older recipes their old names while tinyworld does the work.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from types import ModuleType
from typing import Any

import numpy as np

from tinyworld import Canvas, Material, Shape, Style
from tinyworld.material import rgb


def install():
    import sys

    module: Any = ModuleType("rig")
    module.__dict__.update(math=math, np=np, rgb=rgb, Shape=Shape)
    module.Mat = Material
    module.TAU = math.tau
    module.LIGHT = np.array(Style().light)
    module.LIGHT /= np.linalg.norm(module.LIGHT)
    module.mix = lambda a, b, k: (
        np.asarray(a, dtype=float) * (1 - k) + np.asarray(b, dtype=float) * k
    )
    module.wave = lambda t, cycles=1, phase=0: math.sin(math.tau * (t * cycles + phase))
    module.ease_wave = lambda t, cycles=1, phase=0: math.copysign(
        abs(module.wave(t, cycles, phase)) ** 0.8, module.wave(t, cycles, phase)
    )
    module.pulse = lambda t, at, width: (
        max(0.0, 1 - abs((t - at + 0.5) % 1 - 0.5) / width) if width > 0 else 0.0
    )
    module.smooth = lambda x: (
        min(1.0, max(0.0, x)) ** 2 * (3 - 2 * min(1.0, max(0.0, x)))
    )

    def resize(w, h, ground=None):
        module.W, module.H = w, h
        module.GROUND = h - 0.5 if ground is None else ground
        geometry = Canvas((w, h)).geometry
        module._XX, module._YY, module.BAYER_FULL = (
            geometry.xx,
            geometry.yy,
            geometry.bayer,
        )
        module.geometry = geometry

    for name in (
        "ellipse",
        "capsule",
        "poly",
        "ribbon",
        "dots",
        "stamp",
        "_flat",
        "_poly_mask",
        "_shift",
    ):

        def proxy(*args, _name=name, **kwargs):
            return getattr(module.geometry, _name)(*args, **kwargs)

        setattr(module, name, proxy)

    @dataclass
    class LegacyFrame(Canvas):
        rim_color: str = "#7fd8ff"
        rim_strength: float = 0.45
        outline: str = "#0a0910"

        def __post_init__(self):
            Canvas.__init__(
                self,
                (module.W, module.H),
                Style(
                    outline=self.outline,
                    rim=self.rim_color,
                    rim_strength=self.rim_strength,
                ),
            )

        def finish(self):
            frame = self.render()
            return frame.rgba, frame.emissive

    module.Frame = LegacyFrame
    module.resize = resize
    resize(128, 128)
    sys.modules["rig"] = module
