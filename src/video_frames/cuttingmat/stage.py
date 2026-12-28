"""Puts pieces of paper on the mat, points at them and sweeps them off again.

    from video_frames.cuttingmat import Stage, still
    from video_frames.cuttingmat.pieces import GOLD, card, headline

    def scene(S):
        S.put(headline("WHAT IS A MODEL?"), 960, 150, -1, at=0.2)
        S.string([(560, 500), (760, 500)], at=1.6, arrow=True)
        S.put(card("Data", icon="data"), 340, 500, 1, at=1.0, gone=6.0)
        S.put(card("Model", "Finds the pattern", GOLD), 980, 500, -1, at=1.8, gone=6.0)

    still(scene, 3.0).save("model.png")

Times are seconds from the start of the scene. `at`: when a piece lands. `gone`: when it has
left the mat; None keeps it. Rules of the theme, so that all videos look the same:
- Nothing fades. Paper is put down, turned over or swept off.
- Gold is what we are asking about. Red is for string and for warnings.
- To dim things, lay `vellum` over them. To point, use `gold=`, `wiggle=` or `lasso`.
"""
import math
from contextlib import contextmanager

import skia

from .engine import H, W, clamp, fill, on_twelves, poly, render, rounded, seg, settle, slide, stroke
from .pieces import GOLD, RED, SHADE, backing, caption, mat

LAND, LEAVE = .35, .6       # seconds to put a piece down, and to sweep it off
AWAY = (-2300, 0)           # sweep: how far, and in which direction


class Stage:
    """One moment of a scene. `c` is the skia canvas, `t` the time."""

    def __init__(self, canvas, t):
        self.c, self.t = canvas, t

    def _leaving(self, gone, sweep):
        """Offset of something that is being swept off, and how far it is lifted."""
        if gone is None:
            return 0, 0, 0
        q = slide(seg(self.t, gone - LAND, gone + LEAVE - LAND))
        return sweep[0] * q, sweep[1] * q, .5 * min(1, q * 4)

    def there(self, at, gone=None):
        """Whether something is on the mat now, including while it is swept off."""
        return at is not None and self.t >= at and (gone is None or self.t < gone + LEAVE - LAND)

    def put(self, piece, x, y, rot=0.0, at=0.0, gone=None, scale=1.0, enter="drop", sweep=AWAY,
            wiggle=None, gold=None, alpha=1.0):
        """Lay a piece down with its middle at x, y. Returns whether it is visible.

        enter:  "drop", or "left", "right", "top" to slide in, or "still" to be there at once.
        wiggle: time or (from, to) at which it shakes and grows a little.
        gold:   time or (from, to) at which a gold sheet lies under it.
        """
        if not self.there(at, gone):
            return False
        t = self.t
        lift, dx, dy = 1 - settle(seg(t, at, at + LAND)), 0, 0
        size = scale * (1 + .14 * lift)
        if enter != "drop":
            far = 0 if enter == "still" else 1 - settle(seg(t, at, at + .5))
            dx = {"left": -1900, "right": 1900}.get(enter, 0) * far
            dy = -1200 * far if enter == "top" else 0
            lift, size = far and lift, scale
        off_x, off_y, off = self._leaving(gone, sweep)
        x, y, lift = x + dx + off_x, y + dy + off_y, max(lift, off)
        start, end = _span(gold)
        if start is not None and start <= t < end:
            b = piece.path.getBounds()
            backing(round(b.width()), round(b.height())).draw(
                self.c, x, y, rot - 2.6, size * (1 + .1 * (1 - settle((t - start) / .3))))
        start, end = _span(wiggle)
        if start is not None and start <= t < end:
            u = t - start
            rot += 3.2 * math.sin(u * 11) * math.exp(-1.5 * u)
            size *= 1 + .05 * settle(u / .3)
        piece.draw(self.c, x, y, rot * (1 + lift), size, lift, alpha)
        return True

    @contextmanager
    def on(self, x, y, rot=0.0, gone=None, sweep=AWAY):
        """The canvas moved to a piece at x, y, to draw something that changes on top of it."""
        dx, dy, _ = self._leaving(gone, sweep)
        self.c.save()
        self.c.translate(x + dx, y + dy)
        self.c.rotate(rot)
        try:
            yield self.c
        finally:
            self.c.restore()

    def string(self, points, at=0.0, gone=None, seconds=.5, w=8, paper=RED, arrow=False, sag=0,
               pins=True, sweep=AWAY):
        """A string pulled through the points. sag: how far it hangs; negative arches up."""
        if not self.there(at, gone):
            return
        dx, dy, _ = self._leaving(gone, sweep)
        c, k = self.c, slide(seg(self.t, at, at + seconds))
        path = skia.Path()
        path.moveTo(*points[0])
        for a, b in zip(points, points[1:]):
            path.quadTo((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + sag * 2, *b)
        c.save()
        c.translate(dx, dy)
        self._line(path, paper, w, k)
        if k >= 1 and arrow:
            (x0, y0), (x1, y1) = points[-2], points[-1]
            y0 = (y0 + y1) / 2 + sag * 2 if sag else y0
            x0 = (x0 + x1) / 2 if sag else x0
            c.save()
            c.translate(x1, y1)
            c.rotate(math.degrees(math.atan2(y1 - y0, x1 - x0)))
            n = 14 + w * .8
            c.drawPath(poly([(6, 6), (-n * 1.5, 6 - n), (-n * 1.5, 6 + n)]), fill(SHADE, .35, 3))
            c.drawPath(poly([(4, 0), (-n * 1.6, -n), (-n * 1.6, n)]), fill(paper))
            c.restore()
        if pins:
            for x, y in [points[0]] + ([points[-1]] if k >= 1 and not arrow else []):
                pin(c, x, y)
        c.restore()

    def _line(self, path, paper, w, k):
        self.c.save()
        self.c.translate(4, 8)
        self.c.drawPath(path, stroke(SHADE, w, .38, blur=3, trim=k))
        self.c.restore()
        self.c.drawPath(path, stroke(paper, w, trim=k))

    def lasso(self, x, y, w, h, at=0.0, gone=None):
        """String laid around something, to point at it."""
        if self.t >= at and (gone is None or self.t < gone):
            path = skia.Path()
            path.addRRect(rounded(x - w / 2, y - h / 2, w, h, 34))
            self._line(path, RED, 11, slide(seg(self.t, at, at + .6)))

    def chalk(self, x, y, w, h, at=0.0, gone=None, alpha=.55, round_=14):
        """An empty place marked on the mat."""
        if self.t >= at and (gone is None or self.t < gone):
            self.c.drawRRect(rounded(x - w / 2, y - h / 2, w, h, round_), stroke(
                "#d5efe4", 4, alpha * settle(seg(self.t, at, at + .4)), dash=(16, 13)))

    def bead(self, points, start, seconds, r=17):
        """A gold bead that runs along straight lines once."""
        p = seg(self.t, start, start + seconds)
        if not 0 < p < 1:
            return
        lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
        left = p * sum(lengths)
        for (a, b), n in zip(zip(points, points[1:]), lengths):
            if left <= n:
                f = left / n
                return pin(self.c, a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, r)
            left -= n

    def caption(self, s):
        """The words being spoken, at the bottom of the frame."""
        if s:
            caption(s).draw(self.c, W / 2, H - 50)


def pin(c, x, y, r=13):
    c.drawCircle(x + 4, y + 7, r, fill(SHADE, .4, blur=4))
    c.drawCircle(x, y, r, fill(GOLD))
    c.drawCircle(x - r * .3, y - r * .3, r * .3, fill("#ffffff", .75))


def _span(cue):
    if cue is None:
        return None, None
    return cue if isinstance(cue, tuple) else (cue, math.inf)


def still(scene, t, scale=1, caption=""):
    """One frame of a scene(stage) as an RGB image. Give this to `encode` from shared/video.py:

        encode(Path("scene.mp4"), partial(still, scene), seconds=8)
    """
    def draw(c):
        mat(c)
        stage = Stage(c, on_twelves(t))
        scene(stage)
        stage.caption(caption)
    return render(draw, clamp(scale, 1, 4))
