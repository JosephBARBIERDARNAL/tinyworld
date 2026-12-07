"""Create pixel art with drawing functions, poses and animations."""

from .animation import Animation, Key, Timeline, ease, key
from .canvas import Canvas, Frame
from .geometry import Shape
from .material import Material, Style

__version__ = "0.0.1"
__all__ = [
    "Animation",
    "Canvas",
    "Frame",
    "Key",
    "Material",
    "Shape",
    "Style",
    "Timeline",
    "ease",
    "key",
]
