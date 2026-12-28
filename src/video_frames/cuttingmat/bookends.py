"""The opening and the closing of an episode, without narration.

    intro = Intro("Machine learning", series=("I am a beginner,", "and what is this?"),
                  label="Episode 1", subtitle="Learning from examples", icon="chart",
                  parts=["Machine learning", "Deep learning", "LLMs"], current=0)
    still(intro, 4.0)
    outro = Outro("Next: deep learning", "What if your data is a photo?", parts=..., current=1)

Both are scenes: call them with a Stage, or give them to `still`.
"""
import math

import skia

from .engine import fill, fit, seg, stroke, width
from .icons import ICONS
from .pieces import GOLD, INK, KRAFT, RED, SKY, WHITE, headline, label, slip

LATER = ("#9cc4b5", "#234a40")      # paper and ink of episodes that are still to come


def washing_line(S, parts, current, at, y, gone=None, size=36):
    """The parts of a series pegged to a string. current: index of the marked one, or None."""
    room, gap = 1700, 60
    while sum(width(p, "bold", size) + 60 for p in parts) + gap * (len(parts) - 1) > room:
        size -= 1
        if size < 24:
            raise ValueError("the names of the parts are too long for one line")
    S.string([(90, y - 50), (960, y - 26), (1830, y - 50)], at, gone, .7, 6)
    x = 960 - (sum(width(p, "bold", size) + 60 for p in parts) + gap * (len(parts) - 1)) / 2
    for i, name in enumerate(parts):
        w = width(name, "bold", size) + 60
        done = current is None or i < current
        paper, ink = (GOLD, INK) if i == current else (WHITE, INK) if done else LATER
        start = at + .5 + .12 * i
        S.put(label(name, size, paper, ink, 30), x + w / 2, y + 14, (-2, 1.5, -1.5, 2, -1)[i % 5],
              start, gone)
        if S.there(start + .35, gone):
            with S.on(x + w / 2, y - 25, 0, gone) as c:
                c.drawRect(skia.Rect(-8, -21, 8, 21), fill(KRAFT))
        x += w + gap


class Intro:
    """A question mark that turns over and becomes the topic of the episode.

    series: two short lines. reveal: when the card turns. seconds: when everything has left.
    """

    def __init__(self, title, series=("What is this?", ""), label="", subtitle="", icon="question",
                 parts=(), current=0, channel="", reveal=2.0, seconds=5.0):
        if icon not in ICONS:
            raise ValueError(f"no icon named {icon!r}. Available: {', '.join(sorted(ICONS))}")
        self.series = [s.upper() for s in series if s]
        self.title, self.label, self.subtitle = title.upper(), label, subtitle
        self.parts, self.current, self.channel = list(parts), current, channel
        self.reveal, self.seconds = reveal, seconds
        self.size = fit(self.title, "head", 92, 1000, 48)
        self.series_size = min(fit(s, "head", 84, 1000, 40) for s in self.series)

        def front(c):
            c.scale(3.6, 3.6)
            ICONS["question"](c, RED)

        def back(c):
            c.scale(3.3, 3.3)
            ICONS[icon](c, WHITE)
        self.front, self.back = slip(440, 440, GOLD, front, 540), slip(440, 440, RED, back, 541)

    def __call__(self, S):
        flip, gone = self.reveal, self.seconds - .2
        q = seg(S.t, flip, flip + .5)
        if S.t < flip:
            S.put(self.front, 440, 430, -4, .1)
        elif q < 1:
            S.c.save()
            S.c.translate(440, 430)
            S.c.scale(max(.04, abs(math.cos(q * math.pi))), 1)
            (self.front if q < .5 else self.back).draw(S.c, 0, 0, -4, 1, .5 * math.sin(q * math.pi))
            S.c.restore()
        else:
            S.put(self.back, 440, 430, -4, -9, gone)
        for i, line in enumerate(self.series):
            S.put(headline(line, self.series_size, (WHITE, RED)[i % 2], (INK, WHITE)[i % 2]), 1240,
                  340 + 150 * i, (-1.5, 1.5)[i % 2], .4 + .3 * i, flip + .3, sweep=(0, -900))

        def beside(piece, y, rot, at):
            """Laid against the same left edge as the title."""
            S.put(piece, 740 + piece.path.getBounds().width() / 2, y, rot, at, gone, enter="right")
        if self.label:
            beside(label(self.label, 46, INK, WHITE), 260, -3, flip + .4)
        beside(headline(self.title, self.size), 400, 1, flip + .5)
        if self.subtitle:
            beside(label(self.subtitle, 48, SKY), 550, -1.5, flip + .8)
        if self.parts:
            washing_line(S, self.parts, self.current, flip + .5, 830, gone)
        if self.channel:
            S.put(label(self.channel, 42), 1730, 100, 2, .9, gone)


class Outro:
    """A closing line above empty places for YouTube's end screen. It stays until the end.

    videos: names of one or two video places. current: the next part, or None at the end.
    """

    def __init__(self, title, line="", videos=("Next episode", "Whole playlist"), parts=(),
                 current=None, channel="", subscribe="Subscribe"):
        if not 1 <= len(videos) <= 2:
            raise ValueError(f"an outro has one or two video places, not {len(videos)}")
        self.title, self.line, self.videos = title.upper(), line, list(videos)
        self.parts, self.current = list(parts), current
        self.channel, self.subscribe = channel, subscribe
        self.size = fit(self.title, "head", 88, 1640, 48)

    def __call__(self, S):
        S.put(headline(self.title, self.size), 960, 120, -1.2, .3)
        if self.line:
            S.put(label(self.line, 46, SKY), 960, 252, 1, .7)
        for i, name in enumerate(self.videos):
            x = 438 + 716 * i if len(self.videos) == 2 else 796
            S.put(slip(690, 400, "#2b7363", None, 550 + i), x, 565, (-.8, .7)[i], 1.0 + .25 * i)
            S.chalk(x, 565, 640, 360, 1.4 + .25 * i, alpha=.9)
            S.put(label(name, 38, WHITE if i else GOLD), x, 362, (-2, 2)[i], 1.4 + .25 * i)
        if self.subscribe and S.t > 1.7:
            S.c.drawCircle(1690, 580, 132, stroke("#d5efe4", 5, .9, dash=(16, 13)))
            S.put(label(self.subscribe, 38, RED, WHITE), 1690, 400, 2, 1.7)
        if self.channel:
            S.put(label(self.channel, 42), 1690, 765, -2, 2.0)
        if self.parts:
            washing_line(S, self.parts, self.current, 1.9, 935)
