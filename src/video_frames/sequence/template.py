"""Messages between systems over time: logins, sessions, tokens, API calls.

    from video_frames.sequence import Actor, Message, Note, Sequence

    LOGIN = Sequence(
        [Actor("app", "Browser", icon="browser"), Actor("api", "API", icon="server")],
        [Message("app", "api", "POST /login"),
         Note("api", "Check password"),
         Message("api", "app", "200 OK + cookie", reply=True)],
    )

    def scene(fr, t, S, T):
        LOGIN.draw(fr.img, t, start=[0.1 * S, 0.4 * S, 0.7 * S])

Messages are numbered from 1, notes included. The newest one is shown in blue.
"""
from dataclasses import dataclass

from ..shared.draw import check_inside, text_width
from ..shared.layout import known
from ..shared.pen import Pen
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, rise
from ..shared.timing import start as first

HEAD, PAD = 84, 36          # actor box height, panel padding
TITLE, LABEL = 28, 24
ROW_MIN, ROW_MAX = 58, 96
TRAVEL = 0.6                # seconds a message takes to cross


@dataclass
class Actor:
    name: str
    title: str
    icon: str | None = None


@dataclass
class Message:
    a: str
    b: str
    text: str
    reply: bool = False         # dashed line
    color: str | None = None    # keeps this colour, such as "red" for an error


@dataclass
class Note:
    """Something one system does by itself."""
    actor: str
    text: str
    color: str | None = None


class Sequence:
    """box: (x, y, width, height) of the panel. Rows spread out to fill it."""

    def __init__(self, actors, messages, box=(120, 90, 1680, 900), theme="paper",
                 size=(1920, 1080), scale=1):
        self.actors, self.messages = list(actors), list(messages)
        self.box, self.scale, self.colors = box, scale, load(theme)
        check_inside("sequence", box, size)
        x, y, w, h = box
        names = [a.name for a in self.actors]
        if len(names) < 2:
            raise ValueError("a sequence needs at least two actors")
        wide = [text_width(a.title, TITLE, "semibold") + 56 + (52 if a.icon else 0)
                for a in self.actors]
        self.head_w = max(wide)
        gap = (w - 2 * PAD - self.head_w) / (len(names) - 1)
        if gap < self.head_w + 24:
            raise ValueError(f"sequence: {len(names)} actors do not fit in {w}px")
        self.x = {n: x + PAD + self.head_w / 2 + i * gap for i, n in enumerate(names)}
        for n, m in enumerate(self.messages, 1):
            for who in ((m.actor,) if isinstance(m, Note) else (m.a, m.b)):
                if who not in self.x:
                    raise ValueError(f"message {n}: no actor named {who!r}")
            room = (2 * min(self.x[m.actor] - x, x + w - self.x[m.actor]) - 40
                    if isinstance(m, Note) else abs(self.x[m.a] - self.x[m.b]) - 40)
            need = text_width(m.text, LABEL, "semibold") + (40 if isinstance(m, Note) else 0)
            if need > room:
                raise ValueError(f"message {n}: {m.text!r} needs {need:.0f}px, "
                                 f"there is room for {room:.0f}px")
        top = y + PAD + HEAD + 24
        self.row = min(ROW_MAX, (y + h - PAD - top) / len(self.messages))
        if self.row < ROW_MIN:
            raise ValueError(f"sequence: {len(self.messages)} messages do not fit in {h}px")
        self.y = [top + self.row * (i + 0.5) + 10 for i in range(len(self.messages))]
        self.bottom = top + self.row * len(self.messages) + 10

    def draw(self, img, t, at=0.0, start=None, pace=1.0, highlight=None, alpha=1.0):
        """Draw the sequence at time t onto an RGBA frame, in place.

        start: one time per message. Default: one every `pace` seconds.
        highlight: {message number: cue}; the others step back.
        """
        c, (x, y, w, _) = self.colors, self.box
        if start is not None and len(start) != len(self.messages):
            raise ValueError(f"start needs {len(self.messages)} times, one per message, "
                             f"got {len(start)}")
        begins = start or [first(at) + 0.9 + i * pace for i in range(len(self.messages))]
        highlight = known(highlight, range(1, len(self.messages) + 1), "message")
        pen = Pen(img, self.scale, during(t, at) * alpha, rise(t, at))
        if pen.alpha <= 0:
            return
        pen.panel(x, y, w, self.bottom + PAD - y, c["bg"], c["border"])
        head_y = y + PAD + HEAD / 2
        for a in self.actors:
            ax = self.x[a.name]
            pen.line([(ax, y + PAD + HEAD), (ax, self.bottom)], 2.5,
                     mix(c["bg"], c["border"], 0.9), dash=(8, 10))
            pen.rect(ax - self.head_w / 2, y + PAD, self.head_w, HEAD, c["bar"], 14)
            pen.rect(ax - self.head_w / 2, y + PAD, self.head_w, HEAD, c["border"], 14, line=2)
            tw = text_width(a.title, TITLE, "semibold")
            left = ax - (tw + (52 if a.icon else 0)) / 2
            if a.icon:
                pen.icon(a.icon, left + 19, head_y, 38, c["blue"])
                left += 52
            pen.text(left, head_y, a.title, TITLE, c["text"], "semibold")

        lit = {n: during(t, cue) for n, cue in highlight.items()}
        strongest = max(lit.values(), default=0)
        for i, (m, my, begin) in enumerate(zip(self.messages, self.y, begins)):
            if t < begin:
                continue
            # Blue while it is the newest message, then neutral.
            later = min((b for b in begins if b > begin), default=None)
            fresh = max(1 - during(t, later), lit.get(i + 1, 0))
            base = c[m.color] if m.color else mix(c["dim"], c["blue"], fresh)
            ink = c[m.color] if m.color else mix(c["text"], c["blue"], fresh)
            p = pen.faded(1 - 0.65 * strongest * (1 - lit.get(i + 1, 0)))
            if isinstance(m, Note):
                show = during(t, begin, 0.4)
                nw, ax = text_width(m.text, LABEL, "semibold") + 40, self.x[m.actor]
                p.rect(ax - nw / 2, my - 22, nw, 44, mix(c["bg"], base, 0.12), 10, show)
                p.rect(ax - nw / 2, my - 22, nw, 44, base, 10, show, line=2)
                p.text(ax, my, m.text, LABEL, ink, "semibold", "center", show)
                continue
            d = 1 if self.x[m.b] > self.x[m.a] else -1
            x0, x1, ly = self.x[m.a] + 8 * d, self.x[m.b] - 8 * d, my + 14
            go = clamp((t - begin) / TRAVEL)
            go = go * go * (3 - 2 * go)
            tip = x0 + (x1 - x0) * go
            if abs(tip - x0) > 22:
                p.line([(x0, ly), (tip - 16 * d, ly)], 3.5, base, dash=(11, 10) if m.reply else None)
                p.arrow(tip, ly, d, 0, base, 20)
            show = during(t, begin + 0.15, 0.35)
            tw, mid = text_width(m.text, LABEL, "semibold"), (x0 + x1) / 2
            p.rect(mid - tw / 2 - 8, my - 30, tw + 16, 34, c["bg"], alpha=show)
            p.text(mid, my - 13, m.text, LABEL, ink, "semibold", "center", show)
