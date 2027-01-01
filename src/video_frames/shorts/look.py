"""Colours, fonts and the safe area of the shorts look.

Everything is placed on an upright page of 1080 by 1920 pixels, whatever the size of the video.
"""
from pathlib import Path

import numpy as np
import skia
from PIL import Image

from ..cuttingmat import engine
from ..cuttingmat.engine import clamp, color, fill, lerp, rounded, seg, settle, stroke

W, H = 1080, 1920
# YouTube puts its title, buttons and progress bar below and to the right of this.
LEFT, TOP, RIGHT, BOTTOM = 64, 170, 960, 1440
ROOM = RIGHT - LEFT

PAGE, GLOW, PANEL, EDGE = "#0b0d13", "#1d2747", "#141822", "#2b3245"
WHITE, MUTED, SLATE = "#f3f5f9", "#98a1b6", "#56658f"
GREEN = "#7ee2b8"       # the answer
AMBER = "#f0a35e"       # the problem, or what loses
BLUE = "#8ab4ff"        # code only

HEAD, BOLD, BODY, CODE = "short-head", "short-bold", "short-body", "short-code"
_shared = Path(engine.__file__).parents[1] / "shared" / "fonts"
engine.FONTS.update({HEAD: _shared / "InterDisplay-Bold.ttf", BOLD: _shared / "Inter-SemiBold.ttf",
                     BODY: _shared / "Inter-Regular.ttf",
                     CODE: Path(__file__).parent / "fonts" / "JetBrainsMono-Medium.ttf"})


def mix(a, b, p):
    """The colour between a and b."""
    a, b = ([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (a, b))
    return "#" + "".join(f"{round(lerp(x, y, clamp(p))):02x}" for x, y in zip(a, b))


def enter(t, at, seconds=.35):
    """0 before something appears, 1 once it is there. What starts at 0 is there on frame one."""
    if at is None or t < at:
        return 0.0
    return 1.0 if at <= 0 else settle(seg(t, at, at + seconds))


def words(c, s, x, y, size, font, ink, align="left", a=1.0):
    """Like the engine's text, and see-through while a is below 1. y is the baseline."""
    if a < .02 or not s:
        return
    if align != "left":
        x -= engine.width(s, font, size) / (2 if align == "center" else 1)
    c.drawString(s, x, y, engine._font(font, size), fill(ink, a))


def panel(c, x, y, w, h, paper=PANEL, edge=EDGE, r=20, a=1.0, line=2):
    shape = rounded(x, y, w, h, r)
    c.drawRRect(shape, fill(paper, a))
    c.drawRRect(shape, stroke(edge, line, a))


def page(c):
    """The dark page, with a soft light behind the title."""
    c.clear(color(PAGE))
    c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Dither=True, Shader=skia.GradientShader.MakeRadial(
        skia.Point(260, 300), 1150, [color(GLOW), color(GLOW, 0)])))


def render(draw, scale=1):
    surface = skia.Surface(W * scale, H * scale)
    c = surface.getCanvas()
    c.scale(scale, scale)
    draw(c)
    px = surface.toarray(colorType=skia.kRGBA_8888_ColorType)
    return Image.fromarray(np.ascontiguousarray(px[..., :3]))
