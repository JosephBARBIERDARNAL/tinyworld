"""Verify all active Python character families using unchanged source recipes.

Call verify(afterward, output) from a guarded Python script.
Each family runs in isolation to keep the legacy imports and canvas globals apart.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import multiprocessing
import sys
from pathlib import Path

import numpy as np

FAMILIES = ("robot", "monster", "quarry", "foreman", "marsh", "hero", "merchant")


def snapshot(project, family, backend):
    if backend == "tinyworld":
        from tools.afterward_bridge import install

        install()
    sys.path.insert(0, str(project / f"scripts/{family}_concepts"))
    records = {}

    def record(name, frames):
        hashes = []
        for frame in frames:
            if isinstance(frame, tuple):
                rgba, emissive = frame[:2]
            else:
                rgba = np.asarray(frame.convert("RGBA"))
                emissive = np.zeros(rgba.shape[:2], dtype=bool)
            digest = hashlib.sha256(rgba.tobytes())
            digest.update(emissive.tobytes())
            hashes.append(digest.hexdigest())
        records[name] = hashes
        print(f"{family}/{backend}/{name}: {len(hashes)} frames", flush=True)

    if family in ("robot", "monster", "quarry"):
        exporter = importlib.import_module("export")
        names = {
            "robot": ("cutter", "riveter", "hauler", "welder"),
            "monster": ("abomination", "mage", "catto", "mad_ghost"),
            "quarry": ("a_knapper", "b_anvil", "c_geode", "d_splinter", "e_lode"),
        }[family]
        variants = ("cobalt", "ember") if family == "quarry" else ("normal",)
        for variant in variants:
            if family == "quarry":
                exporter.palette.use_vein(variant)
            for name in names:
                actor = importlib.import_module(name)
                exporter.palette.use_cell(actor.CELL)
                for clip, (n, _fps, _loop) in actor.CLIPS.items():
                    record(
                        f"{variant}/{name}/{clip}",
                        (actor.draw(actor.pose_at(clip, i)).finish() for i in range(n)),
                    )
    elif family == "foreman":
        palette = importlib.import_module("palette")

        palette.use_cell(palette.BOSS_CELL)
        d_moves = importlib.import_module("d_moves")
        d_rig = importlib.import_module("d_rig")

        for clip, n in d_moves.LENGTHS.items():
            n = int(n) if clip in ("idle", "walk", "fall") else int(n) + 1
            record(
                clip,
                (d_rig.draw(*d_moves.clip_frame(clip, i)).finish() for i in range(n)),
            )
    elif family == "marsh":
        exporter = importlib.import_module("chapter_three_export")

        exporter.palette.use_cell(exporter.CELL)
        for actor in exporter.ACTORS:
            clips = {
                "idle": 40,
                "walk": 16,
                "attack": 84 if actor == "chain_reaper" else 66,
                "jump": 12,
                "fall": 8,
                "land": 12,
                "hurt": 6,
                "dead": 24,
            }
            if actor == "crimson_duelist":
                clips.update(guard=5, counter=22, guard_miss=10)
            for clip, n in clips.items():
                record(f"{actor}/{clip}", exporter.frames_for(actor, clip, n))
    elif family == "hero":
        exporter = importlib.import_module("q_export")

        for name, spec in exporter.SPECS.items():
            record(name, exporter.render_frames(exporter.frames_of(spec)))
        for name, spec in [
            (name, exporter.SPECS[name]) for name in exporter.BARE
        ] + list(exporter.BARE_ONLY.items()):
            record(
                f"bare/{name}",
                exporter.render_frames(exporter.frames_of(spec, bare=True)),
            )
    else:
        palette = importlib.import_module("palette")
        oracle = importlib.import_module("k_ceiling_oracle")

        palette.use_cell(palette.CELL)
        record(
            "oracle",
            (oracle.frame(i / oracle.FRAMES).finish() for i in range(oracle.FRAMES)),
        )
    return records


def _snapshot_worker(project, family, backend, output):
    records = snapshot(project, family, backend)
    (output / f"{family}-{backend}.json").write_text(
        json.dumps(records, indent=2) + "\n", encoding="utf-8"
    )


def verify(afterward, output, *, family=None):
    """Compare character families in isolated processes and return frame counts.

    Call under ``if __name__ == "__main__"`` when used in a Python script,
    because legacy recipes need separate processes with fresh module state.
    """
    if family is not None and family not in FAMILIES:
        raise ValueError(f"Unknown family: {family!r}")
    project, output = Path(afterward).resolve(), Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    context = multiprocessing.get_context("spawn")
    totals = {}
    for name in (family,) if family else FAMILIES:
        for backend in ("original", "tinyworld"):
            worker = context.Process(
                target=_snapshot_worker, args=(project, name, backend, output)
            )
            worker.start()
            worker.join()
            if worker.exitcode != 0:
                raise RuntimeError(f"{name}/{backend} verification process failed")
        original = json.loads(
            (output / f"{name}-original.json").read_text(encoding="utf-8")
        )
        actual = json.loads(
            (output / f"{name}-tinyworld.json").read_text(encoding="utf-8")
        )
        if actual != original:
            mismatch = [clip for clip in original if original[clip] != actual.get(clip)]
            raise AssertionError(f"Pixel mismatch in {name}: {mismatch}")
        totals[name] = sum(len(frames) for frames in original.values())
        print(
            f"PASS {name}: {totals[name]} frames match RGBA and emissive masks exactly",
            flush=True,
        )
    (output / "summary.json").write_text(
        json.dumps(totals, indent=2) + "\n", encoding="utf-8"
    )
    return totals
