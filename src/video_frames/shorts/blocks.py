"""The 3D half of the look: blocks on a floor, seen from a corner.

    with Blocks.fit(S, 5, 2, y=900) as b:
        b.floor(5, 2)
        b.block(0, 0, label="?")                        # column 0, row 0
        b.stack(3, 1, 7, AMBER, at=4.0)                 # a queue of seven
        b.move([(-1, 0, 0), (3, 1, 7)], start=6, seconds=.8)

`fit` makes the floor as wide as the safe area; y is its highest point. `Blocks(S, x, y, size)`
places the back corner of the first block by hand. Columns run down to the right, rows
down to the left. Blocks are drawn from back to front, in whatever order they are added.
"""
import math

import skia

from ..cuttingmat.engine import clamp, fill, lerp, poly, seg, settle, slide, stroke, width
from .look import (BOLD, EDGE, GREEN, HEAD, LEFT, PAGE, ROOM, SLATE, WHITE, enter, mix, words)

COS, SIN = math.cos(math.pi / 6), .5
LAYER = .2              # height of one block of a stack
DARK = "#10131c"        # writing on a coloured block


class Blocks:
    def __init__(self, S, x, y, size, gap=.5):
        """size: edge of a block in pixels. gap: space between blocks, in blocks."""
        self.S, self.c, self.t = S, S.c, S.t
        self.x, self.y, self.size, self.pitch = x, y, size, 1 + gap
        self._queue = []

    @classmethod
    def fit(cls, S, columns, rows, y, size=150, gap=.5, margin=.35):
        """As large as the safe area allows, up to `size`, and in its middle."""
        far, near = (n * (1 + gap) - gap + 2 * margin for n in (columns, rows))
        size = min(size, ROOM / ((far + near) * COS))
        left = LEFT + (ROOM - (far + near) * COS * size) / 2
        return cls(S, left + near * COS * size, y + margin * size, size, gap)

    def __enter__(self):
        return self

    def __exit__(self, failed, *_):
        if not failed:
            for _, draw in sorted(self._queue, key=lambda item: item[0]):
                draw()

    def point(self, x, y, z=0.0):
        """Where a place in the world is on the page, in blocks."""
        s = self.size
        return self.x + (x - y) * COS * s, self.y + (x + y) * SIN * s - z * s

    def floor(self, columns, rows, at=0.0, gone=None, margin=.35):
        a = self.S.shown(at, gone)
        m, gap = margin, self.pitch - 1
        far, near = columns * self.pitch - gap, rows * self.pitch - gap
        shape = poly([self.point(-m, -m), self.point(far + m, -m), self.point(far + m, near + m),
                      self.point(-m, near + m)])
        self._add(-math.inf, lambda: (self.c.drawPath(shape, fill(WHITE, .04 * a)),
                                      self.c.drawPath(shape, stroke(EDGE, 2, a))))

    def block(self, column, row, paper=SLATE, label="", side="", h=1.0, at=0.0, gone=None, lit=None,
              lift=0.0, alpha=1.0):
        """A block that grows out of the floor. label: on its top. side: on its front.

        lit: (colour, time) gives it another colour from then on. gone: when it is knocked out; it
        sinks back into the floor.
        """
        up = enter(self.t, at, .45)
        if gone is not None:
            up *= 1 - slide(seg(self.t, gone, gone + .4))
        a = alpha
        if up < .01 or not a:
            return
        if lit:
            paper = mix(paper, lit[0], enter(self.t, lit[1]))
        x, y = column * self.pitch, row * self.pitch
        self._add(x + y + lift * .01, lambda: self._cube(x, y, lift, h * up, paper, a, label, side))

    def stack(self, column, row, n, paper=SLATE, at=0.0, gone=None, lit=None, alpha=1.0):
        """A queue of n thin blocks that land one after the other."""
        for k in range(n):
            start = at if at <= 0 else at + .07 * k
            drop = 0 if start <= 0 else 1.2 * (1 - settle(seg(self.t, start, start + .3)))
            if self.t >= start:
                self.block(column, row, paper, h=LAYER * .8, gone=gone, lit=lit, alpha=alpha,
                           lift=k * LAYER + drop)

    def move(self, places, start, seconds=.8, paper=WHITE, arc=1.2, stay=True):
        """A small block that flies from place to place: (column, row, height) for each."""
        if self.t < start or (not stay and self.t > start + seconds):
            return
        p = slide(seg(self.t, start, start + seconds)) * (len(places) - 1)
        i = min(int(p), len(places) - 2)
        f = p - i
        x, y, z = (lerp(a, b, f) for a, b in zip(places[i], places[i + 1]))
        z += arc * 4 * f * (1 - f)
        x, y = x * self.pitch, y * self.pitch
        self._add(x + y + 1.01, lambda: self._cube(x, y, z, LAYER * .8, paper, 1))

    def pin(self, column, row, s, ink=GREEN, at=0.0, gone=None, z=1.0, high=1.1):
        """A name on a pole above a block. Give column as a fraction while it walks."""
        a = self.S.shown(at, gone)
        if not a:
            return
        x, y = column * self.pitch + .14, row * self.pitch + .14      # clear of the label
        foot, top = self.point(x, y, z), self.point(x, y, z + high)

        def draw():
            c, w = self.c, width(s, BOLD, 36) + 44
            c.drawLine(*foot, *top, stroke(ink, 5, a))
            c.drawOval(skia.Rect(foot[0] - 13, foot[1] - 8, foot[0] + 13, foot[1] + 8), fill(ink, a))
            c.drawRRect(skia.RRect.MakeRectXY(skia.Rect(top[0] - w / 2, top[1] - 62, top[0] + w / 2,
                                                        top[1]), 16, 16), fill(ink, a))
            words(c, s, top[0], top[1] - 18, 36, BOLD, DARK, "center", a)
        self._add(1e6 + x, draw)

    def _add(self, depth, draw):
        self._queue.append((depth, draw))

    def _cube(self, x, y, z, h, paper, a, label="", side=""):
        c, P, top = self.c, self.point, z + h
        edge = mix(paper, WHITE, .35)
        left = [P(x, y + 1, top), P(x + 1, y + 1, top), P(x + 1, y + 1, z), P(x, y + 1, z)]
        right = [P(x + 1, y + 1, top), P(x + 1, y, top), P(x + 1, y, z), P(x + 1, y + 1, z)]
        lid = [P(x, y, top), P(x + 1, y, top), P(x + 1, y + 1, top), P(x, y + 1, top)]
        # One layer for the whole block, so that its back faces never show through.
        if a < 1:
            c.saveLayerAlpha(None, round(255 * clamp(a)))
        for face, dark in ((left, .30), (right, .52), (lid, 0)):
            c.drawPath(poly(face), fill(mix(paper, PAGE, dark)))
        c.drawPath(poly([lid[3], lid[2], lid[1]], False), stroke(edge, 2, .55))
        ink = WHITE if paper == SLATE else DARK
        if label:
            mx, my = P(x + .5, y + .5, top)
            size = min(self.size * .48, self.size ** 2 * .36 / width(label, HEAD, self.size * .48) * 1.25)
            words(c, label, mx, my + size * .35, size, HEAD, ink, "center")
        if side:
            mx, my = P(x + .5, y + 1, z + h / 2)
            c.save()
            c.concat(skia.Matrix.MakeAll(COS, 0, mx, SIN, 1, my, 0, 0, 1))
            words(c, side, 0, self.size * .24, self.size * .66, HEAD, ink, "center")
            c.restore()
        if a < 1:
            c.restore()
