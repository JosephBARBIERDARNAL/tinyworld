"""The Hauler: chapter 1's heavy unit, drawn from concept F.

A pack walker: a long, low cargo body on four short legs, built to carry
plate along the docks, with a sensor head hung low at the front like a
bull's and a coil mortar bolted to its back. `draw` puts it together from a
`Pose`; `pose_at` keys every clip the game plays.

Its telegraph is the whole body: winding up, it rears back on its hind legs
to lift the barrel, the three coils light one after another, and a lamp at
the mortar's mouth goes red with the head's, arcs jumping from coil to coil
and crackling at the mouth. The shot, a ball of charge, leaves in a
discharge that shoves it back, and it comes down onto its forelegs again.
At rest an arc now and then jumps along the coils. Killed, it shorts out,
the coils stuttering as it jerks, and comes apart into scrap (`export.py`
cuts the pieces the game throws).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from tinyworld import Canvas

from .motion import ease_wave, wave
from .palette import (
    ARC_HALO,
    BRASS,
    COIL,
    COIL_DIM,
    EYE_DIM,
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

TITLE = "the Hauler"
HEIGHT_H = 1.1
CELL = 160
FLOOR = 159.5
MID = 84.0
HEAD_PX = (106, 106, 24)
CLIPS = {
    "idle": (24, 12.0, True),
    "walk": (16, 12.0, True),
    "attack": (16, 24.0, False),
    "hurt": (5, 24.0, False),
    "dead": (DEATH_FRAMES, 24.0, False),
}
STRIKE_FRAMES = {"attack": 9}
PIVOT = (66.0, 124.0)
LEGS = {
    "far_hind": ((60.0, 123.0), (55.0, 138.0), (58.0, 152.0), False),
    "far_fore": ((92.0, 123.0), (96.0, 138.0), (92.0, 152.0), False),
    "near_hind": ((70.0, 124.0), (65.0, 139.0), (68.0, 152.0), True),
    "near_fore": ((102.0, 124.0), (107.0, 139.0), (103.0, 152.0), True),
}
REST_ANKLES = tuple(v[2] for v in LEGS.values())
MORTAR = 31.0
MORTAR_ANGLE = math.radians(10)


@dataclass
class Pose:
    crouch: float = 0.0
    shift: float = 0.0
    rear: float = 0.0
    head: tuple = (0.0, 0.0)
    aim: float = 0.0
    hot: float = 0.0
    flash: float = -1.0
    ankles: tuple = REST_ANKLES
    out: float = 0.0
    zap: float = 0.0
    fry: float = 0.0
    seed: int = 0
    gone: bool = False


G = Pose()
CORE = (82.0, 118.0)


def draw(f: Canvas, p: Pose) -> None:
    if p.gone:
        return remains(f, CORE, p.seed)
    b = Body(PIVOT, p.shift, p.crouch, -p.rear)

    def limb(name, ankle):
        rest_hip, rest_knee, rest_ankle, near = LEGS[name]
        hip = b(*rest_hip)
        w = (5.4, 4.4, 4.0) if near else (4.6, 3.6, 3.2)
        kn = fold(rest_hip, rest_knee, ankle, hip, rest_ankle)
        leg(f, hip, kn, ankle, ankle[0] + 8, name, near=near, w=w, pad=(5, 6), knob=0.2)

    far_hind, far_fore, near_hind, near_fore = p.ankles
    limb("far_hind", far_hind)
    limb("far_fore", far_fore)
    a = b(70, 106)
    angle = MORTAR_ANGLE + p.aim + p.rear
    end = (a[0] + MORTAR * math.cos(angle), a[1] - MORTAR * math.sin(angle))

    def along(k):
        return (a[0] + (end[0] - a[0]) * k, a[1] + (end[1] - a[1]) * k)

    f.polygon(
        [b(66, 110), b(80, 108), b(80, 112), b(66, 114)],
        STEEL_DEEP,
        bulge=0.4,
        group="cradle",
    )
    f.capsule(a, end, 5.0, STEEL_DEEP, end_radius=4.2, group="mortar")
    f.capsule(along(0.84), end, 5.0, PISTON, end_radius=4.6, group="muzzle")
    lamp = eye(p.hot) if p.hot > 0.05 and p.out < 0.3 else STEEL
    f.ellipse(along(0.78), (1.0, 5.2), lamp, rotation=-angle, group="mortar_lamp")
    f.ellipse(end, (1.6, 3.6), VOID, rotation=-angle, group="muzzle", lines=False)
    coils = [along(0.22 + i * 0.17) for i in range(3)]
    lit = []
    for i, c in enumerate(coils):
        on = (
            p.hot > (i + 1) / 3.2
            and p.out < 0.3
            or (p.fry > 0 and (p.seed + i) % 2 == 0)
        )
        lit.append(on)
        f.ellipse(c, (2.4, 6.2), BRASS, rotation=-angle, group=f"coil{i}")
        f.ellipse(
            c, (1.2, 5.0), COIL if on else COIL_DIM, rotation=-angle, group=f"coil{i}"
        )
    top = (math.sin(angle) * -4.5, math.cos(angle) * -4.5)
    for i in range(2):
        if lit[i] and lit[i + 1] and (p.fry == 0):
            zap(
                f,
                (coils[i][0] + top[0], coils[i][1] + top[1]),
                (coils[i + 1][0] + top[0], coils[i + 1][1] + top[1]),
                p.seed * 3 + i,
                jag=2.0,
                segs=3,
            )
    if p.zap > 0:
        zap(
            f,
            (coils[0][0] + top[0], coils[0][1] + top[1]),
            (coils[2][0] + top[0], coils[2][1] + top[1]),
            p.seed,
            jag=2.0,
            segs=3,
            faint=True,
        )
    if p.hot > 0.8 and p.flash < 0:
        crackle(f, end, 7, p.seed, n=2)
    if 0 <= p.flash < 1:
        r = 5.0 * (1 - p.flash) + 1.5
        d = 3 + 4 * p.flash
        fc = (end[0] + d * math.cos(angle), end[1] - d * math.sin(angle))
        f.ellipse(fc, (r + 1.4, r + 1.4), ARC_HALO, group="flash")
        f.ellipse(fc, (r, r), FLASH, group="flash")
        crackle(f, fc, 11 - 5 * p.flash, p.seed + 5, n=4, faint=p.flash > 0.4)
    body = f.geometry.poly(
        [b(54, 114), b(60, 107), b(104, 107), b(110, 113), b(108, 128), b(56, 128)],
        normal=(0, -0.3, 1),
        bulge=0.9,
    )
    f.draw(body, STEEL, group="body")
    f.polygon(
        [b(56, 121), b(108, 121), b(108, 124), b(56, 124)],
        HAZARD,
        group="body",
        clip=body.mask,
        lines=False,
    )
    for k in range(6):
        f.polygon(
            [
                b(58 + k * 9, 121),
                b(61 + k * 9, 121),
                b(59 + k * 9, 124),
                b(56 + k * 9, 124),
            ],
            STEEL_DEEP,
            group="body",
            clip=body.mask,
            lines=False,
        )
    for k in range(4):
        f.polygon(
            [
                b(86 + k * 4, 110),
                b(87 + k * 4, 110),
                b(87 + k * 4, 117),
                b(86 + k * 4, 117),
            ],
            GRILLE,
            group="body",
            clip=body.mask,
            lines=False,
        )
    f.capsule(
        b(58, 111), b(104, 111), 0.5, PLATE, group="body", clip=body.mask, lines=False
    )
    if p.out < 0.5:
        f.pixels([b(60, 116), b(62, 116)], EYE_DIM, group="body")
    hx, hy = b(116 + p.head[0], 118 + p.head[1])
    f.capsule(b(104, 114), (hx - 4, hy), 4.6, PISTON, end_radius=4.0, group="neck")
    head = f.geometry.poly(
        [
            (hx - 6, hy - 6),
            (hx + 6, hy - 5),
            (hx + 8, hy + 1),
            (hx + 5, hy + 6),
            (hx - 6, hy + 5),
        ],
        normal=(0.2, -0.3, 1),
        bulge=0.8,
    )
    f.draw(head, PLATE, group="head")
    f.ellipse((hx + 3, hy - 1), (3.0, 3.0), VOID, group="head", lines=False)
    lens = (eye(p.hot) if p.hot > 0.05 else EYE_DIM) if p.out < 0.5 else None
    if lens is not None:
        f.ellipse((hx + 3.5, hy - 1), (1.9, 1.9), lens, group="head")
    f.polygon(
        [(hx - 5, hy + 3), (hx + 5, hy + 3), (hx + 4, hy + 5), (hx - 5, hy + 5)],
        GRILLE,
        group="head",
        clip=head.mask,
        lines=False,
    )
    limb("near_hind", near_hind)
    limb("near_fore", near_fore)
    if p.fry > 0:
        points = [
            *coils,
            end,
            b(56, 116),
            b(106, 116),
            b(80, 126),
            (hx + 3, hy),
            *p.ankles,
        ]
        fry(f, points, p.fry, p.seed)
    return


def _idle(t: float) -> Pose:
    return replace(
        G, crouch=1 + ease_wave(t, 1), head=(0.0, 0.8 * ease_wave(t, 1, -0.15))
    )


def _walk(t: float) -> Pose:
    phases = (0.5, 0.75, 0.0, 0.25)
    ankles = tuple(
        (step(t + ph, x, y, 7.0, 4.0) for ph, (x, y) in zip(phases, REST_ANKLES))
    )
    return replace(
        G,
        crouch=0.8 - 0.8 * math.cos(math.tau * 4 * t),
        rear=0.015 * wave(t, 2),
        head=(0.6 * wave(t, 2, -0.1), 1.0 * wave(t, 4, -0.1)),
        ankles=ankles,
    )


ATTACK = [
    (0, G, "linear"),
    (8, replace(G, rear=0.2, aim=0.0, hot=1, head=(-1, -1), crouch=-1), "linear"),
    (
        9,
        replace(G, rear=0.22, aim=0.0, hot=1, shift=-3, head=(-2, -1), flash=0),
        "snap",
    ),
    (
        10,
        replace(G, rear=0.2, aim=0.0, hot=0.6, shift=-2, head=(-1, 0), flash=0.5),
        "linear",
    ),
    (
        12,
        replace(G, rear=-0.02, aim=0.0, hot=0.1, shift=1, crouch=1.5, head=(1, 1)),
        "in",
    ),
    (15, G, "inout"),
]
HURT = [
    (0, G, "linear"),
    (1, replace(G, rear=0.06, shift=-2, head=(-2, -2), out=0.5), "snap"),
    (4, G, "out"),
]


def pose_at(clip: str, i: int) -> Pose:
    t = i / CLIPS[clip][0]
    if clip == "dead":
        return replace(G, gone=True, seed=i)
    if clip == "idle":
        return replace(_idle(t), zap=float(i in (7, 8, 19)), seed=i)
    if clip == "walk":
        return replace(_walk(t), zap=float(i == 5), seed=i)
    p = replace(keyed({"attack": ATTACK, "hurt": HURT}[clip], i), seed=i)
    return p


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
