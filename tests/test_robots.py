"""Golden hashes captured from the unchanged Afterward renderer.

Each hash covers every original RGBA byte and emissive bit, in frame order.
These tests run without Afterward, including in the standalone GitHub repo.
"""

import hashlib
import importlib
import json
from pathlib import Path

import pytest

GOLDEN = json.loads(
    (Path(__file__).parent / "fixtures/robots.json").read_text(encoding="utf-8")
)


@pytest.mark.parametrize(
    "name,clip", [(name, clip) for name, clips in GOLDEN.items() for clip in clips]
)
def test_original_robot_pixels_and_timing(name, clip):
    recipe = importlib.import_module(f"examples.robots.{name}")
    animation = recipe.animation(clip)
    expected = GOLDEN[name][clip]
    assert (animation.frames, animation.fps, animation.loop) == (
        expected["frames"],
        expected["fps"],
        expected["loop"],
    )
    digest = hashlib.sha256()
    for frame in animation.render():
        digest.update(frame.rgba.tobytes())
        digest.update(frame.emissive.tobytes())
    assert digest.hexdigest() == expected["sha256"]


@pytest.mark.parametrize("name", list(GOLDEN))
def test_original_game_sheets(name, tmp_path):
    import numpy as np
    from PIL import Image

    from examples.robots.export import export_sheets

    recipe = importlib.import_module(f"examples.robots.{name}")
    for path in export_sheets(recipe, tmp_path):
        expected = GOLDEN[name][path.stem]
        with Image.open(path) as image:
            assert list(image.size) == expected["sheet_size"]
            rgba = np.asarray(image.convert("RGBA"))
        assert hashlib.sha256(rgba.tobytes()).hexdigest() == expected["sheet_sha256"]
        with Image.open(path.with_stem(path.stem + "_emissive")) as mask:
            assert mask.size == tuple(expected["sheet_size"])
        metadata = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        assert metadata["frames"] == expected["frames"]
        assert metadata["fps"] == expected["fps"]
        assert metadata["loop"] == expected["loop"]
