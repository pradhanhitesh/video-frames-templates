"""Shows pieces on a sheet of paper, timed to the voice.

    from video_frames.envelope import still
    from video_frames.envelope.pieces import YELLOW, bubble, mobile, person

    def scene(S):
        S.ground()
        S.put(person(YELLOW, "cap"), 300, 570, at=0.2, scale=1.15)
        S.put(mobile([("missed call", 26, RED)]), 800, 460, at=1.0, ring=1.0)
        S.rings(800, 180, at=1.0)
        S.arrow((420, 420), (640, 420), at=1.0, free=True)

    still(scene, 3.0).save("missed-call.png")

Times are seconds from the start of the scene. Rules of the look:
- Red is the part of a message that travels for free, and nothing else.
- Grey is the part that is paid for.
- Flat colours, one outline, one hand-lettered font. No shadows and no fades.
- The envelope (`S.diagram`) comes back in every chapter with new words.
"""
import math
from contextlib import contextmanager

import skia

from ..cuttingmat.engine import W as FRAME
from ..cuttingmat.engine import clamp, color, fill, on_twelves, render, seg, settle, slide
from .ink import GREY, INK, LINE, PAGE, RED, W, WHITE, rect, shape, wide, words
from .pieces import Piece, label, text

POP, LEAVE = .32, .25       # seconds for a piece to appear, and to go


def spring(x):
    """From 0 to 1, going a little too far on the way."""
    x = clamp(x)
    return 1 + 2.2 * (x - 1) ** 3 + 1.2 * (x - 1) ** 2


class Stage:
    """One moment of a scene. `c` is the skia canvas, `t` the time."""

    def __init__(self, canvas, t):
        self.c, self.t = canvas, t

    def there(self, at, gone=None):
        return at is not None and self.t >= at and (gone is None or self.t < gone)

    # -- surfaces ----------------------------------------------------------

    def ground(self, y=800, ink=INK):
        shape(self.c, f"M-20 {y} H{W + 20}", None, ink)

    def wash(self, x, y, w, h, paper, at=0.0, gone=None):
        """A flat area of colour, without an outline."""
        if self.there(at, gone):
            self.c.drawRect(skia.Rect(x, y, x + w, y + h), fill(paper))

    @contextmanager
    def shot(self, start=None, end=None):
        """What is drawn inside slides in from the right at start, and out to the left at end.

        Gives False while none of it can be seen: `with S.shot(0, 5) as on: if on: ...`
        """
        come = 0 if start is None else 1 - settle(seg(self.t, start, start + .5))
        go = 0 if end is None else slide(seg(self.t, end - .4, end))
        self.c.save()
        self.c.translate(1700 * come - 1700 * go, 0)
        try:
            yield come < 1 and go < 1
        finally:
            self.c.restore()

    # -- pieces ------------------------------------------------------------

    def put(self, piece, x, y, at=0.0, gone=None, scale=1.0, rot=0.0, enter="pop", ring=None,
            bob=False):
        """Show a piece with its origin at x, y. Returns whether it is visible.

        enter: "pop"; "write", from left to right; "left", "right", "top" or "bottom", to slide
               in; "drop", to land like a stamp; or "still", to be there at once.
        ring:  a time, or a list of times, at which it shakes like a ringing phone.
        bob:   it moves a little all the time, for people.
        """
        if not self.there(at, gone):
            return False
        t, c, size, clip = self.t, self.c, scale, None
        if enter == "pop":
            size *= max(.02, spring((t - at) / POP))
        elif enter == "drop":
            size *= 1 + 1.1 * (1 - settle(seg(t, at, at + .22)))
        elif enter == "write":
            clip = seg(t, at, at + clamp(piece.size[0] / 900, .25, .9))
        elif enter != "still":
            far = 1 - settle(seg(t, at, at + .5))
            x += {"left": -1700, "right": 1700}.get(enter, 0) * far
            y += {"top": -1000, "bottom": 1000}.get(enter, 0) * far
        if gone is not None:
            size *= max(.02, 1 - settle(seg(t, gone - LEAVE, gone)))
        for start in _times(ring):
            if start <= t < start + .9:
                x += 7 * math.sin((t - start) * 75)
                rot += 3 * math.sin((t - start) * 62)
        c.save()
        c.translate(x, y)
        if bob:
            c.translate(0, 190 * size)
            c.scale(1, 1 + .008 * math.sin(on_twelves(t) * 2.4 + x))
            c.translate(0, -190 * size)
        c.rotate(rot)
        c.scale(size, size)
        if clip is not None and clip < 1:
            w, h = piece.size
            c.clipRect(skia.Rect(-w / 2, -h, -w / 2 + w * clip, h))
        piece.draw(c)
        c.restore()
        return True

    def text(self, s, x, y, size=44, ink=INK, at=0.0, gone=None, room=1500, enter="write", rot=0):
        """Hand lettering with its middle at x, y."""
        return self.put(text(s, size, ink, room), x, y, at, gone, rot=rot, enter=enter)

    def label(self, s, x, y, at=0.0, gone=None, size=44, paper=RED, ink=WHITE, enter="pop"):
        return self.put(label(s, paper, ink, size), x, y, at, gone, enter=enter)

    # -- lines ---------------------------------------------------------------

    def line(self, d, at=0.0, gone=None, ink=INK, w=LINE, seconds=.5):
        """A line that draws itself. d: a path in SVG's notation."""
        if self.there(at, gone):
            shape(self.c, d, None, ink, w, trim=slide(seg(self.t, at, at + seconds)))

    def arrow(self, a, b, at=0.0, gone=None, free=False, w=None, seconds=.4):
        """An arrow from point to point. free: red, for what travels without being paid for."""
        if not self.there(at, gone):
            return
        w, ink = w or (10 if free else 7), RED if free else INK
        k, turn, n = slide(seg(self.t, at, at + seconds)), math.atan2(b[1] - a[1], b[0] - a[0]), 24
        x, y = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
        shape(self.c, f"M{a[0]:.2f} {a[1]:.2f} L{x:.2f} {y:.2f}", None, ink, w)
        if k > .1:
            p, q = turn - .5, turn + .5
            shape(self.c, f"M{x - n * math.cos(p):.2f} {y - n * math.sin(p):.2f} L{x:.2f} {y:.2f} "
                          f"L{x - n * math.cos(q):.2f} {y - n * math.sin(q):.2f}", None, ink, w)

    def rings(self, x, y, at=0.0, scale=1.0, ink=RED, hold=None):
        """The three arcs of one ring, spreading out from x, y and gone after 0.9 s.

        at: a time, or a list of times. hold: from this time on they stay.
        """
        arcs = ("M-20 20 Q0 0 20 20", "M-42 0 Q0 -40 42 0", "M-64 -20 Q0 -80 64 -20")
        for start in _times(at) + ([hold] if hold is not None else []):
            u = self.t - start
            for i, d in enumerate(arcs):
                if u >= .09 * i and (start == hold or u < .9):
                    self.c.save()
                    self.c.translate(x, y)
                    self.c.scale(scale, scale)
                    shape(self.c, d, None, ink, 9)
                    self.c.restore()

    def around(self, x, y, w, h, at=0.0, gone=None, r=8, ink=RED, line=7):
        """A frame that draws itself around something. x, y: its middle."""
        if self.there(at, gone):
            p = skia.Path()
            p.addRRect(skia.RRect.MakeRectXY(
                skia.Rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2), r, r))
            shape(self.c, p, None, ink, line, trim=slide(seg(self.t, at, at + .6)))

    # -- the envelope ----------------------------------------------------------

    def diagram(self, x, y, w, h, at=0.0, inside=None, outside=None, says="", gone=None, size=50,
                enter="pop", flap=.58):
        """The drawing that runs through the series: a grey inside and a red outside.

        x, y: its middle. inside: when the words `says` appear. outside: when the red frame is
        drawn. Give a time below 0 for what is there from the start. flap: how far down it reaches.
        """
        if not self.there(at, gone):
            return

        def body(c):
            rect(c, -w / 2, -h / 2, w, h, GREY, 10)
            shape(c, f"M{-w / 2} {-h / 2} L0 {h * (flap - .5):.2f} L{w / 2} {-h / 2}", None, w=7)
        self.put(Piece(body), x, y, at, gone, enter=enter)
        if says and inside is not None:
            self.text(says, x, y + h * .33, size, at=inside, gone=gone, room=w - 40)
        if outside is not None:
            self.around(x, y, w + 52, h + 52, outside, gone, 18, RED, 16)

    def caption(self, s):
        """The words being spoken, for previews. Finished videos use a separate .srt file."""
        if s:
            w = wide(s, 34) + 50
            self.c.drawRect(skia.Rect(W / 2 - w / 2, 832, W / 2 + w / 2, 888), fill(INK))
            words(self.c, s, W / 2, 872, 34, WHITE)


def _times(x):
    return [] if x is None else list(x) if isinstance(x, (list, tuple)) else [x]


def still(scene, t, scale=1, caption="", page=PAGE):
    """One frame of a scene(stage) as an RGB image. Give this to `encode` from shared/video.py:

        encode(Path("scene.mp4"), partial(still, scene), seconds=8)

    page: the colour of the paper; a scene can bring its own as `scene.page`.
    """
    def draw(c):
        c.clear(color(getattr(scene, "page", page)))
        c.scale(FRAME / W, FRAME / W)
        stage = Stage(c, t)
        scene(stage)
        stage.caption(caption)
    return render(draw, clamp(scale, 1, 4))

