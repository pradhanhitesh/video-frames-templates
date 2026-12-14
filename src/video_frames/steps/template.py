"""Stages that light up in turn: a pipeline strip or a numbered list.

    from video_frames.steps import Step, Steps

    ETL = Steps([Step("Extract", "Read the API"), Step("Transform"), Step("Load")])

    def scene(fr, t, S, T):
        ETL.draw(fr.img, t, start=[0.1 * S, 0.4 * S, 0.7 * S], end=S)

A stage is active from its start until the next one starts, then gets a check.
"""
from dataclasses import dataclass

from ..shared.draw import check_inside, wrap
from ..shared.pen import Pen
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, rise
from ..shared.timing import start as first

R = 38              # circle radius
TITLE, BODY = 30, 24
TITLE_LH, BODY_LH = 40, 34
STAGGER = 0.12


@dataclass
class Step:
    title: str
    body: str = ""
    icon: str | None = None     # default: the step's number


class Steps:
    """
    box:      (x, y, width). Default: centred in the frame.
    vertical: True for a list from top to bottom.
    gap:      space between the rows of a vertical list.
    """

    def __init__(self, steps, box=None, vertical=False, gap=44, accent="blue",
                 theme="paper", size=(1920, 1080), scale=1):
        self.steps = [s if isinstance(s, Step) else Step(s) for s in steps]
        self.vertical, self.scale, self.colors = vertical, scale, load(theme)
        self.accent = self.colors[accent]
        width = box[2] if box else (1000 if vertical else size[0] - 240)
        col = width / len(self.steps)
        room = width - 2 * R - 36 if vertical else col - 28
        if not vertical and col < 2 * R + 40:
            raise ValueError(f"{len(self.steps)} steps do not fit in {width}px")
        self.text = [(wrap(s.title, TITLE, room, "semibold"), wrap(s.body, BODY, room))
                     for s in self.steps]
        heights = [len(a) * TITLE_LH + len(b) * BODY_LH + (4 if b else 0) for a, b in self.text]
        if vertical:
            rows = [max(2 * R, h) for h in heights]
            height = sum(rows) + gap * (len(rows) - 1)
        else:
            height = 2 * R + 26 + max(heights)
        x, y = (box[0], box[1]) if box else ((size[0] - width) / 2, (size[1] - height) / 2)
        self.box = (x, y, width, height)
        check_inside("steps", self.box, size)
        self.spots, top = [], y
        for i, h in enumerate(heights):
            if vertical:
                self.spots.append((x + R, top + R, x + 2 * R + 36,
                                   top + max(0, (2 * R - h) / 2)))
                top += rows[i] + gap
            else:
                cx = x + col * (i + 0.5)
                self.spots.append((cx, y + R, cx, y + 2 * R + 26))

    def draw(self, img, t, at=0.0, start=None, end=None, fail=None, alpha=1.0):
        """Draw the steps at time t onto an RGBA frame, in place.

        start: one time per step. Leave it out to show plain numbers.
        end:   when the last step is done.
        fail:  when the run stops. The step that is active then turns red, and
               later steps never start.
        """
        c = self.colors
        count = len(self.steps)
        if start is not None and len(start) != count:
            raise ValueError(f"start needs {count} times, one per step, got {len(start)}")
        begins = [*(start or [None] * count), end]
        planned, broken, frozen = begins, None, t
        if fail is not None and start is not None:
            broken = max((i for i in range(count) if begins[i] <= fail), default=None)
            begins = [b if b is not None and b <= fail else None for b in begins]
            frozen = min(t, fail)
        red = during(t, fail, 0.35)
        idle = mix(c["dim"], c["bg"], 0.45)
        pens = [Pen(img, self.scale, during(t, at) * during(t, first(at) + i * STAGGER) * alpha,
                    rise(t, first(at) + i * STAGGER)) for i in range(count)]

        for i in range(count - 1):
            (ax, ay, *_), (bx, by, *_) = self.spots[i], self.spots[i + 1]
            m = R + 14
            a, b = ((ax, ay + m), (bx, by - m)) if self.vertical else ((ax + m, ay), (bx - m, by))
            pens[i + 1].line([a, b], 4, mix(idle, c["bg"], 0.4))
            if begins[i] is not None:
                p = clamp((frozen - begins[i]) / max(0.01, planned[i + 1] - begins[i]))
                if p > 0:
                    pens[i + 1].line([a, (a[0] + (b[0] - a[0]) * p, a[1] + (b[1] - a[1]) * p)],
                                     4, mix(mix(self.accent, c["green"], during(t, begins[i + 1])),
                                            c["red"], red if i == broken else 0))

        for i, (pen, step) in enumerate(zip(pens, self.steps)):
            if pen.alpha <= 0:
                continue
            cx, cy, tx, ty = self.spots[i]
            on, done = during(t, begins[i], 0.35), during(t, begins[i + 1], 0.35)
            lost = red if i == broken else 0
            active = on * (1 - done) * (1 - lost)
            if active > 0:
                beat = (t - begins[i]) % 1.6 / 1.6
                pen.circle(cx, cy, R + 4 + 16 * beat, self.accent, 0.35 * active * (1 - beat), 4)
            color = mix(mix(idle, self.accent, on), c["green"], done)
            color = mix(color, c["red"], lost)
            pen.circle(cx, cy, R, mix(c["bg"], color, on))
            pen.circle(cx, cy, R, color, line=3)
            ink = mix(c["dim"], c["bg"], on)
            if step.icon:
                pen.icon(step.icon, cx, cy, 40, ink, 1 - max(done, lost))
            else:
                pen.text(cx, cy, str(i + 1), 32, ink, "semibold", "center",
                         1 - max(done, lost))
            pen.icon("check", cx, cy, 42, c["bg"], done)
            pen.icon("cross", cx, cy, 42, c["bg"], lost)

            align = "left" if self.vertical else "center"
            ahead = 0.55 if start is not None else 1.0      # later steps wait in grey
            strength = ahead + (1 - ahead) * on
            for k, line in enumerate(self.text[i][0]):
                pen.text(tx, ty + TITLE_LH * (k + 0.5), line, TITLE, c["text"], "semibold",
                         align, strength)
            by = ty + TITLE_LH * len(self.text[i][0]) + 4
            for k, line in enumerate(self.text[i][1]):
                pen.text(tx, by + BODY_LH * (k + 0.5), line, BODY, c["dim"], "regular",
                         align, strength)
