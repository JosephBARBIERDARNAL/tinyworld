"""Compare standalone tinyworld recipes against Afterward, without editing it.

Call verify(afterward, output) from Python.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from examples.robots import cutter, hauler, riveter, welder
from examples.robots.export import export_sheets


def verify(afterward, output):
    """Verify all four recipes and write outputs; return original reference hashes."""
    afterward, output = Path(afterward).resolve(), Path(output).resolve()
    sys.path.insert(0, str(afterward / "scripts/robot_concepts"))
    exporter = importlib.import_module("export")
    records = {}
    count = 0
    for recipe in (cutter, riveter, hauler, welder):
        name = recipe.__name__.rsplit(".", 1)[-1]
        original = importlib.import_module(name)
        records[name] = {}
        for clip, (n, fps, loop) in original.CLIPS.items():
            animation = recipe.animation(clip)
            assert (animation.frames, animation.fps, animation.loop) == (n, fps, loop)
            frames = animation.render()
            digest = hashlib.sha256()
            for i, frame in enumerate(frames):
                original_frame = original.draw(original.pose_at(clip, i)).finish()
                np.testing.assert_array_equal(
                    frame.rgba, original_frame[0], err_msg=f"{name}/{clip}/{i} RGBA"
                )
                np.testing.assert_array_equal(
                    frame.emissive,
                    original_frame[1],
                    err_msg=f"{name}/{clip}/{i} emissive",
                )
                digest.update(original_frame[0].tobytes())
                digest.update(original_frame[1].tobytes())
                count += 1
            records[name][clip] = {
                "frames": n,
                "fps": fps,
                "loop": loop,
                "sha256": digest.hexdigest(),
            }
        kind = exporter.ROBOTS[name]
        folder = output / kind
        for path in export_sheets(recipe, folder):
            clip = path.stem
            expected = afterward / "src/assets/enemies" / kind / f"{clip}.png"
            expected_pixels = np.asarray(Image.open(expected).convert("RGBA"))
            np.testing.assert_array_equal(
                np.asarray(Image.open(path).convert("RGBA")),
                expected_pixels,
                err_msg=str(expected),
            )
            records[name][clip]["sheet_sha256"] = hashlib.sha256(
                expected_pixels.tobytes()
            ).hexdigest()
            records[name][clip]["sheet_size"] = list(expected_pixels.shape[:2][::-1])
        recipe.animation().preview(folder / "preview.html", open_browser=False)
        print(
            f"{name}: {len(original.CLIPS)} clips match original frames, masks, and committed sheets",
            flush=True,
        )
    (output / "original-digests.json").write_text(
        json.dumps(records, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Verified {count} original frames exactly", flush=True)
    return records
