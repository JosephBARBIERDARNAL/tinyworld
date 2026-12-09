import json
from dataclasses import dataclass

import numpy as np
import pytest
from PIL import GifImagePlugin, Image

from tinyworld import Animation, Canvas, Material, Timeline, ease, key


@dataclass
class Pose:
    position: tuple = (1, 2)
    hot: float = 0
    gone: bool = False


def test_nested_keyframes_easing_and_endpoints():
    a, b = Pose(), Pose((5, 6), 1, True)
    timeline = Timeline(key(2, a), key(6, b, ease="in"))
    assert timeline(-1) is a
    assert timeline(4) == Pose((2, 3), 0.25, False)
    assert timeline(6) is b
    assert timeline(9) is b
    assert Timeline(key(0, {"a": [0, 2]}), key(4, {"a": [4, 6]}))(2) == {"a": [2, 4]}
    assert Timeline(key(0, a), key(4, b, ease="hold"))(3) == a
    assert ease("snap", 0.5) > ease("out", 0.5)


def test_timing_contract_for_loops_and_one_shots():
    observed = []

    def draw(canvas, pose):
        observed.append(pose)

    Animation(draw, size=(1, 1), frames=4).render()
    assert observed == [0, 0.25, 0.5, 0.75]
    observed.clear()
    Animation(draw, size=(1, 1), frames=4, loop=False).render()
    assert observed == [0, 1 / 3, 2 / 3, 1]
    observed.clear()
    Animation(draw, size=(1, 1), loop=False).render()
    assert observed == [0]
    observed.clear()
    Animation(
        draw, size=(1, 1), frames=3, poses=Timeline(key(0, 0), key(2, 8))
    ).render()
    assert observed == [0, 4, 8]


def test_export_sheet_mask_crop_metadata_and_gif(tmp_path):
    def draw(c, t):
        c.pixels([(1 + round(t * 2), 1)], Material(["#ff2200"], emissive=True))

    animation = Animation(draw, size=(5, 3), frames=3, fps=12, loop=False)
    sheet, mask, metadata = (
        tmp_path / name for name in ("sheet.png", "mask.png", "sheet.json")
    )
    animation.save_sheet(
        sheet,
        crop=(1, 0, 4, 3),
        emissive_path=mask,
        metadata_path=metadata,
        anchor=(2, 3),
    )
    rgba = np.asarray(Image.open(sheet))
    assert rgba.shape == (3, 9, 4)
    assert np.argwhere(rgba[..., 3]).tolist() == [[1, 0], [1, 4], [1, 8]]
    np.testing.assert_array_equal(np.asarray(Image.open(mask)) > 0, rgba[..., 3] > 0)
    assert json.loads(metadata.read_text(encoding="utf-8")) == {
        "frame_size": [3, 3],
        "frames": 3,
        "fps": 12,
        "loop": False,
        "source_size": [5, 3],
        "offset": [1, 0],
        "anchor": [1, 3],
    }
    path = animation.save_gif(tmp_path / "clip.gif", scale=2)
    with Image.open(path) as gif:
        assert isinstance(gif, GifImagePlugin.GifImageFile)
        assert gif.n_frames == 3
        assert gif.size == (10, 6)
        assert "loop" not in gif.info
        duration = 0
        for i in range(gif.n_frames):
            gif.seek(i)
            duration += gif.info["duration"]
        assert duration == 250


@pytest.mark.parametrize(
    "factory",
    [
        lambda: Timeline(),
        lambda: Timeline(key(2, 0), key(1, 1)),
        lambda: Timeline(key(1, 0), key(1, 1)),
        lambda: key(-1, 0),
        lambda: key(0, 0, "oops"),
        lambda: key(float("nan"), 0),
        lambda: Timeline(key(0, (1,)), key(2, (1, 2))),
        lambda: Timeline(key(0, {"a": 0}), key(2, {"b": 1})),
        lambda: Animation(lambda c, t: None, frames=0),
        lambda: Animation(lambda c, t: None, fps=0),
    ],
)
def test_invalid_animations(factory):
    with pytest.raises((ValueError, TypeError)):
        factory()


def test_invalid_frame_index():
    with pytest.raises(IndexError):
        Animation(lambda c, t: None).render_frame(-1)


def test_readme_quick_start(tmp_path, monkeypatch):
    import re
    import runpy
    from pathlib import Path

    monkeypatch.chdir(tmp_path)
    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(
        encoding="utf-8"
    )
    quick_start = readme.split("## Quick start\n", 1)[1].split("\n## Features", 1)[0]
    snippets = re.findall(r"```(?:python|py)\n(.*?)```", quick_start, re.DOTALL)
    assert snippets
    namespace = {}
    for index, snippet in enumerate(snippets):
        source = tmp_path / f"quick_start_{index}.py"
        source.write_text(snippet, encoding="utf-8")
        namespace = runpy.run_path(str(source), init_globals=namespace)
    assert (tmp_path / "idle.png").exists()
    assert (tmp_path / "idle.gif").exists()


def test_custom_postprocessing_and_partial_alpha():
    def draw(canvas, t):
        frame = canvas.render()
        frame.rgba[0, 0] = (255, 0, 0, 128)
        frame.emissive[0, 0] = True
        return frame

    frame = Animation(draw, size=(2, 2)).render_frame(0)
    assert frame.rgba[0, 0].tolist() == [255, 0, 0, 128]
    assert frame.emissive[0, 0]
    with pytest.raises(ValueError):
        Animation(lambda c, t: Canvas((1, 1)).render(), size=(2, 2)).render_frame(0)
