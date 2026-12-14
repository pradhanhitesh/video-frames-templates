"""A terminal window for frame-by-frame video rendering with Pillow.

Every frame is a pure function of the time ``t``: nothing carries over between
calls, so any frame can be drawn on its own and scenes can render in parallel.

    from video_frames.terminal import Terminal, Cmd, Out

    TERM = Terminal(title="ops@control-1: ~")

    def scene(fr, t, S, T):
        TERM.draw(fr.img, t, [
            Cmd("kubectl get nodes", at=0.0),
            Out("control-1   ", ("Ready", "green")),
            Cmd("curl -I https://registry.internal/v2/", at=0.8 * S),
            Out(("HTTP/2 200", "green")),
        ])

All sizes are in 1080p pixels. ``scale=2`` redraws the same layout at 4K.
"""
from __future__ import annotations

import random
import re
from dataclasses import dataclass

from PIL import Image

from ..shared.draw import ImageDraw, mono
from ..shared.themes import load, mix
from ..shared.timing import ease
from ..shared.window import BAR, window

FADE = 0.18         # seconds for an output line to fade in
ENTER = 0.35        # pause between the last keystroke and the first output line
STAGGER = 0.07      # gap between consecutive output lines
THINK = 0.6         # pause between the last output line and the next command
BLINK = 1.06        # cursor blink period


class Cmd:
    """A prompt whose command types itself out. Cmd("") is an idle prompt.

    at:  start time in seconds; default is shortly after the previous line.
    cps: typing speed, characters per second.
    """

    def __init__(self, text, at=None, cps=22):
        self.text, self.at, self.cps = text, at, cps


class Out:
    """One output line. Parts are strings or (string, colour name) tuples."""

    def __init__(self, *parts, at=None):
        self.parts, self.at = parts, at


@dataclass
class _Line:
    cells: list     # [(char, colour name, bold)]
    start: float
    keys: list      # time each typed character appears; empty for output
    lead: int       # number of prompt cells, shown immediately
    end: float
    typed: bool     # a command line, as opposed to output


def _highlight(cmd):
    """Bold command names, coloured flags and quoted strings."""
    cells, first = [], True
    for tok in re.findall(r"\s+|\"[^\"]*\"?|'[^']*'?|[|;&]+|[^\s|;&\"']+", cmd):
        if tok.isspace():
            style = ("text", False)
        elif tok[0] in "|;&":
            style, first = ("dim", False), True
        elif first:
            style, first = ("green", True), False
        elif tok[0] in "\"'":
            style = ("yellow", False)
        elif tok[0] == "-":
            style = ("cyan", False)
        else:
            style = ("text", False)
        cells += [(c, *style) for c in tok]
    return cells


class Terminal:
    """
    size:   frame size in 1080p pixels.
    box:    (x, y, w, h) of the window; default is centred with safe margins.
    status: optional (left, right) text for a bottom status bar.
    """

    STATUS, PAD_X, PAD_Y = 46, 48, 34

    def __init__(self, title="", status=None, size=(1920, 1080), box=None,
                 theme="mocha", scale=1, font_size=32, line_height=1.5,
                 prompt=(("~ ", "blue"), ("❯ ", "magenta"))):
        self.title, self.status, self.size, self.scale = title, status, size, scale
        self.box = box or (120, 90, size[0] - 240, size[1] - 180)
        self.colors = load(theme)
        self.prompt = [(c, col, True) for text, col in prompt for c in text]
        self.font_size = font_size
        # The character grid is fixed in 1080p pixels, so wrapping and cursor
        # positions are identical at every scale.
        self.cw = round(font_size * 0.602)
        self.lh = round(font_size * line_height)
        x, y, w, h = self.box
        top = BAR + self.PAD_Y
        bottom = self.PAD_Y + (self.STATUS if status else 0)
        self.cols = (w - 2 * self.PAD_X) // self.cw
        self.rows = (h - top - bottom) // self.lh
        if self.cols < 10 or self.rows < 1:
            raise ValueError(f"box {self.box} is too small for {font_size}px text")
        self.body = (x + self.PAD_X, y + top, self.cols * self.cw, self.rows * self.lh)
        self._chrome = None

    # -- timing ------------------------------------------------------------

    def schedule(self, script):
        """Resolve every line's start and end time."""
        lines, clock, prev = [], 0.0, None
        for i, item in enumerate(script):
            if isinstance(item, Cmd):
                start = item.at if item.at is not None else clock + (THINK if prev else 0)
                # Uneven but repeatable keystrokes: the seed depends on the text.
                rnd = random.Random(f"{i}:{item.text}")
                keys, k = [], start + 0.25
                for ch in item.text:
                    keys.append(k)
                    k += rnd.uniform(0.6, 1.4) * (1.5 if ch == " " else 1) / item.cps
                end = keys[-1] if keys else start
                cells = self.prompt + _highlight(item.text)
                lines.append(_Line(cells, start, keys, len(self.prompt), end, True))
            else:
                gap = ENTER if isinstance(prev, Cmd) else STAGGER
                start = item.at if item.at is not None else clock + gap
                cells = []
                for part in item.parts:
                    text, col = (part, "text") if isinstance(part, str) else part
                    cells += [(c, col, False) for c in text]
                lines.append(_Line(cells, start, [], 0, start, False))
            clock, prev = lines[-1].end, item
        return lines

    def duration(self, script):
        """Seconds until the last line has fully appeared."""
        return max((ln.end for ln in self.schedule(script)), default=0) + FADE

    # -- drawing -----------------------------------------------------------

    def _font(self, size, bold=False):
        return mono(size * self.scale, bold)

    def chrome(self):
        """The empty window on a transparent full frame. Drawn once, then reused."""
        if self._chrome is None:
            self._chrome = window(self.size, self.box, self.colors, self.scale, self._labels)
        return self._chrome

    def _labels(self, d, rect):
        s, c = self.scale, self.colors
        x, y, w, h = self.box
        d.text(((x + w / 2) * s, (y + BAR // 2) * s), self.title, font=self._font(23),
               fill=c["dim"], anchor="mm")
        if self.status:
            sy = y + h - self.STATUS
            rect(x, sy, x + w, y + h, c["bar"])
            rect(x, sy, x + w, sy + 2, mix(c["bar"], c["border"], 0.6))
            left, right = self.status
            ty = (sy + self.STATUS / 2) * s
            d.text(((x + self.PAD_X) * s, ty), left, font=self._font(21, True),
                   fill=c["blue"], anchor="lm")
            d.text(((x + w - self.PAD_X) * s, ty), right, font=self._font(21),
                   fill=c["dim"], anchor="rm")

    def draw(self, img, t, script, alpha=1.0):
        """Composite the window at time t onto an RGBA frame, in place."""
        if alpha <= 0:
            return
        s, c = self.scale, self.colors
        bx, by, bw, bh = self.body
        lines = [ln for ln in self.schedule(script) if ln.start <= t]

        # Lay out rows. Long lines wrap at the last column, like a terminal.
        rows, used, cursor = [], 0.0, None
        for ln in lines:
            p = 1.0 if ln.typed else ease((t - ln.start) / FADE)
            shown = ln.lead + sum(k <= t for k in ln.keys) if ln.typed else len(ln.cells)
            cells = ln.cells[:shown]
            # A typed line also needs a cell for the cursor after its last character.
            need = shown + (1 if ln.typed and ln is lines[-1] else 0)
            n = max(1, -(-need // self.cols))
            if ln.typed and ln is lines[-1]:
                typing = bool(ln.keys) and ln.keys[0] <= t <= ln.end + 0.3
                if typing or ((t - ln.end) % BLINK) < BLINK / 2:
                    cursor = (shown % self.cols, len(rows) + shown // self.cols)
            for i in range(n):
                rows.append((cells[i * self.cols:(i + 1) * self.cols], p))
            used += n if ln.typed else n * p

        body = Image.new("RGB", (bw * s, bh * s), c["bg"])
        d = ImageDraw(body)
        scroll = max(0.0, used - self.rows) * self.lh
        base = self.lh / 2 + self.font_size * 0.36     # baseline inside a row
        fonts = self._font(self.font_size), self._font(self.font_size, True)
        for r, (cells, p) in enumerate(rows):
            ry = r * self.lh - scroll
            if ry <= -self.lh or ry >= bh:
                continue
            for col, (ch, color, bold) in enumerate(cells):
                if ch != " ":
                    d.text((col * self.cw * s, round((ry + base) * s)), ch,
                           font=fonts[bold], fill=mix(c["bg"], c[color], p), anchor="ls")
        if cursor:
            cx, cy = cursor[0] * self.cw, cursor[1] * self.lh - scroll
            inset = (self.lh - self.font_size * 1.2) / 2
            d.rectangle((cx * s, round((cy + inset) * s), (cx + self.cw) * s - 1,
                         round((cy + self.lh - inset) * s) - 1), fill=c["cursor"])

        win = self.chrome().copy()
        win.paste(body, (bx * s, by * s))
        if alpha < 1:
            win.putalpha(win.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(win)
