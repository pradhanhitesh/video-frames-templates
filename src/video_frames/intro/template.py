"""The opening of an episode: a dotted box with a question mark that gets its name.

    from video_frames.intro import Intro

    INTRO = Intro("Machine learning", series="I am a beginner, and what is this?",
                  label="Episode 1", icon="chart",
                  parts=["Machine learning", "Deep learning", "LLMs"])

    def scene(fr, t, S, T):
        INTRO.draw(fr.img, t, at=(0.2, 4.6), reveal=2.0)

First the series asks its question beside an empty box. At `reveal` the box fills with the
episode's icon, and the title replaces the question. About 5 seconds suit a series opening.
"""
from ..shared.dotted import dotted_box
from ..shared.draw import text_width
from ..shared.icons import ICONS
from ..shared.pen import Pen
from ..shared.themes import load
from ..shared.timing import during, ease, rise, start
from ..shared.trail import Trail
from ..title import Title

BOX = (160, 260, 460, 460)
TEXT_X, TEXT_W = 710, 1050
DRAWN = 1.1         # seconds the dotted outline takes


class Intro:
    """
    title:   the topic of this episode.
    series:  the question or name that opens every episode.
    label:   small text above the title, e.g. "Episode 1".
    parts:   names of all episodes, for the row at the bottom; leave out for no row.
    current: this episode's name in parts; default the title.
    channel: optional channel name in the top left corner.
    """

    def __init__(self, title, series, label="", icon="bolt", subtitle="", parts=(),
                 current=None, channel="", accent="blue", theme="paper", title_size=112,
                 series_size=84, size=(1920, 1080), scale=1):
        if icon not in ICONS:
            raise ValueError(f"no icon named {icon!r}. Available: {', '.join(ICONS)}")
        if size != (1920, 1080):
            raise ValueError("the intro is laid out for 1920x1080; use scale=2 for 4K")
        self.icon, self.label, self.channel, self.scale = icon, label, channel, scale
        self.colors = load(theme)
        self.accent = self.colors[accent]
        x, y, w, h = BOX
        shared = dict(accent=accent, theme=theme, scale=scale)
        self.question = Title(series, box=(TEXT_X, y, TEXT_W, h), title_size=series_size,
                              line=False, **shared)
        top = 60 if label else 0        # the label sits level with the top of the box
        self.title = Title(title, subtitle, box=(TEXT_X, y + top, TEXT_W, h - top),
                           title_size=title_size, **shared)
        for text, px in ((label, 38), (channel, 34)):
            if text_width(text, px, "semibold") > TEXT_W:
                raise ValueError(f"{text!r} is too long for one line")
        self.trail = Trail(parts, current or title, align="left", **shared) if parts else None

    def draw(self, img, t, at=0.0, reveal=2.0, alpha=1.0):
        """Draw the intro at time t onto an RGBA frame, in place.

        at: when it starts, or (start, end). reveal: when the box gets its name.
        """
        if at is None:
            return
        begin = start(at)
        if isinstance(at, tuple):
            alpha *= 1 - during(t, at[1])
        if alpha <= 0 or t < begin:
            return
        c, (x, y, w, h) = self.colors, BOX
        named = during(t, reveal)
        pen = Pen(img, self.scale, alpha)
        if named < 1:
            dotted_box(pen, x, y, w, h, c["border"], 44, 9, alpha=1 - named,
                       drawn=ease((t - begin) / DRAWN))
            pen.text(x + w / 2, y + h / 2, "?", 280, c["text"], "display", "center",
                     alpha=during(t, begin + 0.35) * (1 - during(t, reveal, 0.25)))
        pen.rect(x, y, w, h, self.accent, 44, alpha=named)
        pen.icon(self.icon, x + w / 2, y + h / 2, 250, c["bg"],
                 alpha=0 if reveal is None else during(t, reveal + 0.2))

        # The question has left before the title arrives, so that they never overlap.
        self.question.draw(img, t, at=begin + 0.35, alpha=alpha * (1 - during(t, reveal, 0.3)))
        shown = None if reveal is None else reveal + 0.25
        if self.label:
            pen.faded(during(t, shown), rise(t, shown)).text(
                TEXT_X, y + 22, self.label, 38, self.accent, "semibold")
        self.title.draw(img, t, at=shown, alpha=alpha)
        if self.channel:
            pen.text(x, 120, self.channel, 34, c["dim"], "semibold",
                     alpha=during(t, begin))
        if self.trail:
            self.trail.draw(img, t, at=None if shown is None else shown + 0.3, alpha=alpha)
