"""Self-contained browser previews; no server or GUI dependency."""

from __future__ import annotations

import base64
import io
import json
import tempfile
import webbrowser
from pathlib import Path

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


def preview(animation, path, *, scale, background, open_browser):
    frames = animation.render()
    composite(frames[0], scale, background)
    rgba = np.concatenate([f.rgba for f in frames], axis=1)
    glow = rgba.copy()
    glow[..., 3] *= np.concatenate([f.emissive for f in frames], axis=1)
    options = {
        "width": animation.size[0],
        "height": animation.size[1],
        "frames": animation.frames,
        "fps": animation.fps,
        "loop": animation.loop,
        "scale": scale,
        "background": ImageColor.getrgb(background),
        "image": _png(rgba),
        "glow": _png(glow),
    }
    template = Path(__file__).with_name("player.html").read_text(encoding="utf-8")
    html = template.replace("/*OPTIONS*/", json.dumps(options))
    if path is None:
        with tempfile.NamedTemporaryFile(
            suffix=".html", prefix="tinyworld-", delete=False
        ) as handle:
            path = Path(handle.name)
    path = Path(path).resolve()
    path.write_text(html, encoding="utf-8")
    if open_browser:
        webbrowser.open(path.as_uri())
    return path
