"""A complete tinyworld asset with customizable materials and keyframed motion."""

from dataclasses import dataclass
from pathlib import Path

from tinyworld import Animation, Material, Style, Timeline, key


@dataclass(frozen=True)
class Pose:
    bob: float = 0


def blob(material=None):
    skin = material or Material(["#183c38", "#327b62", "#8acb84"])
    eye = Material(["#ffe8a3"], emissive=True)

    def draw(canvas, pose):
        y = 18 + round(pose.bob)
        body = canvas.ellipse(
            center=(16, y), radius=(10, 8), material=skin, group="body"
        )
        canvas.ellipse(center=(20, y - 2), radius=(2, 3), material=eye, clip=body.mask)

    return Animation(
        draw,
        size=(32, 32),
        frames=12,
        fps=12,
        loop=True,
        style=Style(outline="#0a1820", rim="#a3e4c2"),
        poses=Timeline(
            key(0, Pose()), key(6, Pose(2), ease="inout"), key(12, Pose(), ease="inout")
        ),
    )


if __name__ == "__main__":
    output = Path("previews/blob")
    output.mkdir(parents=True, exist_ok=True)
    idle = blob()
    idle.save_sheet(output / "idle.png")
    idle.preview(output / "preview.html")
