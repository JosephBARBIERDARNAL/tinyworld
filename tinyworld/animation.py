"""Pose interpolation and frame-exact animation export."""

from __future__ import annotations

import itertools
import json
import math
from collections.abc import Callable
from dataclasses import dataclass, fields, is_dataclass, replace
from numbers import Real
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

from .canvas import Canvas, Frame
from .material import Style


def ease(kind: str, t: float) -> float:
    """Ease normalized time; ``hold`` switches only at the destination key."""
    t = min(1.0, max(0.0, t))
    if kind == "linear":
        return t
    if kind == "in":
        return t * t
    if kind == "out":
        return 1 - (1 - t) ** 2
    if kind == "inout":
        return t * t * (3 - 2 * t)
    if kind == "snap":
        return 1 - (1 - t) ** 3.5
    if kind == "hold":
        return float(t == 1)
    raise ValueError(f"Unknown easing: {kind!r}")


def _blend(a: Any, b: Any, t: float) -> Any:
    if type(a) is not type(b):
        if (
            isinstance(a, Real)
            and isinstance(b, Real)
            and not isinstance(a, bool)
            and not isinstance(b, bool)
        ):
            return float(a) + (float(b) - float(a)) * t
        raise TypeError("Keyframe values must have matching types")
    if isinstance(a, bool) or a is None or isinstance(a, str):
        return b if t >= 1 else a
    if isinstance(a, Real):
        return float(a) + (float(b) - float(a)) * t
    if is_dataclass(a) and not isinstance(a, type):
        return replace(
            a,
            **{
                f.name: _blend(getattr(a, f.name), getattr(b, f.name), t)
                for f in fields(a)
                if f.init
            },
        )
    if isinstance(a, (tuple, list)):
        if len(a) != len(b):
            raise ValueError("Keyframe sequences must have matching lengths")
        return type(a)(_blend(x, y, t) for x, y in zip(a, b))
    if isinstance(a, dict):
        if a.keys() != b.keys():
            raise ValueError("Keyframe dictionaries must have matching keys")
        return {k: _blend(a[k], b[k], t) for k in a}
    raise TypeError(f"Cannot interpolate {type(a).__name__}")


@dataclass(frozen=True)
class Key:
    frame: float
    pose: Any
    ease: str = "linear"


def key(frame: float, pose: Any, ease: str = "linear") -> Key:
    """A pose at a frame number, with easing *into* this key."""
    if not math.isfinite(frame) or frame < 0:
        raise ValueError("Key frame must be finite and nonnegative")
    if ease not in ("linear", "in", "out", "inout", "snap", "hold"):
        raise ValueError(f"Unknown easing: {ease!r}")
    return Key(frame, pose, ease)


class Timeline:
    """Interpolate numbers, dataclasses, tuples, lists and dictionaries."""

    def __init__(self, *keys: Key):
        if not keys:
            raise ValueError("A timeline needs at least one key")
        for item in keys:
            key(item.frame, item.pose, item.ease)
        if any(a.frame >= b.frame for a, b in itertools.pairwise(keys)):
            raise ValueError("Keys must have strictly increasing frame numbers")
        for a, b in itertools.pairwise(keys):
            _blend(a.pose, b.pose, 0.5)
        self.keys = keys

    def __call__(self, frame: float) -> Any:
        if not math.isfinite(frame):
            raise ValueError("Frame must be finite")
        if frame <= self.keys[0].frame:
            return self.keys[0].pose
        for a, b in zip(self.keys, self.keys[1:]):
            if frame <= b.frame:
                if frame == b.frame:
                    return b.pose
                return _blend(
                    a.pose,
                    b.pose,
                    ease(b.ease, (frame - a.frame) / (b.frame - a.frame)),
                )
        return self.keys[-1].pose


class Animation:
    """Draw independent frames from a timeline or a function of phase.

    Loop phases are i / frames; one-shot phases are i / (frames - 1).
    Timelines always receive integer frame numbers. A one-frame clip uses 0.
    """

    def __init__(
        self,
        draw: Callable[[Canvas, Any], Frame | None],
        *,
        size=(128, 128),
        frames=1,
        fps=12.0,
        loop=True,
        style: Style | None = None,
        poses: Timeline | Callable[[float], Any] | None = None,
    ):
        if isinstance(frames, bool) or not isinstance(frames, int) or frames < 1:
            raise ValueError("frames must be a positive integer")
        if not math.isfinite(fps) or fps <= 0:
            raise ValueError("fps must be finite and positive")
        if not callable(draw) or (poses is not None and not callable(poses)):
            raise TypeError(
                "draw and poses must be callable (or poses may be a Timeline)"
            )
        Canvas(size, style)
        self.draw = draw
        self.size = tuple(size)
        self.frames = frames
        self.fps = float(fps)
        self.loop = bool(loop)
        self.style = style or Style()
        self.poses = poses

    def render_frame(self, index: int) -> Frame:
        if (
            isinstance(index, bool)
            or not isinstance(index, int)
            or not 0 <= index < self.frames
        ):
            raise IndexError("Frame index outside animation")
        phase = index / (self.frames if self.loop else max(1, self.frames - 1))
        pose = (
            self.poses(index)
            if isinstance(self.poses, Timeline)
            else self.poses(phase)
            if self.poses
            else phase
        )
        canvas = Canvas(self.size, self.style)
        result = self.draw(canvas, pose)
        if result is None:
            return canvas.render()
        if not isinstance(result, Frame) or result.rgba.shape[:2] != (
            self.size[1],
            self.size[0],
        ):
            raise ValueError(
                "draw must return None or a Frame matching the animation size"
            )
        return result

    def render(self) -> tuple[Frame, ...]:
        return tuple(self.render_frame(i) for i in range(self.frames))

    def save_sheet(
        self, path, *, crop=None, emissive_path=None, metadata_path=None, anchor=None
    ):
        """Save a horizontal RGBA strip; optional mask, crop and metadata.

        Crop is (left, top, right, bottom) in source pixels. Anchor is an
        (x, y) source position, adjusted into the cropped cell in metadata.
        """
        rendered = self.render()
        if crop is not None:
            rendered = tuple(frame.crop(crop) for frame in rendered)
        Image.fromarray(np.concatenate([f.rgba for f in rendered], axis=1)).save(path)
        if emissive_path is not None:
            mask = np.concatenate([f.emissive for f in rendered], axis=1)
            Image.fromarray(mask.astype(np.uint8) * 255).save(emissive_path)
        if metadata_path is not None:
            h, w = rendered[0].rgba.shape[:2]
            offset = (crop[0], crop[1]) if crop is not None else (0, 0)
            data = {
                "frame_size": [w, h],
                "frames": self.frames,
                "fps": self.fps,
                "loop": self.loop,
                "source_size": list(self.size),
                "offset": list(offset),
                "anchor": [anchor[0] - offset[0], anchor[1] - offset[1]]
                if anchor is not None
                else None,
            }
            Path(metadata_path).write_text(
                json.dumps(data, indent=2) + "\n", encoding="utf-8"
            )
        return Path(path)

    def save_gif(self, path, *, scale=4, background="#121424"):
        """Save an opaque, nearest-neighbor preview. GIF timing has 10 ms precision."""
        if self.fps > 100:
            raise ValueError(
                "GIF supports at most 100 fps; use the HTML preview or sprite sheet"
            )
        from .preview import composite

        images = [
            Image.fromarray(composite(frame, scale, background)).quantize(
                colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE
            )
            for frame in self.render()
        ]
        durations = [
            max(10, (round((i + 1) * 100 / self.fps) - round(i * 100 / self.fps)) * 10)
            for i in range(self.frames)
        ]
        options: dict[str, Any] = {"loop": 0} if self.loop else {}
        images[0].save(
            path,
            save_all=True,
            append_images=images[1:],
            duration=durations,
            disposal=2,
            optimize=False,
            **options,
        )
        return Path(path)

    def preview(self, path=None, *, scale=4, background="#121424", open_browser=True):
        """Write a standalone player with playback, stepping, zoom and glow."""
        from .preview import preview

        return preview(
            self, path, scale=scale, background=background, open_browser=open_browser
        )
