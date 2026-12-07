"""Export the robots with Afterward’s shared height and centered crop."""

from pathlib import Path

import numpy as np


def export_sheets(recipe, output):
    """Write every clip, its emissive mask and metadata, using only tinyworld."""
    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    shots = {clip: recipe.animation(clip).render() for clip in recipe.CLIPS}
    ink = np.any(
        [frame.rgba[..., 3] > 0 for frames in shots.values() for frame in frames],
        axis=0,
    )
    top = int(np.nonzero(ink.any(axis=1))[0].min())
    mid = round(recipe.MID)
    paths = []
    for clip, frames in shots.items():
        used = np.nonzero(
            np.any([(frame.rgba[..., 3] > 0).any(axis=0) for frame in frames], axis=0)
        )[0]
        half = min(
            max(mid - int(used.min()), int(used.max()) + 1 - mid) + 2,
            mid,
            recipe.CELL - mid,
        )
        path = output / f"{clip}.png"
        recipe.animation(clip).save_sheet(
            path,
            crop=(mid - half, top, mid + half, int(recipe.FLOOR) + 1),
            emissive_path=output / f"{clip}_emissive.png",
            metadata_path=path.with_suffix(".json"),
            anchor=(mid, int(recipe.FLOOR) + 1),
        )
        paths.append(path)
    return paths
