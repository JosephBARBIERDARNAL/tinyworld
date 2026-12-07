"""Afterward’s original steel and electric color ramps."""

import math

from tinyworld import Material

from .motion import smooth

RIM = "#8fb6ff"
OUTLINE = "#05040e"

# Chapter 1's tiles: #0e0b20 deep, #161731 body, #282c47 mid, #3b435c light.
STEEL = Material(
    ["#0e0b20", "#161731", "#282c47", "#3b435c", "#525b78"], line="#060412"
)
STEEL_DEEP = Material(["#08061a", "#0e0b20", "#161731", "#20243c"], line="#040310")
PLATE = Material(
    ["#161731", "#232743", "#343a5a", "#4a5374", "#636e92"], line="#09071a"
)
PISTON = Material(
    ["#282c47", "#3b435c", "#525b78", "#6f7a9c", "#919cc0"],
    line="#0e0b20",
    gloss=0.22,
    spec="#c3cbe4",
)
# A worn, warmer steel for the parts that do the work.
BRASS = Material(
    ["#2a2033", "#45354a", "#604b5c", "#7e6473", "#9c8089"], line="#140e1c"
)

# The chapter's greens: its trim, and so its lights.
GREEN = Material(
    ["#0a2420", "#13443f", "#1f6a46", "#2d814f", "#56af56"], line="#061613"
)
GREEN_LIT = Material(["#2d814f", "#56af56", "#88d660"], emissive=True)
EYE = Material(["#88d660"], emissive=True)

# Its own amber: the hazard stripes it is painted in, and the lamp it warns
# with. Nothing else in the chapter is this colour.
HAZARD = Material(
    ["#3a2408", "#6b4310", "#9c661a", "#cf9227", "#f5bb45"], line="#1c1004"
)
LAMP = Material(["#ff9c22", "#ffc457", "#ffe7b0"], emissive=True)
LAMP_DIM = Material(["#6b3c08", "#99590e"], emissive=True)
LAMP_RED = Material(["#ff3a2a", "#ff7a5a", "#ffc0a8"], emissive=True)
# A slot or a visor is lit flat: one colour, so it reads as amber rather
# than blowing out to the white at the top of a bulb's ramp.
VISOR = Material(["#ffb43a"], emissive=True)
VISOR_DIM = Material(["#a8650c"], emissive=True)
VISOR_RED = Material(["#ff5a2a"], emissive=True)

# The dark under a grille or inside a socket: flat, never lit or rimmed.
VOID = Material(["#040310"], rim=False, ambient=1.0, dither=0)
GRILLE = Material(["#0a0818"], rim=False, ambient=1.0, dither=0)

# What the Foreman turned out to run on. The concepts above were drawn as a
# furnace and are kept in those colours, because they are the record of a
# choice made in them; the body that was chosen runs on electricity instead,
# and everything it gives off is cold. The hazard paint stays warm, so the
# charge and the paint never read as the same thing.
ARC = Material(["#17306f", "#2f7fd0", "#7fd8ff", "#eaf8ff"], emissive=True)
ARC_DIM = Material(["#1e3f8f", "#3a7fd0"], emissive=True)
SPARK = Material(["#bfeaff"], emissive=True)
# A slot or a visor lit by that charge: flat, one colour, as the ambers are.
SLOT = Material(["#7fd8ff"], emissive=True)

# The furnace's own smoke and embers, shared by the concepts and the rig.
SMOKE = [
    Material(["#1a1b33", "#23253f"], rim=False, ambient=0.7, dither=0),
    Material(["#121327", "#1a1b33"], rim=False, ambient=0.7, dither=0),
]
EMBER = Material(["#ff7a28"], emissive=True)

EYE = Material(["#88d660"], emissive=True)
EYE_DIM = Material(["#2d814f"], emissive=True)
EYE_HOT = Material(["#ff3a2a"], emissive=True)
EYE_WHITE = Material(["#ffd8cc"], emissive=True)
# The charge: the coils' glow, and the arcs it throws, a pale core in a
# darker halo, white at their hottest.
COIL_DIM = Material(["#1d2f5c"], emissive=True)
COIL = Material(["#4f8cf0", "#ffef9a"], emissive=True)
SPARK = Material(["#fff4b0"], emissive=True)
ARC = Material(["#fff0a0"], emissive=True)
ARC_HALO = Material(["#3f7dff"], emissive=True)
ARC_FAINT = Material(["#1f3a8a"], emissive=True)
FLASH = Material(["#9fd0ff", "#fff8d0"], emissive=True)
# The cold torch flame the concepts (a_ to f_) were drawn with.
FLAME = Material(["#2f7a55", "#8fdcaa", "#d8ffe6"], emissive=True)
FLAME_CORE = Material(["#e8fff0"], emissive=True)


def eye(hot: float):
    """The lens at a wind-up's `hot` (0 at rest, 1 on the frame it fires)."""
    if hot > 0.92:
        return EYE_WHITE
    if hot > 0.3:
        return EYE_HOT
    return EYE


def charge(t: float, start=0.5, peak=0.86, fade=0.06) -> float:
    """A wind-up through the loop: 0 until `start`, rising eased to 1 at
    `peak`, then dropping back over `fade`. Every concept idles with one, so
    the still and the GIF both show what it looks like before it strikes."""
    if t < start:
        return 0.0
    if t < peak:
        return smooth((t - start) / (peak - start))
    return max(0.0, 1.0 - (t - peak) / fade)


def recoil(t: float, at=0.86, kick=3.0) -> int:
    """How far a shot throws a gun back, in px: the full `kick` on the shot,
    then eased home with one pixel of overshoot before it settles."""
    u = t - at
    if u < 0:
        return 0
    if u < 0.03:
        return -round(kick)
    s = min(1.0, (u - 0.03) / 0.1)
    return round(-kick * (1 - smooth(s)) + 1.2 * math.sin(math.pi * s) * (s > 0.4))


def aim(t: float, start=0.5, peak=0.86, back=0.99) -> float:
    """The pose a wind-up takes: eased in with the charge, held through the
    shot and its recoil, then eased back out, so the body never snaps home
    on the frame the lights go out."""
    if t < start:
        return 0.0
    if t < peak:
        return smooth((t - start) / (peak - start))
    if t < peak + 0.04:
        return 1.0
    return 1.0 - smooth((t - peak - 0.04) / (back - peak - 0.04))
