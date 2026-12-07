"""The Welder: chapter 1's fourth unit, drawn from concept G.

A seam welder off the dry dock: a chamfered transformer box slung low on
three splayed legs, an earth spike trailed behind it on a cable, a work lamp
craned over the front and a jointed boom with an earthing shoe on the end.
The rig is a `Pose` of a handful of numbers; `draw` puts the body together
from it, and `pose_at` keys every clip the game plays.

It never strikes anyone. Its telegraph is the charge and the shoe: winding
up, it plants and sinks onto its legs, the charge fills the channel along
its waist from the earth toward the boom, the lamp swells red, and the shoe
comes down a finger above the deck. On the strike it earths into the floor
at its own feet, and the floor carries it to wherever the lamp is aimed:
the live patch the player has to leave is the game's, laid under them, and
is no part of this sheet. At rest an arc now and then crawls along the
channel. Killed, it shorts out, the channel stuttering as it jerks, and
comes apart into scrap (`export.py` cuts the pieces the game throws).
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from tinyworld import Canvas

from .motion import ease_wave, wave
from .palette import (
    ARC,
    ARC_HALO,
    BRASS,
    COIL_DIM,
    FLASH,
    GRILLE,
    HAZARD,
    OUTLINE,
    PISTON,
    PLATE,
    RIM,
    STEEL,
    STEEL_DEEP,
    VOID,
    eye,
)
from .parts import (
    DEATH_FRAMES,
    Body,
    crackle,
    fold,
    fry,
    keyed,
    leg,
    remains,
    step,
    zap,
)

TITLE = "the Welder"
HEIGHT_H = 0.9
CELL = 160
FLOOR = 159.5
MID = 80.0
HEAD_PX = (92, 96, 18)
CLIPS = {
    "idle": (24, 12.0, True),
    "walk": (16, 12.0, True),
    "attack": (16, 24.0, False),
    "hurt": (5, 24.0, False),
    "dead": (DEATH_FRAMES, 24.0, False),
}
STRIKE_FRAMES = {"attack": 9}
PIVOT = (80.0, 132.0)
LEGS = {
    "back": ((72.0, 132.0), (62.0, 142.0), (50.0, 152.0), True),
    "far_fore": ((80.0, 132.0), (88.0, 142.0), (92.0, 152.0), False),
    "near_fore": ((86.0, 133.0), (98.0, 144.0), (106.0, 152.0), True),
}
REST_ANKLES = tuple(v[2] for v in LEGS.values())
SPIKE = (36.0, 148.0)
CORE = (80.0, 120.0)


@dataclass
class Pose:
    crouch: float = 0.0
    shift: float = 0.0
    lean: float = 0.0
    look: tuple = (0.0, 0.0)
    ankles: tuple = REST_ANKLES
    reach: float = 0.0
    hot: float = 0.0
    flash: float = -1.0
    out: float = 0.0
    zap: float = 0.0
    fry: float = 0.0
    seed: int = 0
    gone: bool = False


G = Pose()


def _at(a, b, k):
    return (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k)


def draw(f: Canvas, p: Pose) -> None:
    if p.gone:
        return remains(f, CORE, p.seed)
    b = Body(PIVOT, p.shift, p.crouch, p.lean)
    live = p.hot if p.out < 0.5 else 0.0

    def limb(name, ankle):
        rest_hip, rest_knee, rest_ankle, near = LEGS[name]
        hip = b(*rest_hip)
        kn = fold(rest_hip, rest_knee, ankle, hip, rest_ankle)
        leg(
            f,
            hip,
            kn,
            ankle,
            ankle[0] + 8,
            name,
            near=near,
            w=(5.6, 4.4, 3.6),
            pad=(9, 6),
        )

    back, far_fore, near_fore = p.ankles
    bend = ((b(64, 128)[0] + SPIKE[0]) / 2 - 2, (b(64, 128)[1] + SPIKE[1]) / 2 + 2)
    f.capsule(b(64, 128), bend, 2.0, STEEL_DEEP, end_radius=1.6, group="cable")
    f.capsule(bend, SPIKE, 1.6, STEEL_DEEP, end_radius=1.4, group="cable")
    if live > 0.12:
        wire = ARC if p.flash >= 0 else ARC_HALO
        f.capsule(b(64, 128), bend, 0.7, wire, group="cable_live")
        f.capsule(bend, SPIKE, 0.7, wire, group="cable_live")
    sx, sy = SPIKE
    f.polygon(
        [(sx - 5, sy - 6), (sx + 5, sy - 5), (sx + 2, sy + 9), (sx - 1, sy + 9)],
        PLATE,
        bulge=0.4,
        group="spike",
    )
    f.polygon(
        [(sx - 5, sy - 6), (sx + 5, sy - 5), (sx + 5, sy - 2), (sx - 5, sy - 3)],
        HAZARD,
        group="spike",
        lines=False,
    )
    limb("back", back)
    limb("far_fore", far_fore)
    box = f.geometry.poly(
        [
            b(62, 112),
            b(67, 107),
            b(92, 107),
            b(97, 113),
            b(97, 128),
            b(92, 133),
            b(66, 133),
            b(62, 127),
        ],
        normal=(-0.05, -0.3, 1),
        bulge=0.75,
    )
    f.draw(box, STEEL, group="box")
    for k in range(3):
        x = 65 + k * 4
        f.polygon(
            [b(x, 111), b(x + 2, 111), b(x + 2, 119), b(x, 119)],
            GRILLE,
            group="box",
            clip=box.mask,
            lines=False,
        )
    f.polygon(
        [b(85, 108), b(93, 109), b(93, 114), b(85, 113)],
        HAZARD,
        group="box",
        clip=box.mask,
        lines=False,
    )
    f.capsule(
        b(63, 110), b(96, 109), 0.8, BRASS, group="box", clip=box.mask, lines=False
    )
    f.polygon(
        [b(63, 120), b(96, 119), b(96, 127), b(63, 128)],
        STEEL_DEEP,
        group="box",
        clip=box.mask,
        lines=False,
    )
    f.polygon(
        [b(64, 123), b(95, 122), b(95, 125), b(64, 126)],
        COIL_DIM,
        group="box",
        clip=box.mask,
        lines=False,
    )

    def channel(end):
        f.polygon(
            [b(64, 122), b(end, 121), b(end, 126), b(64, 127)],
            ARC_HALO,
            group="charge",
            clip=box.mask,
            lines=False,
        )
        f.capsule(
            b(64, 124),
            b(end, 123),
            0.8,
            ARC,
            group="charge",
            clip=box.mask,
            lines=False,
        )

    if p.fry > 0 and p.seed % 2 == 0:
        channel(95)
    elif live > 0.02:
        end = 64 + 31 * live
        channel(end)
        if live < 0.96:
            crackle(f, b(end, 124), 3.4, p.seed * 7, n=1, faint=live < 0.6)
    if p.zap > 0:
        zap(f, b(66, 124), b(93, 123), p.seed, jag=2.0, segs=4, faint=True)
    f.polygon(
        [b(66, 131), b(94, 130), b(93, 136), b(67, 137)],
        PLATE,
        bulge=0.5,
        group="skirt",
    )
    f.polygon(
        [b(68, 135), b(92, 134), b(92, 137), b(68, 138)],
        HAZARD,
        group="skirt",
        lines=False,
    )
    lx, ly = b(99 + p.look[0], 104 + p.look[1])
    f.capsule(b(88, 110), (lx - 4, ly), 3.2, STEEL_DEEP, end_radius=2.8, group="crane")
    f.ellipse((lx, ly), (6.2, 5.6), PLATE, group="lamp")
    f.ellipse((lx, ly - 4), (6.4, 3.4), STEEL, group="lamp")
    f.ellipse((lx + 1, ly + 2), (3.8, 3.4), VOID, group="lamp", lines=False)
    if p.out < 0.9:
        f.ellipse((lx + 2, ly + 2), (3.0, 2.8), eye(max(live, p.out)), group="lamp")
    limb("near_fore", near_fore)
    shoulder = b(97, 125)
    elbow = _at(b(107, 122), (112.0, 138.0), p.reach)
    wx, wy = _at(b(114, 127), (126.0, 146.0), p.reach)
    f.ellipse(shoulder, (5.4, 5.4), PISTON, group="boom")
    f.capsule(shoulder, elbow, 4.6, STEEL, end_radius=3.8, group="boom")
    f.ellipse(elbow, (4.4, 4.4), PISTON, group="boom")
    f.capsule(elbow, (wx, wy), 3.8, PISTON, end_radius=3.2, group="boom")
    housing = f.geometry.poly(
        [(wx - 6, wy - 5), (wx + 5, wy - 4), (wx + 5, wy + 4), (wx - 6, wy + 3)],
        normal=(0.1, -0.35, 1),
        bulge=0.7,
    )
    f.draw(housing, PLATE, group="shoe")
    f.polygon(
        [(wx - 4, wy - 5), (wx + 1, wy - 4), (wx + 1, wy - 1), (wx - 4, wy - 2)],
        HAZARD,
        group="shoe",
        clip=housing.mask,
        lines=False,
    )
    f.polygon(
        [(wx - 5, wy + 2), (wx + 6, wy + 3), (wx + 5, wy + 9), (wx - 4, wy + 8)],
        STEEL_DEEP,
        bulge=0.6,
        group="shoe_skirt",
    )
    tips = [(wx - 2, wy + 11), (wx + 3, wy + 11)]
    for i, tip in enumerate(tips):
        f.capsule((tip[0], wy + 6), tip, 2.2, PISTON, end_radius=1.2, group=f"prong{i}")
    gap = ((tips[0][0] + tips[1][0]) / 2, tips[0][1] + 1)
    if live > 0.55 and p.flash < 0:
        zap(f, tips[0], tips[1], p.seed * 13, jag=1.6, segs=3, faint=live < 0.75)
    if live > 0.85 and p.flash < 0:
        crackle(f, gap, 4.0 * live, p.seed * 3, n=2)
    if 0 <= p.flash < 1:
        r = 4.5 * (1 - p.flash) + 1.5
        f.ellipse(gap, (r + 1.4, r + 1.4), ARC_HALO, group="flash")
        f.ellipse(gap, (r, r), FLASH, group="flash")
        for s in (-1, 1):
            tail = (gap[0] + s * (5 + 7 * p.flash), gap[1] + 3)
            zap(f, gap, tail, p.seed * 11 + s, jag=2.0, segs=3, faint=p.flash > 0.5)
        crackle(f, gap, 9 - 4 * p.flash, p.seed + 5, n=3, faint=p.flash > 0.4)
    if p.fry > 0:
        points = [b(66, 124), b(95, 123), (lx, ly), gap, SPIKE, *p.ankles, b(80, 110)]
        fry(f, points, p.fry, p.seed)
    return


def _idle(t: float) -> Pose:
    return replace(
        G, crouch=1 + ease_wave(t, 1), look=(0.0, 0.5 * ease_wave(t, 1, -0.15))
    )


def _walk(t: float) -> Pose:
    phases = (0.25, 0.0, 0.5)
    strides = ((3.0, 2.0), (5.0, 3.5), (5.0, 3.5))
    ankles = tuple(
        (
            step(t + ph, x, y, s, lift)
            for ph, (s, lift), (x, y) in zip(phases, strides, REST_ANKLES)
        )
    )
    return replace(
        G,
        crouch=0.8 - 0.8 * wave(t, 2, 0.25),
        lean=0.02 * wave(t, 2),
        look=(0.5 * wave(t, 2, -0.1), 0.8 * wave(t, 4, -0.1)),
        reach=0.05 + 0.05 * wave(t, 2, -0.2),
        ankles=ankles,
    )


ATTACK = [
    (0, G, "linear"),
    (3, replace(G, reach=0.3, hot=0.3, lean=0.02, crouch=1), "inout"),
    (7, replace(G, reach=0.92, hot=0.9, lean=0.05, crouch=3.5, look=(0.5, 1.0)), "out"),
    (8, replace(G, reach=1.0, hot=1.0, lean=0.05, crouch=4.5, look=(0.5, 1.0)), "snap"),
    (
        9,
        replace(G, reach=1.0, hot=1.0, lean=0.05, crouch=5, look=(0.5, 1.0), flash=0),
        "snap",
    ),
    (
        11,
        replace(
            G, reach=0.98, hot=0.5, lean=0.04, crouch=4, look=(0.5, 1.0), flash=0.6
        ),
        "linear",
    ),
    (13, replace(G, reach=0.5, hot=0.15, crouch=-1, look=(0, -0.5)), "in"),
    (15, G, "inout"),
]
HURT = [
    (0, G, "linear"),
    (1, replace(G, shift=-2, lean=-0.05, crouch=-1, look=(-1, -1), out=0.5), "snap"),
    (4, G, "out"),
]


def pose_at(clip: str, i: int) -> Pose:
    if clip == "dead":
        return replace(G, gone=True, seed=i)
    t = i / CLIPS[clip][0]
    if clip == "idle":
        return replace(_idle(t), zap=float(i in (6, 7, 18)), seed=i)
    if clip == "walk":
        return replace(_walk(t), zap=float(i == 9), seed=i)
    return replace(keyed({"attack": ATTACK, "hurt": HURT}[clip], i), seed=i)


FRAMES, FPS = (CLIPS["idle"][0], CLIPS["idle"][1])


def animation(clip="idle"):
    """Create any of this robot’s original clips."""
    from tinyworld import Animation, Style

    count, fps, loop = CLIPS[clip]
    return Animation(
        draw,
        size=(CELL, CELL),
        frames=count,
        fps=fps,
        loop=loop,
        style=Style(outline=OUTLINE, rim=RIM, rim_strength=0.42),
        poses=lambda t: pose_at(clip, round(t * (count if loop else count - 1))),
    )
