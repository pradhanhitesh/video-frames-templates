"""Upright frames for Shorts: one dark page for code and for 3D diagrams, so both look like one series.

    from video_frames.shorts import Blocks, still

    def scene(S):
        S.tag("system design")
        S.title("10 servers.", "1 request.", "*Who gets it?*")
        with Blocks(S, 500, 950) as b:
            for i in range(5):
                b.block(i, 0, label="?")
        S.timer(at=2, seconds=3)

    still(scene, 1.0).save("hook.png")

Times are seconds from the start of the scene. `at`: when something appears; what starts at 0 is
there on the first frame, because a hook cannot wait. `gone`: when it disappears; None keeps it.
Rules of the look:
- Green is the answer, amber is the problem. Nothing else gets a colour, except code.
- Words between *asterisks* are green, words between _underscores_ are grey.
- Keep everything inside LEFT, TOP, RIGHT and BOTTOM from look.py. YouTube covers the rest.
"""
import math
import re

from ..cuttingmat.engine import clamp, fill, fit, rounded, seg, settle, width
from .look import (BODY, BOTTOM, CODE, EDGE, GREEN, HEAD, LEFT, MUTED, ROOM, TOP, WHITE, enter,
                   page, panel, render, words)

INKS = {"*": GREEN, "_": MUTED}


class Stage:
    """One moment of a scene. `c` is the skia canvas, `t` the time."""

    def __init__(self, canvas, t):
        self.c, self.t = canvas, t

    def shown(self, at=0.0, gone=None):
        """How much of something is there, from 0 to 1."""
        out = 0 if gone is None else settle(seg(self.t, gone - .2, gone))
        return enter(self.t, at) * (1 - out)

    def tag(self, s, at=0.0, gone=None):
        """The topic, above the title."""
        words(self.c, s, LEFT, TOP + 30, 34, CODE, GREEN, a=self.shown(at, gone))

    def title(self, *rows, at=0.0, gone=None, size=122, y=TOP + 62):
        """The hook, in up to four rows. at: one time, or one for each row. Returns where it ends."""
        size = min(fit(_plain(r), HEAD, size, ROOM, 60) for r in rows)
        times = at if isinstance(at, (list, tuple)) else [at] * len(rows)
        if len(times) != len(rows):
            raise ValueError(f"{len(rows)} rows need {len(rows)} times, got {len(times)}")
        for i, (row, start) in enumerate(zip(rows, times)):
            a = self.shown(start, gone)
            if a:
                self._rich(row, LEFT, y + size * (i * 1.04 + .86) + 24 * (1 - a), size, HEAD, a)
        return y + size * (len(rows) * 1.04 + .1)

    def note(self, s, y, at=0.0, gone=None, size=44, ink=WHITE):
        """A sentence or two below the title or the picture. Returns where it ends."""
        rows, a = _wrap(s, size), self.shown(at, gone)
        for i, row in enumerate(rows if a else ()):
            self._rich(row, LEFT, y + size * (i * 1.36 + .9), size, BODY, a, ink)
        return y + size * 1.36 * len(rows)

    def small(self, s, y, at=0.0, gone=None):
        """Where a number comes from."""
        size = fit(s, BODY, 30, ROOM)
        words(self.c, s, LEFT, y + 26, size, BODY, MUTED, a=self.shown(at, gone))

    def timer(self, at, seconds=3.0, y=BOTTOM - 46):
        """Time to guess: a bar that runs out, with the seconds left."""
        end = at + seconds
        if not at <= self.t < end:
            return
        a = enter(self.t, at, .2)
        left = (end - self.t) / seconds
        self.c.drawRRect(rounded(LEFT, y, ROOM - 90, 14, 7), fill(EDGE, a))
        self.c.drawRRect(rounded(LEFT, y, max(14, (ROOM - 90) * left), 14, 7), fill(GREEN, a))
        words(self.c, str(math.ceil(end - self.t)), LEFT + ROOM, y + 26, 60, HEAD, WHITE, "right", a)

    def stats(self, items, y, at=0.0, gone=None, h=210):
        """Numbers side by side that count up. items: (label, number, unit, colour) for each.

        Write the number as it should end up, such as "3.4". Returns where the cards end.
        """
        gap, n = 20, len(items)
        w = (ROOM - gap * (n - 1)) / n
        for i, (label, number, unit, ink) in enumerate(items):
            start = at + .25 * i
            a = self.shown(start, gone)
            if not a:
                continue
            x, top = LEFT + i * (w + gap), y + 30 * (1 - a)
            panel(self.c, x, top, w, h, a=a)
            words(self.c, label, x + 32, top + 58, fit(label, BODY, 36, w - 64), BODY, MUTED, a=a)
            places = len(number.partition(".")[2])
            p = 1 if start <= 0 else settle(seg(self.t, start, start + .8))
            value = f"{float(number) * p:.{places}f} {unit}".strip()
            size = fit(f"{number} {unit}".strip(), HEAD, min(104, h * .5), w - 64)
            words(self.c, value, x + 32, top + h - h * .18, size, HEAD, ink, a=a)
        return y + h

    def _rich(self, row, x, y, size, font, a, ink=WHITE):
        for part, mark in _parts(row):
            words(self.c, part, x, y, size, font, INKS.get(mark, ink), a=a)
            x += width(part, font, size)


def _parts(row):
    """Split "Ask *two.*" into [("Ask ", ""), ("two.", "*")]."""
    found = re.findall(r"\*([^*]+)\*|_([^_]+)_|([^*_]+|[*_])", row)
    return [(a or b or c, "*" if a else "_" if b else "") for a, b, c in found]


def _plain(row):
    return "".join(part for part, _ in _parts(row))


def _wrap(s, size):
    """Lines no wider than the page, each with its own colour marks."""
    pieces = [(w, mark) for part, mark in _parts(s) for w in re.findall(r"\s+|\S+", part)]
    rows, row, x = [], [], 0
    for word, mark in pieces:
        w = width(word, BODY, size)
        if x + w > ROOM and row and not word.isspace():
            rows.append(row)
            row, x = [], 0
        if row or not word.isspace():
            row.append(f"{mark}{word}{mark}" if not word.isspace() else word)
            x += w
    return ["".join(r).rstrip() for r in rows + [row]]


def still(scene, t, scale=1):
    """One frame of a scene(stage) as an RGB image. Give this to `encode` from shared/video.py:

        encode(Path("short.mp4"), partial(still, scene, scale=2), seconds=30)
    """
    def draw(c):
        page(c)
        scene(Stage(c, t))
    return render(draw, clamp(scale, 1, 4))
