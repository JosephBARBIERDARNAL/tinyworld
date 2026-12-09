"""Color ramps and rendering style."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np


def rgb(code: str) -> np.ndarray:
    if not isinstance(code, str) or re.fullmatch(r"#?[0-9a-fA-F]{6}", code) is None:
        raise ValueError("Colors must be six-digit RGB hex strings")
    code = code.lstrip("#")
    return np.array([int(code[i : i + 2], 16) for i in (0, 2, 4)], dtype=np.float64)


@dataclass(frozen=True)
class Material:
    """A shadow-to-highlight ramp. Negative ambient deepens the shadows."""

    ramp: tuple[str, ...] | list[str]
    line: str | None = None
    emissive: bool = False
    dither: float = 0.03
    ambient: float = 0.28
    rim: bool = True
    gloss: float = 0.0
    spec: str | None = None

    _ramp: np.ndarray = field(init=False, repr=False, compare=False)
    _line: np.ndarray = field(init=False, repr=False, compare=False)
    _spec: np.ndarray | None = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        if not self.ramp:
            raise ValueError("A material needs at least one color")
        if (
            not all(math.isfinite(v) for v in (self.dither, self.ambient, self.gloss))
            or self.dither < 0
            or self.ambient > 1
            or not 0 <= self.gloss <= 1
        ):
            raise ValueError(
                "dither must be nonnegative; ambient must not exceed 1; gloss must be between 0 and 1"
            )
        object.__setattr__(self, "ramp", tuple(self.ramp))
        object.__setattr__(self, "_ramp", np.array([rgb(c) for c in self.ramp]))
        object.__setattr__(
            self, "_line", rgb(self.line) if self.line else self._ramp[0] * 0.55
        )
        object.__setattr__(self, "_spec", rgb(self.spec) if self.spec else None)


@dataclass(frozen=True)
class Style:
    outline: str = "#0a0910"
    rim: str = "#7fd8ff"
    rim_strength: float = 0.45
    light: tuple[float, float, float] = (-0.55, -0.62, 0.56)

    def __post_init__(self):
        rgb(self.outline)
        rgb(self.rim)
        if not math.isfinite(self.rim_strength) or not 0 <= self.rim_strength <= 1:
            raise ValueError("rim_strength must be between 0 and 1")
