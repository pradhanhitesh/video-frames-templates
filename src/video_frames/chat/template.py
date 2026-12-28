"""A chat with an AI assistant: questions type themselves, answers stream in.

    from video_frames.chat import Ask, Chat, Reply

    CHAT = Chat([Ask("Summarize this report"),
                 Reply("Sales grew in every region. Returns fell.")], title="Assistant")

    def scene(fr, t, S, T):
        CHAT.draw(fr.img, t, start=[0.1 * S, 0.5 * S])

Without `start`, each message follows the one before it. Prompt is the input strip
by itself, for a text that is typed but not sent:

    STRIP = Prompt("The bank of the river was", box=(360, 480, 1200))
    STRIP.draw(fr.img, t, typing=0.2 * S)
"""
from dataclasses import dataclass

from ..shared.draw import check_inside, text_width, wrap
from ..shared.pen import Pen
from ..shared.themes import load, mix
from ..shared.timing import during, rise

PAD = 40            # between the panel and its content
HEADER = 84
GAP = 34            # between messages
BUBBLE_X, BUBBLE_Y = 28, 18
BUBBLE_MAX = 0.72   # widest question, relative to the content
AVATAR = 52
STRIP_X, STRIP_Y, BUTTON = 30, 24, 52
FIRST = 0.8         # seconds before the first message starts
SEND = 0.45         # from the last typed character to sending
THINK = 1.0         # dots before an answer
READ = 0.9          # between an answer and the next question
BLINK = 1.0


@dataclass
class Ask:
    text: str


@dataclass
class Reply:
    text: str


class Prompt:
    """
    text: what gets typed.
    hint: grey text shown while the strip is empty.
    box:  (x, y, width). The height fits the text.
    """

    def __init__(self, text, hint="Ask anything", box=(360, 480, 1200), font_size=32,
                 theme="paper", size=(1920, 1080), scale=1):
        self.text, self.hint, self.font_size, self.scale = text, hint, font_size, scale
        self.colors = load(theme)
        self.lh = round(font_size * 1.45)
        self.lines = _wrap(text, font_size, box[2] - 2 * STRIP_X - BUTTON - 20)
        self.box = (*box[:3], max(BUTTON, len(self.lines) * self.lh) + 2 * STRIP_Y)
        check_inside("prompt", self.box, size)

    def seconds(self, cps=22):
        """How long the text takes to type."""
        return len(self.text) / cps

    def draw(self, img, t, at=0.0, typing=0.5, cps=22, alpha=1.0):
        """Draw the strip at time t onto an RGBA frame, in place.

        typing: when the text starts to type itself out; None leaves the strip empty.
        """
        pen = Pen(img, self.scale, during(t, at) * alpha, rise(t, at))
        if pen.alpha <= 0:
            return
        typed = 0 if typing is None or t < typing else int((t - typing) * cps)
        active = typing is not None and t >= typing
        busy = active and typed < len(self.text)
        self._paint(pen, self.lines, typed, active, busy or t % BLINK < BLINK / 2)

    def _paint(self, pen, lines, typed, active, cursor):
        c, size = self.colors, self.font_size
        x, y, w, h = self.box
        pen.panel(x, y, w, h, c["bg"], c["border"], radius=min(38, h / 2), shadow=False)
        by, r = y + h - STRIP_Y - BUTTON / 2, BUTTON / 2
        ready = typed > 0
        pen.circle(x + w - STRIP_Y - r, by, r,
                   c["blue"] if ready else mix(c["bg"], c["dim"], 0.3))
        pen.icon("up", x + w - STRIP_Y - r, by, 30, c["bg"])
        tx, ty = x + STRIP_X, y + (h - max(1, len(lines)) * self.lh) / 2 + self.lh / 2
        end = (tx, ty)
        if not typed:
            pen.text(tx + (8 if active else 0), ty, self.hint, size, c["dim"])
        for i, line in enumerate(lines):
            part = line[:typed]
            if part:
                pen.text(tx, ty + i * self.lh, part, size, c["text"])
                end = (tx + text_width(part, size) + 4, ty + i * self.lh)
            typed -= len(line) + 1          # the space or line break that wrapping removed
        if active and cursor:
            pen.rect(end[0], end[1] - size * 0.6, 3, size * 1.2, c["cursor"])


class Chat:
    """
    messages: Ask and Reply, in order. They must all fit in the box.
    box:      (x, y, width, height) of the panel.
    hint:     grey text in the empty input strip.
    """

    def __init__(self, messages, title="Assistant", hint="Ask anything",
                 box=(260, 90, 1400, 900), font_size=32, theme="paper",
                 size=(1920, 1080), scale=1):
        check_inside(f"chat {title!r}", box, size)
        self.messages, self.title, self.box = list(messages), title, box
        self.font_size, self.scale = font_size, scale
        self.colors = load(theme)
        self.lh = round(font_size * 1.45)
        x, y, w, h = box
        room = w - 2 * PAD
        self._rows = []         # (lines, x, y, width, height) of each message
        top = y + HEADER + PAD
        for m in self.messages:
            if isinstance(m, Ask):
                lines = _wrap(m.text, font_size, room * BUBBLE_MAX - 2 * BUBBLE_X)
                mw = max(text_width(s, font_size) for s in lines) + 2 * BUBBLE_X
                mh = len(lines) * self.lh + 2 * BUBBLE_Y
                self._rows.append((lines, x + w - PAD - mw, top, mw, mh))
            else:
                lines = _wrap(m.text, font_size, room - AVATAR - 24)
                mh = max(AVATAR, len(lines) * self.lh)
                self._rows.append((lines, x + PAD, top, room, mh))
            top += mh + GAP
        # One strip for all questions, as tall as the longest one needs.
        asks = [m.text for m in self.messages if isinstance(m, Ask)] or [""]
        spot = (x + PAD, y, room)
        options = dict(hint=hint, font_size=font_size, theme=theme, size=size, scale=scale)
        self._strips = {a: Prompt(a, box=spot, **options) for a in asks}
        tall = max(s.box[3] for s in self._strips.values())
        need = top + tall + PAD - y
        if need > h:
            raise ValueError(f"chat {title!r} needs a height of {need:.0f}px, the box has "
                             f"{h}px. Use fewer messages, shorter text or a smaller font_size")
        for strip in self._strips.values():
            strip.box = (x + PAD, y + h - PAD - tall, room, tall)

    def schedule(self, start=None, cps=22, wps=7):
        """[(start, shown, end), ...] of every message, in seconds.

        A question is typed from start to shown and then sent. An answer has dots from
        start to shown and is complete at end.
        """
        if start is not None and len(start) != len(self.messages):
            raise ValueError(f"start needs {len(self.messages)} times, one per message, "
                             f"got {len(start)}")
        times, clock = [], FIRST
        for i, m in enumerate(self.messages):
            begin = clock if start is None else start[i]
            if isinstance(m, Ask):
                shown = end = begin + len(m.text) / cps + SEND
                clock = end + 0.4
            else:
                shown = begin + THINK
                end = shown + len(m.text.split()) / wps
                clock = end + READ
            times.append((begin, shown, end))
        return times

    def draw(self, img, t, at=0.0, start=None, cps=22, wps=7, alpha=1.0):
        """Draw the chat at time t onto an RGBA frame, in place.

        start: one time per message: when a question starts to type, or when the dots
               before an answer appear.
        cps:   typing speed, characters per second. wps: words per second of an answer.
        """
        pen = Pen(img, self.scale, during(t, at) * alpha, rise(t, at))
        if pen.alpha <= 0:
            return
        c, size = self.colors, self.font_size
        x, y, w, h = self.box
        pen.panel(x, y, w, h, c["bg"], c["border"], radius=22)
        pen.icon("model", x + PAD + 20, y + HEADER / 2, 40, c["blue"])
        pen.text(x + PAD + 56, y + HEADER / 2, self.title, 30, c["text"], "semibold")
        pen.rect(x + 2, y + HEADER, w - 4, 2, mix(c["bg"], c["rule"], 0.8))

        strip, typed, active = next(iter(self._strips.values())), 0, False
        times = self.schedule(start, cps, wps)
        for m, (begin, shown, _), row in zip(self.messages, times, self._rows):
            if t < begin:
                continue
            if isinstance(m, Reply):
                self._reply(pen, t, begin, shown, wps, row)
            elif t < shown:
                strip, typed, active = self._strips[m.text], int((t - begin) * cps), True
            else:
                self._ask(pen.faded(during(t, shown, 0.3), rise(t, shown, 0.3)), row)
        strip._paint(pen, strip.lines if active else [], typed, active, True)

    def _ask(self, pen, row):
        lines, x, y, w, h = row
        c = self.colors
        pen.rect(x, y, w, h, mix(c["bg"], c["blue"], 0.14), radius=24,
                 corners=(True, True, False, True))
        for i, line in enumerate(lines):
            pen.text(x + BUBBLE_X, y + BUBBLE_Y + (i + 0.5) * self.lh, line,
                     self.font_size, c["text"])

    def _reply(self, pen, t, begin, shown, wps, row):
        lines, x, y, _, _ = row
        c, size, r = self.colors, self.font_size, AVATAR / 2
        here = pen.faded(during(t, begin, 0.3))
        here.circle(x + r, y + r, r, mix(c["bg"], c["blue"], 0.14))
        here.icon("model", x + r, y + r, 32, c["blue"])
        tx = x + AVATAR + 24
        if t < shown:
            for i in range(3):
                # Each dot lights up in turn.
                wave = max(0.0, 1 - abs((t - begin) * 3 % 3 - i - 0.5))
                here.circle(tx + 8 + i * 24, y + r, 7, c["dim"], 0.35 + 0.65 * wave)
            return
        # A single line is centred on the avatar.
        top = y + max(0, AVATAR - len(lines) * self.lh) / 2
        n = 0
        for i, line in enumerate(lines):
            words, done = line.split(" "), ""
            for word in words:
                pen.text(tx + text_width(done, size), top + (i + 0.5) * self.lh, word, size,
                         c["text"], alpha=during(t, shown + n / wps, 0.25))
                done += word + " "
                n += 1


def _wrap(text, size, width):
    return wrap(" ".join(text.split()), size, width)
