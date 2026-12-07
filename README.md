# tinyworld

Create consistent pixel art and animations with Python drawing functions, color ramps and poses. Export transparent sprite sheets or preview animations in your browser. Python 3.11+.

## Quick start

Install from this checkout:

```sh
pip install .
```

```python
from dataclasses import dataclass
from tinyworld import Animation, Material, Style, Timeline, key

skin = Material(["#183c38", "#327b62", "#8acb84"])
eye = Material(["#ffe8a3"], emissive=True)


@dataclass
class Pose:
    bob: float = 0


def draw(canvas, pose):
    y = 18 + round(pose.bob)
    body = canvas.ellipse((16, y), (10, 8), skin, group="body")
    canvas.ellipse((20, y - 2), (2, 3), eye, clip=body.mask)


idle = Animation(
    draw,
    size=(32, 32),
    style=Style(outline="#0a1820", rim="#a3e4c2"),
    poses=Timeline(
        key(0, Pose()),
        key(6, Pose(2), ease="inout"),
        key(12, Pose(), ease="inout"),
    ),
    frames=12,
    fps=12,
    loop=True,
)

idle.preview()  # Opens a standalone HTML player
idle.save_sheet("idle.png")  # Transparent horizontal strip, native pixels
idle.save_gif("idle.gif")  # Enlarged preview
```

The player supports pause, frame stepping, scrubbing, zoom, speed, background color and optional glow. Space toggles playback; arrow keys step. Save a shareable preview without opening it:

```python
idle.preview("idle.html", scale=6, open_browser=False)
```

## Draw and customize

Coordinates are pixels: X right, Y down. Ellipse sizes and capsule widths are **radii**; ribbon widths are full widths. Rotation uses radians. Shapes paint back to front, without antialiasing.

```python
canvas.capsule((8, 8), (18, 20), 3, skin, end_radius=1)
canvas.polygon([(3, 5), (10, 3), (12, 12)], skin, bulge=0.6)
canvas.ribbon([(4, 8), (8, 14), (3, 20)], [2, 4, 1], skin)
canvas.pixels([(2, 3), (3, 4)], eye)
canvas.stamp(" R\nRR", at=(2, 2), palette={"R": "#ff3344"}, emissive=True)
```

Materials shade from the first color (shadow) to the last (highlight). Tune `ambient`, `dither`, `line`, `gloss`, `spec`, and `rim`; use `emissive=True` for lights. `Style` controls light direction, silhouette outline and rim color/strength. Materials and styles are immutable; use `dataclasses.replace` for variations:

```python
from dataclasses import replace

red_skin = replace(skin, ramp=["#381828", "#8b3548", "#ef8b79"])
```

Pass materials into your drawing functions to reuse an asset with different palettes or equipment. Shapes return their masks for clipping. Parts sharing a `group` have no internal separation line. Set `lines=False` or `outline=False` per shape when needed.

For custom geometry, use `canvas.geometry` to construct shapes without drawing them, then `canvas.draw(shape, material)`. `Shape(mask, n)` accepts a boolean mask and optional normals shaped `(3, height, width)`. `canvas.paint(mask, colors, ...)` accepts RGB arrays for custom pixel patterns. `canvas.render()` returns a `Frame` with editable NumPy `rgba` and `emissive` arrays; `Frame.save()` writes a PNG. A drawing function may return a `Frame` of the same size for custom postprocessing, including partial alpha.

## Animate

`Timeline` interpolates numbers, dataclasses, tuples, lists and dictionaries. A key's easing applies **into that key**: `linear`, `in`, `out`, `inout`, `snap` or `hold`. Booleans and strings switch at the destination key. Values outside the timeline hold the nearest endpoint.

Alternatively, compute poses with any Python function:

```python
from math import sin, tau

idle = Animation(
    draw,
    size=(32, 32),
    frames=24,
    fps=12,
    poses=lambda t: Pose(bob=round(2 * sin(tau * t))),
)
```

Loop phases are `i / frames`, excluding the repeated endpoint. One-shot phases are `i / (frames - 1)`, including both endpoints; a single frame uses zero. Timelines receive frame numbers directly. With no `poses`, `draw(canvas, t)` receives the phase. Random effects should use explicit seeds for repeatable output.

## Export

```python
idle.save_sheet(
    "idle.png",
    emissive_path="idle_emissive.png",
    metadata_path="idle.json",
    crop=(2, 1, 30, 32),  # left, top, right, bottom; same for every frame
    anchor=(16, 31),  # source-space anchor, adjusted by the crop
)
frame = idle.render_frame(0)
frame.save("still.png")
```

Metadata records cell size, frame count, FPS, looping, source size, crop offset and anchor. The emissive strip is black/white. Keep the same vertical crop and anchor across a character's clips to avoid jumps. Browser glow is a preview effect; exported sprite pixels remain unchanged. GIF previews use a solid background and have 10 ms timing precision; sprite sheets and HTML preserve the specified FPS.

## Afterward examples

Four complete robots—Cutter, Riveter, Hauler and Welder—use the public API in [`examples/robots`](examples/robots). Their 23 clips reproduce all 282 original frames, emissive masks and committed normal sprite sheets exactly.

Use the examples directly from this checkout:

```python
from examples.blob import blob
from examples.robots import cutter
from examples.robots.export import export_sheets

blob().preview()
cutter.animation("attack").preview()
export_sheets(cutter, "previews/cutter-sheets")  # All original cropped game sheets
```
