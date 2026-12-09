from dataclasses import replace

import numpy as np
import pytest
from PIL import Image

from tinyworld import Canvas, Material, Shape, Style

FLAT = Material(["#f04020"], emissive=True)


def test_pixel_centers_and_independent_canvases():
    small = Canvas((3, 5))
    small.ellipse((1.5, 2.5), 0.4, FLAT)
    large = Canvas((17, 7))
    large.pixels([(16.9, 6.9), (-1, 0), (17, 0)], FLAT)
    a, b = small.render(), large.render()
    assert np.argwhere(a.rgba[..., 3]).tolist() == [[2, 1]]
    assert a.rgba[2, 1].tolist() == [240, 64, 32, 255]
    assert np.argwhere(b.rgba[..., 3]).tolist() == [[6, 16]]
    assert np.array_equal(a.rgba, small.render().rgba)
    a.rgba[:] = 0
    assert small.render().rgba[2, 1, 3] == 255


def test_polygon_clipping_and_paint_order():
    canvas = Canvas((8, 8), Style(rim_strength=0))
    body = canvas.polygon([(1, 1), (6, 1), (6, 6), (1, 6)], FLAT)
    canvas.ellipse((5, 4), 3, Material(["#20ff40"], emissive=True), clip=body.mask)
    frame = canvas.render()
    assert frame.rgba[4, 5].tolist() == [32, 255, 64, 255]
    assert frame.rgba[4, 6, 3] == 0
    assert frame.rgba[1, 1].tolist() == [240, 64, 32, 255]
    assert np.array_equal(frame.emissive, body.mask)


def test_outline_groups_and_emissive_exclusion():
    def draw(group):
        c = Canvas((9, 7), Style(rim_strength=0, outline="#010203"))
        mat = Material(["#ff0000"], line="#0000ff", dither=0)
        c.polygon([(2, 2), (5, 2), (5, 5), (2, 5)], mat, group="arm")
        c.polygon([(5, 2), (7, 2), (7, 5), (5, 5)], mat, group=group)
        return c.render()

    separate, same = draw("hand"), draw("arm")
    assert separate.rgba[3, 4].tolist() == [0, 0, 255, 255]
    assert same.rgba[3, 4].tolist() == [255, 0, 0, 255]
    assert same.rgba[1, 3].tolist() == [1, 2, 3, 255]
    assert not same.emissive.any()


def test_stamps_custom_normals_and_crop(tmp_path):
    c = Canvas((6, 5))
    c.stamp(" R\nRR", (1, 1), {"R": "#ff2200"}, emissive=True)
    mask = np.zeros((5, 6), dtype=bool)
    mask[4, 5] = True
    c.draw(Shape(mask, None), Material(["#112233"], rim=False), outline=False)
    frame = c.render()
    assert frame.rgba[1, 2].tolist() == [255, 34, 0, 255]
    assert frame.rgba[4, 5].tolist() == [17, 34, 51, 255]
    assert not frame.emissive[4, 5]
    cropped = frame.crop((1, 1, 4, 3))
    cropped.save(tmp_path / "stamp.png")
    np.testing.assert_array_equal(
        np.asarray(Image.open(tmp_path / "stamp.png")), frame.rgba[1:3, 1:4]
    )
    np.testing.assert_array_equal(cropped.emissive, frame.emissive[1:3, 1:4])
    with pytest.raises(ValueError):
        frame.crop((-1, 0, 3, 2))


def test_shapes_and_material_customization():
    c = Canvas((20, 20))
    mat = Material(["#102030", "#405060"], gloss=0.2, spec="#ffffff")
    c.capsule((3, 4), (13, 14), 3, mat, end_radius=1)
    c.ribbon([(4, 5), (7, 9), (15, 11)], [2, 4, 1], mat, twist=[-1, 0, 1])
    red = replace(mat, ramp=["#ff0000"])
    assert red._ramp.tolist() == [[255, 0, 0]]
    assert mat.ramp == ("#102030", "#405060")
    assert c.render().rgba[..., 3].any()


@pytest.mark.parametrize("size", [(0, 4), (2, -1), (1.5, 2), (True, 4)])
def test_invalid_canvas(size):
    with pytest.raises(ValueError):
        Canvas(size)


@pytest.mark.parametrize(
    "factory",
    [
        lambda: Material([]),
        lambda: Material(["red"]),
        lambda: Material(["#fffffg"]),
        lambda: Material(["#ffffff"], ambient=2),
        lambda: Style(rim_strength=-1),
        lambda: Canvas(style=Style(light=(0, 0, 0))),
    ],
)
def test_invalid_style(factory):
    with pytest.raises(ValueError):
        factory()


def test_invalid_shapes_are_reported():
    c = Canvas((4, 4))
    for draw in (
        lambda: c.ellipse((1, 1), 0, FLAT),
        lambda: c.capsule((0, 0), (2, 2), -1, FLAT),
        lambda: c.polygon([(0, 0), (1, 1)], FLAT),
        lambda: c.ribbon([(0, 0), (1, 1)], [1], FLAT),
        lambda: c.draw(Shape(np.zeros((3, 3), dtype=bool), None), FLAT),
    ):
        with pytest.raises(ValueError):
            draw()


def test_negative_ambient_preserves_deep_shadow_ramps():
    canvas = Canvas((3, 3), Style(light=(0, 0, 1), rim_strength=0))
    material = Material(["#102030", "#405060", "#708090"], ambient=-0.2, dither=0)
    mask = np.ones((3, 3), dtype=bool)
    normals = np.zeros((3, 3, 3))
    normals[2] = 0.4
    canvas.draw(Shape(mask, normals), material, outline=False)
    assert canvas.render().rgba[1, 1].tolist() == [16, 32, 48, 255]
