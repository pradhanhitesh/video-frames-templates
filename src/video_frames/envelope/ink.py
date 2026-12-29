"""Colours, outlines and lettering of the envelope look.

Everything is placed on a sheet of 1600 by 900 units, whatever the size of the video.
"""
import re
from pathlib import Path

import skia

from ..cuttingmat import engine
from ..cuttingmat.engine import fill, fit, lines, stroke, text, width

W, H = 1600, 900
INK, RED, GREY, WHITE = "#1B2A5B", "#D8392B", "#C3CBD6", "#FFFFFF"
PAGE, SHADE, NIGHT = "#E6EDF3", "#D3DEE8", "#111B3F"
YELLOW, BLUE, PINK, GREEN, SKIN = "#F6C544", "#8FB3D9", "#F3B3AA", "#7FB08A", "#EBC9A6"
LINE = 6            # width of an outline

HAND = "hand"       # the one font of this look
engine.FONTS.setdefault(HAND, Path(__file__).parent / "fonts" / "Kalam-Bold.ttf")


def path(d):
    """A path from SVG's absolute commands M, L, H, V, Q, C and Z."""
    p, x, y = skia.Path(), 0.0, 0.0
    for name, rest in re.findall(r"([MLHVQCZ])([^MLHVQCZ]*)", d):
        n = [float(v) for v in re.findall(r"-?[\d.]+", rest)]
        if name == "Z":
            p.close()
            continue
        size = {"M": 2, "L": 2, "H": 1, "V": 1, "Q": 4, "C": 6}[name]
        for i in range(0, len(n), size):
            a = n[i:i + size]
            if name == "H":
                a = [a[0], y]
            elif name == "V":
                a = [x, a[0]]
            {2: p.moveTo if name == "M" and i == 0 else p.lineTo, 4: p.quadTo,
             6: p.cubicTo}[len(a)](*a)
            x, y = a[-2:]
    return p


def shape(c, d, paper=None, ink=INK, w=LINE, trim=None, dash=None):
    """A path, filled and outlined. trim: draw only this share of the outline."""
    p = path(d) if isinstance(d, str) else d
    if paper:
        c.drawPath(p, fill(paper))
    if ink and w:
        c.drawPath(p, stroke(ink, w, trim=trim, dash=dash))


def rect(c, x, y, w, h, paper=WHITE, r=8, ink=INK, line=LINE):
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect(x, y, x + w, y + h), r, r))
    shape(c, p, paper, ink, line)


def circle(c, x, y, r, paper=WHITE, ink=INK, w=LINE):
    if paper:
        c.drawCircle(x, y, r, fill(paper))
    if ink and w:
        c.drawCircle(x, y, r, stroke(ink, w))


def words(c, s, x, y, size=44, ink=INK, align="center"):
    """Lettering; y is the baseline."""
    text(c, s, x, y, size, HAND, ink, align)


def wide(s, size):
    return width(s, HAND, size)


def fitted(s, size, room, smallest=24):
    return fit(s, HAND, size, room, smallest)


def broken(s, size, room):
    return lines(s, HAND, size, room)
