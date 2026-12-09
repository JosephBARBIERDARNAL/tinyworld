"""Self-contained browser previews; no server or GUI dependency."""

from __future__ import annotations

import base64
import io

import numpy as np
from PIL import Image, ImageColor


def composite(frame, scale, background):
    if isinstance(scale, bool) or not isinstance(scale, int) or scale < 1:
        raise ValueError("scale must be a positive integer")
    bg = np.array(ImageColor.getrgb(background), dtype=float)
    if bg.shape != (3,):
        raise ValueError("background must be an RGB color")
    rgba = frame.rgba.repeat(scale, 0).repeat(scale, 1).astype(float)
    alpha = rgba[..., 3:4] / 255
    return np.clip(bg * (1 - alpha) + rgba[..., :3] * alpha, 0, 255).astype(np.uint8)


def _png(array):
    data = io.BytesIO()
    Image.fromarray(array).save(data, format="PNG")
    return "data:image/png;base64," + base64.b64encode(data.getvalue()).decode("ascii")
