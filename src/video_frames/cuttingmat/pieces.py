"""Pieces of paper: strips, cards, sheets, tags, houses and props.

Every function here returns something with `draw(canvas, x, y, rot, scale, lift)`, centred on
x, y, ready for `Stage.put`. Pieces are cached, so call these functions anywhere, also inside a
frame. Colours are the names below or any "#rrggbb".
"""
import math
import random
from functools import lru_cache

import skia

from .engine import (H, W, box, circle, clamp, color, fill, fit, grain, lerp, lines, paste,
                     picture, poly, resolution, rough, rounded, stroke, text, width)
from .icons import ICONS

MAT, MAT_LINE = "#1c5a4c", "#5fa892"
WHITE, INK, NAVY = "#f8f6f1", "#1b2433", "#24356b"
GOLD, RED = "#f6b32b", "#e2452c"        # gold: what we ask about. Red: string and warnings
SKY, PINK, LEAF, LILAC, KRAFT = "#8fcbea", "#f2a5b4", "#8ccb72", "#c3b2ec", "#d9b382"
GREY, GREEN, SHADE = "#c9d6d0", "#3f9a55", "#04140f"


class Piece:
    """One cut-out: a path with grain, a light edge and a shadow that grows when it is lifted.

    art(canvas) draws on the paper and is clipped to it.
    """

    def __init__(self, path, paper, art=None):
        self.path, self.paper, self.art = path, paper, art
        b, m = path.getBounds(), 40
        self.x, self.y = b.left() - m, b.top() - m
        self.w, self.h = b.width() + 2 * m, b.height() + 2 * m
        self.pictures = {}

    def _pictures(self, size):
        if size not in self.pictures:
            self.pictures[size] = (picture(self.w, self.h, self._shadow, size),
                                   picture(self.w, self.h, self._body, size))
        return self.pictures[size]

    def _shadow(self, c):
        c.translate(-self.x, -self.y)
        c.drawPath(self.path, fill(SHADE, .55, blur=7))

    def _body(self, c):
        c.translate(-self.x, -self.y)
        c.drawPath(self.path, fill(self.paper))
        c.clipPath(self.path, skia.ClipOp.kIntersect, True)
        if self.art:
            c.save()
            self.art(c)
            c.restore()
        grain(c, self.x, self.y, self.w, self.h)
        c.drawPath(self.path, stroke("#ffffff", 3, .45))

    def draw(self, c, x, y, rot=0.0, scale=1.0, lift=0.0, alpha=1.0):
        # The drop makes a piece a little larger for a moment; that needs no new picture.
        size = resolution(c, scale / (1 + .14 * lift))
        shadow, body = self._pictures(size)
        for img, dx, dy, a in ((shadow, 4 + 26 * lift, 6 + 40 * lift, 1 - .45 * lift),
                               (body, 0, 0, 1)):
            c.save()
            c.translate(x + dx, y + dy)
            c.rotate(rot)
            c.scale(scale, scale)
            paste(c, img, self.x, self.y, size, a * alpha)
            c.restore()


class Group:
    """Pieces glued together: [(piece, x, y, rot), ...], the lowest first."""

    def __init__(self, *parts):
        self.parts = parts

    def draw(self, c, x, y, rot=0.0, scale=1.0, lift=0.0, alpha=1.0):
        c.save()
        c.translate(x, y)
        c.rotate(rot)
        c.scale(scale, scale)
        for piece, dx, dy, r in self.parts:
            piece.draw(c, dx, dy, r, 1, lift, alpha)
        c.restore()


def seed_of(*things):
    """The same cut for the same piece, in every process."""
    return sum(ord(ch) * (i + 1) for i, ch in enumerate(repr(things))) % 9973


@lru_cache(None)
def slip(w, h, paper=WHITE, art=None, seed=0):
    """A rectangle of paper. Inside a frame, pass only an art function that stays the same
    object, or none, so that the piece is found in the cache."""
    return Piece(rough(box(-w / 2, -h / 2, w, h), 2.2, 40, seed), paper, art)


# -- text on paper ---------------------------------------------------------

@lru_cache(None)
def headline(s, size=54, paper=WHITE, ink=INK, pad=None):
    """A strip in the heavy headline font. Use capitals."""
    w = width(s, "head", size) + 2 * (pad or 16 + size * .2)
    return slip(w, size * 1.5, paper,
                lambda c: text(c, s, 0, size * .36, size, "head", ink, "center"), seed_of(s, size))


@lru_cache(None)
def label(s, size=38, paper=WHITE, ink=INK, pad=26):
    """A strip in the text font."""
    return slip(width(s, "bold", size) + 2 * pad, size * 1.75, paper,
                lambda c: text(c, s, 0, size * .35, size, "bold", ink, "center"), seed_of(s, size))


@lru_cache(None)
def caption(s):
    """What is being said, for the bottom of the frame."""
    size = fit(s, "medium", 40, 1640)
    return slip(width(s, "medium", size) + 70, 72, INK,
                lambda c: text(c, s, 0, 14, size, "medium", WHITE, "center"), seed_of(s))


@lru_cache(None)
def paragraph(s, w, size=44, paper=WHITE, ink=INK, font="bold", align="left"):
    """A slip with as many lines as the text needs."""
    rows, step = lines(s, font, size, w - 70), size * 1.35
    h = len(rows) * step + 50

    def art(c):
        x = -w / 2 + 35 if align == "left" else 0
        for i, row in enumerate(rows):
            text(c, row, x, -h / 2 + 25 + size + i * step, size, font, ink, align)
    return slip(w, h, paper, art, seed_of(s, w))


@lru_cache(None)
def card(title, sub="", paper=WHITE, icon=None, w=430, h=170, ink=INK, size=44, sub_size=31,
         icon_ink=NAVY):
    """A box with a title, a line below it and an icon (a name from icons.py)."""
    def art(c):
        left = -w / 2 + 28
        if icon:
            c.save()
            c.translate(left + 44, 0)
            c.scale(.95, .95)
            ICONS[icon](c, icon_ink)
            c.restore()
            left += 108
        room = w / 2 - 22 - left
        mid, big = left + room / 2, fit(title, "bold", size, room)
        text(c, title, mid, -6 if sub else big * .34, big, "bold", ink, "center")
        if sub:
            small = fit(sub, "medium", sub_size, room)
            text(c, sub, mid, sub_size * 1.3, small, "medium", ink, "center")
    return slip(w, h, paper, art, seed_of(title, sub, w))


@lru_cache(None)
def poster(title, sub="", paper=WHITE, icon=None, w=460, h=430, ink=INK, size=50, icon_ink=NAVY):
    """A tall card with a large icon on top."""
    def art(c):
        c.save()
        c.translate(0, -h / 2 + 125)
        c.scale(1.65, 1.65)
        ICONS[icon](c, icon_ink)
        c.restore()
        text(c, title, 0, h / 2 - (100 if sub else 70), fit(title, "bold", size, w - 50), "bold",
             ink, "center")
        if sub:
            text(c, sub, 0, h / 2 - 48, fit(sub, "medium", 34, w - 44), "medium", ink, "center")
    return slip(w, h, paper, art, seed_of(title, w, h))


@lru_cache(None)
def sheet(w, h, paper, title="", sub="", ink=INK, size=52):
    """A big sheet with its name along the top edge, for smaller pieces to lie on."""
    def art(c):
        text(c, title, -w / 2 + 40, -h / 2 + 64, size, "bold", ink)
        text(c, sub, w / 2 - 40, -h / 2 + 62, 36, "medium", ink, "right")
    return slip(w, h, paper, art, seed_of(title, w))


@lru_cache(None)
def window(title, w, h, paper=WHITE, bar=NAVY, font="bold", ruled=0):
    """A sheet with a title bar, for chats, code and logs. ruled: distance between lines."""
    def art(c):
        c.drawRect(skia.Rect(-w / 2, -h / 2, w / 2, -h / 2 + 84), fill(bar))
        text(c, title, -w / 2 + 40, -h / 2 + 57, 42, font, WHITE)
        for i, k in enumerate((RED, GOLD, LEAF)):
            c.drawCircle(w / 2 - 50 - i * 42, -h / 2 + 42, 12, fill(k))
        y = -h / 2 + 84 + ruled
        while ruled and y < h / 2:
            c.drawLine(-w / 2, y, w / 2, y, stroke("#9fb9d6", 2, .5))
            y += ruled
    return slip(w, h, paper, art, seed_of(title, w))


@lru_cache(None)
def tag(s, size=48, paper=WHITE, ink=INK, small=""):
    """A price tag, with an optional line above the number."""
    w = max(width(s, "head", size), width(small, "bold", 28)) + size * 1.5
    h = size * (2.5 if small else 1.55)
    cut = min(h * .4, 44)

    def art(c):
        c.drawCircle(-w / 2 + cut * .75, 0, 8, fill(MAT))
        text(c, small, cut * .4, -13, 28, "bold", ink, "center")
        text(c, s, cut * .4, size * (.8 if small else .36), size, "head", ink, "center")
    points = [(-w / 2 - 14, 0), (-w / 2 + cut, -h / 2), (w / 2, -h / 2), (w / 2, h / 2),
              (-w / 2 + cut, h / 2)]
    return Piece(rough(points, 1.4, 30, seed_of(s, small)), paper, art)


# -- shapes for pointing and dimming -----------------------------------------

@lru_cache(None)
def backing(w, h, paper=GOLD):
    """A slightly larger sheet to slide under a piece of w by h, as a highlight."""
    return slip(w + 34, h + 34, paper, None, seed_of(w, h))


@lru_cache(None)
def vellum(w, h):
    """Tracing paper, to lay over what is no longer the point. Put it with alpha=.62."""
    return slip(w, h, "#b9d3c9", None, seed_of(w, h))


@lru_cache(None)
def dot(paper=SKY, r=19):
    return Piece(rough(circle(r, 16), .8, 60, r), paper)


@lru_cache(None)
def badge(icon, paper=RED, r=58, ink=WHITE):
    """A round sticker with an icon."""
    def art(c):
        c.scale(r / 75, r / 75)
        ICONS[icon](c, ink)
    return Piece(rough(circle(r), 1.2, 60, r), paper, art)


@lru_cache(None)
def pixels(rows, size=64, numbers=True, dark=9):
    """A picture made of squares, from a tuple of tuples of numbers. dark is the darkest."""
    w, h = len(rows[0]) * size, len(rows) * size

    def art(c):
        for j, row in enumerate(rows):
            for i, v in enumerate(row):
                x, y, p = -w / 2 + i * size, -h / 2 + j * size, clamp(v / dark)
                shade = [round(lerp(int(WHITE[k:k + 2], 16), int(NAVY[k:k + 2], 16), p))
                         for k in (1, 3, 5)]
                c.drawRect(skia.Rect(x, y, x + size, y + size),
                           fill("#" + "".join(f"{v:02x}" for v in shade)))
                c.drawRect(skia.Rect(x, y, x + size, y + size), stroke("#ffffff", 2, .35))
                if numbers:
                    text(c, str(v), x + size / 2, y + size * .66, size * .46, "bold",
                         WHITE if p > .45 else INK, "center")
    return slip(w + 28, h + 28, WHITE, art, seed_of(rows))


# -- houses ------------------------------------------------------------------

@lru_cache(None)
def house(wall=GOLD, roof=RED, seed=11):
    """Glued together from separate cut-outs. Its ground is 30 px below y."""
    def panes(c):
        c.drawLine(0, -21, 0, 21, stroke(WHITE, 4))
        c.drawLine(-21, 0, 21, 0, stroke(WHITE, 4))

    def cut(points, amount, i, paper, art=None):
        return Piece(rough(points, amount, 26, seed + i), paper, art)
    pane = cut(box(-19, -19, 38, 38), 1, 3, "#cfe8f4", panes)
    return Group(
        (cut(box(50, -206, 28, 70), 1.2, 4, wall), 0, 0, 0),
        (cut(box(-90, -120, 180, 150), 1.6, 0, wall), 0, 0, 0),
        (cut([(-118, -112), (0, -205), (118, -112)], 1.8, 1, roof), 0, 0, 0),
        (cut(box(-20, -42, 40, 72), 1.2, 2, NAVY,
             lambda c: c.drawCircle(11, -6, 4, fill(GOLD))), 0, 0, 0),
        (pane, -54, -72, 0), (pane, 54, -72, 0))


@lru_cache(None)
def tree():
    crown = [(x * (1 + .08 * (i % 2)), y - 110) for i, (x, y) in enumerate(circle(62, 12))]
    crown = [(x, -110 + (y + 110) * 1.25) for x, y in crown]
    return Group((Piece(rough(box(-9, -60, 18, 86), 1, 30, 3), "#8a5a3a"), 0, 0, 0),
                 (Piece(rough(crown, 2, 60, 8), LEAF,
                        lambda c: c.drawLine(0, -130, 0, 0, stroke("#5b8f4d", 7))), 0, 0, 0))


@lru_cache(None)
def fence(n=5):
    points, x = [], -n * 26
    for _ in range(n):
        points += [(x, 0), (x, -58), (x + 17, -76), (x + 34, -58), (x + 34, -30), (x + 52, -30)]
        x += 52
    return Piece(poly(points[:-1] + [(x - 18, 0)]), WHITE)


# -- a cat, whole or as the squares it is made of ------------------------------

def _cat(c):
    fur, dark = "#e08a3c", "#b8642a"
    c.drawRect(skia.Rect(-160, -115, 160, 115), fill("#8fcbea"))
    c.drawRect(skia.Rect(-160, 62, 160, 115), fill("#7a9f5a"))
    c.drawOval(skia.Rect(-80, 30, 80, 160), fill(fur))
    for s in (-1, 1):
        c.drawPath(poly([(s * 66, -22), (s * 60, -92), (s * 14, -54)]), fill(fur))
        c.drawPath(poly([(s * 54, -40), (s * 52, -72), (s * 30, -54)]), fill(PINK))
    c.drawOval(skia.Rect(-72, -66, 72, 58), fill(fur))
    for x in (-18, 0, 18):
        c.drawLine(x, -62, x * .8, -40, stroke(dark, 7))
    for s in (-1, 1):
        c.drawOval(skia.Rect(s * 28 - 13, -22, s * 28 + 13, 8), fill("#f7f5d0"))
        c.drawOval(skia.Rect(s * 28 - 5, -20, s * 28 + 5, 6), fill(INK))
        for dy in (-6, 6):
            c.drawLine(s * 22, 24 + dy * .4, s * 84, 18 + dy * 2, stroke(WHITE, 3))
    c.drawPath(poly([(-9, 14), (9, 14), (0, 25)]), fill("#c2485a"))


@lru_cache(None)
def cat_photo(columns=0, scale=1.0, light=0.0):
    """A print of a cat, 348x258. columns: show it as that many squares. light: 0 to 1, a lamp."""
    w, h = 320 * scale, 230 * scale

    def art(c):
        area = skia.Rect(-w / 2, -h / 2, w / 2, h / 2)
        if columns:
            rows = round(columns * 230 / 320)
            s = skia.Surface(columns, rows)
            k = s.getCanvas()
            k.scale(columns / 320, rows / 230)
            k.translate(160, 115)
            _cat(k)
            c.drawImageRect(s.makeImageSnapshot(), area,
                            skia.SamplingOptions(skia.FilterMode.kNearest))
            for i in range(1, columns):
                x = -w / 2 + i * w / columns
                c.drawLine(x, -h / 2, x, h / 2, stroke("#ffffff", 1.5, .35))
            for j in range(1, rows):
                y = -h / 2 + j * h / rows
                c.drawLine(-w / 2, y, w / 2, y, stroke("#ffffff", 1.5, .35))
        else:
            c.save()
            c.clipRect(area)
            c.scale(scale, scale)
            _cat(c)
            c.restore()
        if light:
            c.drawRect(area, fill("#fff3c4", light))
    return slip(w + 28, h + 28, WHITE, art, seed_of(columns, scale))


# -- props -------------------------------------------------------------------

PROPS = {}


def _prop(f):
    PROPS[f.__name__.strip("_")] = f
    return f


@lru_cache(None)
def prop(name):
    """A small thing on the table; the names are in PROPS."""
    if name not in PROPS:
        raise ValueError(f"no prop named {name!r}. Available: {', '.join(sorted(PROPS))}")
    return PROPS[name]()


def _writing(c, x0, x1, y, n, gap=22, ink="#9fb0c4"):
    for i in range(n):
        c.drawLine(x0, y + i * gap, x1 - (40 if i == n - 1 else 0), y + i * gap, stroke(ink, 7))


@_prop
def report():
    def art(c):
        text(c, "Report", 0, -70, 34, "bold", INK, "center")
        _writing(c, -62, 62, -40, 4)
        for i, h in enumerate((22, 34, 48)):
            c.drawRect(skia.Rect(-58 + i * 42, 104 - h, -30 + i * 42, 104), fill(RED))
    return slip(180, 236, WHITE, art, 201)


@_prop
def email():
    def art(c):
        c.drawPath(poly([(-118, -74), (0, 22), (118, -74)], False), stroke("#c58d9a", 7))
        c.drawCircle(76, -34, 17, fill(RED))
    return slip(236, 150, PINK, art, 202)


@_prop
def calendar():
    def art(c):
        c.drawRect(skia.Rect(-110, -110, 110, -52), fill(RED))
        text(c, "My week", 0, -68, 34, "bold", WHITE, "center")
        for i in range(5):
            for j in range(3):
                x, y = -88 + i * 37, -34 + j * 42
                c.drawRect(skia.Rect(x, y, x + 26, y + 26),
                           fill(GOLD if (i + 2 * j) % 4 == 1 else "#cbd6e2"))
    return slip(212, 208, WHITE, art, 203)


@_prop
def calculator():
    def art(c):
        c.drawRect(skia.Rect(-58, -88, 58, -44), fill("#cfe8f4"))
        text(c, "42", 50, -52, 36, "mono", INK, "right")
        for i in range(3):
            for j in range(4):
                x, y = -58 + i * 42, -28 + j * 31
                c.drawRect(skia.Rect(x, y, x + 32, y + 22), fill(GOLD if i == 2 else WHITE))
    return slip(150, 216, NAVY, art, 204)


@_prop
def tax_form():
    def art(c):
        text(c, "Tax form", 0, -70, 32, "bold", INK, "center")
        for i in range(4):
            c.drawRect(skia.Rect(-66, -44 + i * 36, -44, -22 + i * 36), stroke(INK, 4))
            c.drawLine(-28, -33 + i * 36, 62, -33 + i * 36, stroke("#9fb0c4", 7))
    return slip(176, 226, WHITE, art, 205)


@_prop
def cook_hat():
    points = [(-70, 66), (-70, 8), (-104, -22), (-92, -72), (-44, -80), (0, -108), (44, -80),
              (92, -72), (104, -22), (70, 8), (70, 66)]

    def art(c):
        c.drawLine(-70, 34, 70, 34, stroke("#b9c5cf", 5))
        for x in (-30, 0, 30):
            c.drawLine(x, -44, x, 18, stroke("#d3dbe2", 5))
    return Piece(rough(points, 2, 60, 4), WHITE, art)


@_prop
def pawn():
    side = [(34, 52), (34, 34), (14, 22), (9, -10), (22, -14), (16, -26), (24, -46), (0, -66)]
    return Piece(rough([(-x, y) for x, y in side] + side[-2::-1], .8, 60, 6), WHITE)


@_prop
def face_unlock():
    def art(c):
        c.drawRRect(rounded(-37, -66, 74, 124, 6), fill(SKY))
        c.drawCircle(0, -6, 27, fill(GOLD))
        for x in (-10, 10):
            c.drawCircle(x, -13, 4, fill(INK))
        c.drawArc(skia.Rect(-14, -16, 14, 12), 20, 140, False, stroke(INK, 4))
    return slip(92, 158, INK, art, 207)


@_prop
def chat_phone():
    def art(c):
        c.drawRect(skia.Rect(-66, -118, 66, 106), fill("#eef3f6"))
        for x, y, w, k in ((-50, -96, 76, SKY), (-24, -46, 76, GOLD), (-50, 4, 92, SKY)):
            c.drawRRect(rounded(x, y, w, 36, 14), fill(k))
    return slip(156, 270, INK, art, 208)


@_prop
def wrench():
    def art(c):
        c.drawLine(-28, 28, 16, -16, stroke(NAVY, 20))
        c.drawCircle(22, -22, 19, stroke(NAVY, 14))
        c.drawPath(poly([(22, -22), (52, -30), (30, -52)]), fill(WHITE))
    return slip(130, 130, WHITE, art, 209)


@_prop
def list_():
    def art(c):
        for i in range(4):
            c.drawCircle(-46, -34 + i * 22, 6, fill(INK))
        _writing(c, -26, 46, -34, 4)
    return slip(130, 130, WHITE, art, 210)


@_prop
def loop():
    return slip(130, 130, WHITE, lambda c: ICONS["loop"](c, NAVY), 211)


@_prop
def blank():
    return slip(230, 96, WHITE, lambda c: _writing(c, -88, 88, -14, 2, 28), 212)


@_prop
def passage():
    def art(c):
        _writing(c, -76, 76, -34, 3, 28)
    return slip(200, 130, WHITE, art, 213)


@_prop
def genius():
    """A thinker at a desk, seen from the front."""
    def face(c):
        for x in (-20, 20):
            c.drawCircle(x, -4, 15, stroke(INK, 5))
            c.drawCircle(x, -4, 4, fill(INK))
        c.drawLine(-5, -4, 5, -4, stroke(INK, 5))
        c.drawArc(skia.Rect(-18, 4, 18, 32), 25, 130, False, stroke(INK, 5))
    hair = [(-62, -8), (-70, -52), (-34, -84), (6, -90), (48, -76), (70, -40), (60, -4)]
    body = [(-104, 170), (-84, 72), (-34, 48), (34, 48), (84, 72), (104, 170)]
    return Group((Piece(rough(body, 1.6, 40, 21), NAVY), 0, 0, 0),
                 (Piece(rough(hair, 2, 24, 22), "#6b4a35"), 0, 0, 0),
                 (Piece(rough(circle(54), 1, 60, 23), "#f1c7a0", face), 0, 0, 0),
                 (slip(330, 34, KRAFT, None, 24), 0, 176, 0))


@_prop
def library():
    def art(c):
        for row, y in enumerate((-70, 38)):
            x = -118
            for i in range(9):
                w, h = 22 + (i * 7 + row * 5) % 9, 70 + (i * 13 + row * 11) % 24
                k = (RED, SKY, GOLD, LEAF, PINK, NAVY, LILAC)[(i * 3 + row) % 7]
                if x + w < 122:
                    c.drawRect(skia.Rect(x, y + 48 - h, x + w, y + 48), fill(k))
                x += w + 3
            c.drawRect(skia.Rect(-130, y + 48, 130, y + 60), fill("#8a5a3a"))
    return slip(270, 250, KRAFT, art, 214)


@_prop
def notebook():
    def art(c):
        c.drawRect(skia.Rect(-100, -125, -62, 125), fill(NAVY))
        for i in range(6):
            c.drawCircle(-81, -98 + i * 39, 8, fill(WHITE))
        _writing(c, -34, 76, -76, 6, 32)
    return slip(200, 250, WHITE, art, 215)


@_prop
def telephone():
    body = [(-108, 100), (-84, -6), (-44, -34), (44, -34), (84, -6), (108, 100)]
    receiver = [(-128, -36), (-122, -84), (-70, -104), (70, -104), (122, -84), (128, -36),
                (76, -30), (68, -62), (-68, -62), (-76, -30)]

    def dial(c):
        c.drawCircle(0, 34, 46, fill(WHITE))
        for x, y in circle(31, 9):
            c.drawCircle(x, 34 + y, 7, fill(INK))
    return Group((Piece(rough(body, 1.6, 40, 25), RED, dial), 0, 0, 0),
                 (Piece(rough(receiver, 1.6, 40, 26), RED), 0, 0, -3))


@_prop
def toaster():
    def art(c):
        c.drawCircle(76, 26, 15, fill(NAVY))
        c.drawLine(-94, 26, 40, 26, stroke("#8f9fb0", 6))
    return Group((slip(92, 110, KRAFT, None, 27), -36, -72, -5),
                 (slip(92, 110, KRAFT, None, 28), 42, -64, 4),
                 (slip(250, 160, "#c4d0da", art, 29), 0, 26, 0))


@_prop
def robot():
    def head(c):
        for x in (-28, 28):
            c.drawCircle(x, -6, 14, fill(INK))
            c.drawCircle(x + 4, -10, 4, fill(WHITE))
        c.drawLine(-24, 32, 24, 32, stroke(INK, 7))
    return Group((slip(14, 60, INK, None, 30), 0, -84, 0), (dot(RED, 15), 0, -114, 0),
                 (slip(160, 130, SKY, head, 31), 0, 0, 0))


@_prop
def rain():
    points = [(-96, 26), (-104, -12), (-72, -34), (-48, -72), (4, -80), (40, -52), (82, -48),
              (104, -10), (92, 26)]
    drop = Piece(rough([(0, -18), (11, 8), (0, 19), (-11, 8)], .5, 30, 33), SKY)
    return Group((Piece(rough(points, 2, 40, 32), WHITE), 0, 0, 0),
                 *((drop, x, y, 8) for x, y in ((-60, 62), (-10, 80), (42, 60), (76, 84))))


@_prop
def car():
    def windows(c):
        for x in (-46, 14):
            c.drawRect(skia.Rect(x, -52, x + 46, -14), fill("#cfe8f4"))
    points = [(-130, 40), (-130, -4), (-74, -12), (-54, -66), (62, -66), (92, -8), (130, 0),
              (130, 40)]
    wheel = Group((dot(INK, 30), 0, 0, 0), (dot(WHITE, 12), 0, 0, 0))
    return Group((Piece(rough(points, 1.6, 40, 34), RED, windows), 0, 0, 0),
                 (wheel, -72, 40, 0), (wheel, 72, 40, 0))


@_prop
def lamp():
    shade = [(-34, -70), (34, -70), (74, 8), (-74, 8)]
    return Group((slip(14, 130, NAVY, None, 35), 0, 60, 0),
                 (slip(110, 22, NAVY, None, 36), 0, 126, 0),
                 (Piece(rough(shade, 1.4, 40, 37), GOLD), 0, 0, 0))


def _bound(rows, below, paper, spine, seed):
    def art(c):
        c.drawRect(skia.Rect(-92, -130, -70, 130), fill(spine))
        for i, row in enumerate(rows):
            text(c, row, 12, -40 + 34 * i, 26, "head", WHITE, "center")
        text(c, below, 12, 88, 28, "medium", WHITE, "center")
    return slip(184, 260, paper, art, seed)


@_prop
def book():
    return _bound(("THE GLASS", "ORCHARD"), "Ada Finn", RED, "#7f2417", 216)


@_prop
def handbook():
    return _bound(("COMPANY", "HAND-", "BOOK"), "", NAVY, "#141d38", 217)


# -- props: a message on its way to a machine -----------------------------------

@_prop
def parcel():
    """A closed parcel. `parcel_open` is the same one with its flaps up."""
    def art(c):
        c.drawRect(skia.Rect(-24, -90, 24, 90), fill("#ecd3a8"))
        c.drawRect(skia.Rect(52, 28, 118, 68), fill(WHITE))
        _writing(c, 62, 108, 42, 2, 14)
    return slip(270, 180, KRAFT, art, 218)


@_prop
def parcel_open():
    def art(c):
        c.drawRect(skia.Rect(-135, -90, 135, -66), fill("#8a6238"))
        c.drawRect(skia.Rect(52, 28, 118, 68), fill(WHITE))
        _writing(c, 62, 108, 42, 2, 14)
    flap = [(-135, -88), (-6, -88), (-46, -142), (-178, -138)]
    return Group((Piece(rough(flap, 1.6, 40, 41), "#c79b66"), 0, 0, 0),
                 (Piece(rough([(-x, y) for x, y in flap], 1.6, 40, 42), "#c79b66"), 0, 0, 0),
                 (slip(270, 180, KRAFT, art, 218), 0, 0, 0))


def _racks(c, x0, n, y0, y1, w=66, gap=14):
    """Dark cabinets with rows of small lights."""
    for i in range(n):
        x = x0 + i * (w + gap)
        c.drawRect(skia.Rect(x, y0, x + w, y1), fill(INK))
        for j in range(int((y1 - y0 - 10) / 20)):
            y = y0 + 9 + j * 20
            c.drawRect(skia.Rect(x + 7, y, x + w - 7, y + 12), fill("#3a4a66"))
            c.drawCircle(x + w - 15, y + 6, 3.5, fill((LEAF, GOLD, LEAF, SKY)[(i * 3 + j) % 4]))


@_prop
def data_centre():
    """A long building without windows. `data_centre_open` shows the racks inside."""
    def art(c):
        for x in range(-240, 260, 40):
            c.drawLine(x, -90, x, 110, stroke("#aebbc4", 3, .7))
        c.drawRect(skia.Rect(-34, 26, 34, 110), fill(NAVY))
        c.drawRect(skia.Rect(-250, -90, 250, -66), fill(NAVY))
    return Group(*_roof(), (slip(500, 220, "#d5dde2", art, 219), 0, 0, 0))


@_prop
def data_centre_open():
    def art(c):
        c.drawRect(skia.Rect(-250, -110, 250, 110), fill("#93a3b3"))
        c.drawRect(skia.Rect(-250, 92, 250, 110), fill("#66778a"))
        _racks(c, -232, 6, -70, 92)
        c.drawRect(skia.Rect(-250, -110, 250, -86), fill(NAVY))
    return Group(*_roof(), (slip(500, 220, "#d5dde2", art, 220), 0, 0, 0))


def _roof():
    return tuple((slip(84, 40, "#aebbc4", None, 221 + i), x, -124, 0)
                 for i, x in enumerate((-160, -50, 60)))


@_prop
def rack():
    def art(c):
        for j in range(8):
            y = -166 + j * 42
            c.drawRect(skia.Rect(-82, y, 82, y + 32), fill("#3a4a66"))
            for i in range(5):
                c.drawLine(-68 + i * 14, y + 9, -68 + i * 14, y + 23, stroke("#7f90aa", 5))
            for i, k in enumerate((LEAF, (GOLD, SKY)[j % 2])):
                c.drawCircle(44 + i * 20, y + 16, 6, fill(k))
    return slip(200, 360, INK, art, 224)


@_prop
def chip():
    """A processor with its pins."""
    pins = tuple((slip(14, 250, "#c9b26a", None, 225), x, 0, 0) for x in range(-72, 73, 36))
    more = tuple((slip(250, 14, "#c9b26a", None, 226), 0, y, 0) for y in range(-72, 73, 36))

    def art(c):
        c.drawRect(skia.Rect(-66, -66, 66, 66), stroke(LEAF, 5, .8))
        text(c, "GPU", 0, 18, 50, "head", WHITE, "center")
    return Group(*pins, *more, (slip(204, 204, "#23483d", art, 227), 0, 0, 0))


@_prop
def drawer():
    """An open drawer with nothing in it."""
    def cabinet(c):
        c.drawRect(skia.Rect(-150, -40, 150, 66), fill("#4b2f1d"))

    def front(c):
        c.drawRect(skia.Rect(-34, -8, 34, 8), fill(GOLD))
    return Group((slip(360, 210, "#8a5a3a", cabinet, 228), 0, -30, 0),
                 (slip(330, 92, "#a8734a", front, 229), 0, 92, 0))


@_prop
def birthday_card():
    def art(c):
        c.drawRect(skia.Rect(-58, 14, 58, 66), fill(WHITE))
        c.drawRect(skia.Rect(-58, 14, 58, 30), fill(RED))
        for x in (-32, 0, 32):
            c.drawLine(x, 12, x, -12, stroke(NAVY, 8))
            c.drawOval(skia.Rect(x - 7, -36, x + 7, -14), fill(GOLD))
        text(c, "For Mum", 0, -62, 34, "head", INK, "center")
    return slip(210, 250, PINK, art, 230)


@_prop
def key():
    points = [(-6, -13), (104, -13), (104, 34), (82, 34), (82, 13), (62, 13), (62, 28), (42, 28),
              (42, 13), (-6, 13)]

    def hole(c):
        c.drawCircle(-52, 0, 20, fill(MAT))
    return Group((Piece(rough(points, .8, 40, 43), GOLD), 0, 0, 0),
                 (Piece(rough([(x - 44, y) for x, y in circle(50)], 1, 60, 44), GOLD, hole), 0, 0, 0))


@_prop
def dice():
    def dots(places):
        return lambda c: [c.drawCircle(x * 30, y * 30, 11, fill(INK)) for x, y in places] and None
    five = [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)]
    return Group((slip(124, 124, WHITE, dots(five), 231), -58, 10, -9),
                 (slip(124, 124, SKY, dots([(-1, -1), (0, 0), (1, 1)]), 232), 76, -6, 12))


@_prop
def television():
    def art(c):
        c.drawRect(skia.Rect(-112, -66, 112, 58), fill(SKY))
        c.drawRect(skia.Rect(-112, 22, 112, 58), fill(LEAF))
        c.drawCircle(60, -28, 20, fill(GOLD))
    return Group((slip(120, 26, NAVY, None, 233), 0, 100, 0), (slip(20, 40, NAVY, None, 234), 0, 84, 0),
                 (slip(256, 160, INK, art, 235), 0, 0, 0))


@_prop
def drop():
    points = [(0, -78), (22, -40), (46, 4), (50, 34), (34, 62), (0, 74), (-34, 62), (-50, 34),
              (-46, 4), (-22, -40)]
    return Piece(rough(points, 1, 40, 45), SKY,
                 lambda c: c.drawLine(-24, 22, -16, 44, stroke(WHITE, 9, .8)))


@_prop
def shoe_shop():
    """A small shop front with a striped awning."""
    def art(c):
        c.drawRect(skia.Rect(-106, -14, 34, 74), fill("#cfe8f4"))
        c.drawRect(skia.Rect(52, -14, 108, 100), fill(NAVY))
        shoe = [(-80, 58), (-80, 14), (-58, 14), (-44, 32), (-8, 40), (4, 58)]
        c.drawPath(poly(shoe), fill(RED))
    awning = [(-140, 0), (-122, -58), (122, -58), (140, 0)]

    def stripes(c):
        for i in range(-3, 4, 2):
            c.drawRect(skia.Rect(i * 40 - 20, -60, i * 40 + 20, 4), fill(WHITE))
    return Group((slip(250, 210, "#efd9b4", art, 236), 0, 0, 0),
                 (Piece(rough(awning, 1.2, 40, 46), RED, stripes), 0, -24, 0),
                 (label("SHOES", 36, NAVY, WHITE), 0, -108, -1))


@lru_cache(None)
def receipt(w, h, title, paper=WHITE):
    """A slip torn off along its lower edge, for an order or a bill. Lay its rows on top."""
    n = max(4, round(w / 34))
    teeth = [(w / 2 - w * i / n, h / 2 - (0 if i % 2 else 16)) for i in range(n + 1)]
    points = [(-w / 2, -h / 2), (w / 2, -h / 2), *teeth]

    def art(c):
        text(c, title, 0, -h / 2 + 66, fit(title, "bold", 46, w - 60), "bold", INK, "center")
        c.drawLine(-w / 2 + 36, -h / 2 + 94, w / 2 - 36, -h / 2 + 94, stroke(INK, 4, dash=(14, 11)))
    return Piece(rough(points, .8, 60, seed_of(title, w)), paper, art)


# -- the mat -------------------------------------------------------------------

@lru_cache(None)
def _mat(size):
    def paint(c):
        c.clear(color(MAT))
        for i in range(41):
            x = 30 + i * 50
            c.drawLine(x, 0, x, H, stroke(MAT_LINE, 3 if i % 4 == 0 else 1.3,
                                          .75 if i % 4 == 0 else .5))
        for i in range(-4, 22):
            y = 820 - i * 54.1667
            c.drawLine(0, y, W, y, stroke(MAT_LINE, 3 if i % 4 == 0 else 1.3,
                                          .75 if i % 4 == 0 else .5))
        r = random.Random(4)
        for _ in range(26):     # old knife marks
            x, y, a = r.uniform(0, W), r.uniform(0, H), r.uniform(-.7, .7)
            n = r.uniform(60, 260)
            c.drawLine(x, y, x + n * math.cos(a), y + n * math.sin(a), stroke("#0f4034", 1.6, .55))
        grain(c, 0, 0, W, H, .10, .06, 9)
        c.drawRect(skia.Rect(0, 0, W, H), skia.Paint(Shader=skia.GradientShader.MakeRadial(
            skia.Point(W * .42, H * .4), 1250, [color("#ffffff", .10), color("#000000", .30)])))
    return picture(W, H, paint, size)


def mat(c):
    """The green table that everything lies on."""
    size = resolution(c)
    paste(c, _mat(size), 0, 0, size)
