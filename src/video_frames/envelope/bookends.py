"""Chapter card, title, outro and thumbnail of the envelope look. Each is a scene for `still`."""
from pathlib import Path

from .ink import INK, RED, broken, fitted, wide
from .stage import still


class Chapter:
    """About 1.5 seconds between chapters: the same envelope, with new words.

        Chapter("Wire, 1956", "the name you ask for", "the conversation")
    """

    def __init__(self, title, outside, inside, seconds=1.6):
        self.title, self.outside, self.inside, self.seconds = title, outside, inside, seconds
        self.size = fitted(f"OUTSIDE: {outside}", 50, 1100)
        fitted(f"INSIDE: {inside}", 50, 900)

    def __call__(self, S):
        S.text(self.title, 800, 88, 84, at=0)
        S.diagram(800, 505, 940, 470, at=-1, inside=-1, outside=-1, says=f"INSIDE: {self.inside}",
                  enter="still")
        S.label(f"OUTSIDE: {self.outside}", 800, 208, .2, size=self.size)


class Title:
    """The series question, then the title of the video. Without narration."""

    def __init__(self, title, series, channel="", reveal=1.5, seconds=4.5):
        self.rows = broken(title, 104, 1300)
        if len(self.rows) > 3:
            raise ValueError(f"{title!r} needs {len(self.rows)} lines, three fit")
        self.series, self.channel, self.reveal, self.seconds = series, channel, reveal, seconds

    def __call__(self, S):
        t = self.reveal
        S.text(self.series, 800, 450, 78, at=.1, gone=t)
        if S.t >= t:
            S.diagram(800, 430, 1380, 560, at=t, outside=t + 1, flap=.27)
            for i, row in enumerate(self.rows):
                S.text(row, 800, 440 + (i - (len(self.rows) - 1) / 2) * 128 + 60, 104,
                       at=t + .3 + .35 * i)
            S.text(self.series, 800, 800, 48, at=t + 1.3)
            if self.channel:
                S.label(self.channel, 800, 150, t + 1.5, size=44, paper=INK)


class Outro:
    """Closing line, and dotted slots that YouTube's end screen covers."""

    def __init__(self, line, question, slots=("Watch next",), channel="", seconds=12.0):
        if not 1 <= len(slots) <= 2:
            raise ValueError("the outro has one or two video slots")
        self.line, self.question, self.slots = line, question, slots
        self.channel, self.seconds = channel, seconds

    def __call__(self, S):
        S.text(self.line, 800, 110, 82, at=.1)
        S.text(self.question, 800, 215, 50, at=.9, room=1400)
        w, h = 576, 324
        n = len(self.slots) + 1
        xs = {2: (520, 1140), 3: (350, 960, 1395)}[n]
        for x, s in zip(xs, self.slots):
            S.diagram(x, 500, w, h, at=1.4, outside=1.9)
            S.text(s, x, 750, 46, at=1.9)
        r = 125
        S.around(xs[-1], 500, 2 * r, 2 * r, 1.6, None, r, INK, 7)
        S.text("Subscribe", xs[-1], 750, 46, at=2.1)
        if self.channel:
            S.label(self.channel, 800, 840, 2.4, size=42, paper=INK)


class Thumbnail:
    """Up to three lines of large words on the left, art(stage) on the right from x=860.

    lines: [(text, colour), ...]; red words are set on a red strip.
    """

    def __init__(self, lines, art=None, badge=""):
        if not 1 <= len(lines) <= 3:
            raise ValueError(f"a thumbnail has one to three lines, not {len(lines)}")
        self.lines, self.art, self.badge = lines, art, badge
        self.sizes = [fitted(s, 210, 660 if art else 1300, 90) for s, _ in lines]

    def __call__(self, S):
        if self.art:
            self.art(S)
        steps = [s * 1.32 for s in self.sizes]
        y = 450 - sum(steps) / 2 + (35 if self.badge else 0)
        for (s, ink), size, step in zip(self.lines, self.sizes, steps):
            x = 70 + wide(s, size) / 2
            if ink == RED:
                S.label(s, x + size * .46, y + step / 2, -9, size=size * .92)
            else:
                S.text(s, x, y + step / 2, size, ink, -9)
            y += step
        if self.badge:
            S.label(self.badge, 80 + wide(self.badge, 46) / 2 + 23, 90, -9, size=46, paper=INK)

    def save(self, path, scale=2):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        still(self, 99, scale).save(path, **({"quality": 92, "subsampling": 0}
                                             if path.suffix.lower() in (".jpg", ".jpeg") else {}))
        return path

