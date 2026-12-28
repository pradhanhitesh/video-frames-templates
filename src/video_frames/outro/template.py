"""The closing of an episode, with free slots for YouTube's end screen.

    from video_frames.outro import Outro

    OUTRO = Outro("Next: deep learning", "How does a computer see a cat?",
                  videos=["Next episode", "Start from episode 1"])

    def scene(fr, t, S, T):
        OUTRO.draw(fr.img, t, at=0.2, slots=0.9)

The dotted slots are the places for the video, playlist and subscribe elements, which are
added in YouTube Studio and cover them. YouTube shows end screens for the last 5 to 20
seconds of a video, so hold the outro at least that long. `spots` has the slots' positions.
"""
from ..shared.dotted import dotted_box
from ..shared.draw import text_width
from ..shared.pen import Pen
from ..shared.themes import load
from ..shared.timing import during, rise, start
from ..shared.trail import Trail
from ..title import Title

VIDEO = (640, 360)
ROUND = 250         # width of the subscribe slot
GAP = 80
TOP = 440           # top of the video slots
STAGGER = 0.2


class Outro:
    """
    heading:   what comes next, or a goodbye.
    videos:    labels of one or two slots for a video or playlist.
    subscribe: label of the round slot; "" leaves it out.
    parts:     names of all episodes, for the row at the bottom; leave out for no row.
    current:   the part to colour in, usually the next episode. None: all are finished.
    channel:   optional channel name below the row.
    """

    def __init__(self, heading, subtitle="", videos=("Next episode",), subscribe="Subscribe",
                 parts=(), current=None, channel="", accent="blue", theme="paper",
                 title_size=92, size=(1920, 1080), scale=1):
        if isinstance(videos, str) or not 1 <= len(videos) <= 2:
            raise ValueError("the outro has room for one or two videos, as a list of labels")
        if size != (1920, 1080):
            raise ValueError("the outro is laid out for 1920x1080; use scale=2 for 4K")
        self.scale, self.channel = scale, channel
        self.colors = load(theme)
        self.accent = self.colors[accent]
        shared = dict(accent=accent, theme=theme, scale=scale)
        self.heading = Title(heading, subtitle, box=(160, 80, 1600, 260), align="center",
                             title_size=title_size, subtitle_size=38, line=False, **shared)
        slots = [(label, *VIDEO) for label in videos]
        if subscribe:
            slots.append((subscribe, ROUND, ROUND))
        x = (1920 - sum(s[1] for s in slots) - GAP * (len(slots) - 1)) / 2
        self.spots = []         # (label, (x, y, width, height))
        for label, w, h in slots:
            if text_width(label, 32, "semibold") > w:
                raise ValueError(f"{label!r} is wider than its slot ({w}px)")
            self.spots.append((label, (x, TOP + (VIDEO[1] - h) / 2, w, h)))
            x += w + GAP
        self.trail = Trail(parts, current, y=890, **shared) if parts else None

    def draw(self, img, t, at=0.0, slots=0.8, alpha=1.0):
        """Draw the outro at time t onto an RGBA frame, in place.

        at: when the heading appears, or (start, end) for all of it. slots: when the slots do.
        """
        if at is None:
            return
        if isinstance(at, tuple):
            alpha *= 1 - during(t, at[1])
        if alpha <= 0:
            return
        c = self.colors
        self.heading.draw(img, t, at=start(at), alpha=alpha)
        for i, (label, (x, y, w, h)) in enumerate(self.spots):
            cue = None if slots is None else slots + i * STAGGER
            pen = Pen(img, self.scale, alpha * during(t, cue), rise(t, cue))
            if pen.alpha <= 0:
                continue
            cx, cy = x + w / 2, y + h / 2
            circle = w == h
            radius = w / 2 if circle else 18
            pen.rect(x, y, w, h, c["bg"], radius)
            dotted_box(pen, x, y, w, h, c["border"], radius, 5)
            if circle:
                pen.icon("user", cx, cy, 110, c["rule"])
            else:
                pen.poly([(cx - 30, cy - 42), (cx + 46, cy), (cx - 30, cy + 42)], c["rule"])
            pen.text(cx, y - 38, label, 32, self.accent if i == 0 else c["text"],
                     "semibold", "center")
        if self.trail:
            self.trail.draw(img, t, at=None if slots is None else slots + 0.6, alpha=alpha)
        if self.channel:
            Pen(img, self.scale, alpha * during(t, start(at))).text(
                960, 1010, self.channel, 30, c["dim"], "semibold", "center")
