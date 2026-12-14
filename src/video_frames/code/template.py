"""An editor window with syntax colours, typing, line focus and edits.

    from video_frames.code import Code

    API = Code('''
    @app.get("/users")
    def users():
        return db.query(User).all()
    ''', lang="python", title="api.py", changes={3: "    return db.query(User).limit(50)"})

    def scene(fr, t, S, T):
        API.draw(fr.img, t, typing=0.0, highlight={3: 0.5 * S}, change={3: 0.7 * S})

Lines are numbered from 1. highlight takes a line or a (first, last) pair.
lang is any Pygments name: python, sql, yaml, javascript, json, bash, docker...
"""
from PIL import Image
from pygments.lexers import get_lexer_by_name
from pygments.token import Token

from ..shared.draw import ImageDraw, Sprite, check_inside, mono
from ..shared.layout import known
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, rise, start
from ..shared.window import BAR, window

PAD_X, PAD_Y = 40, 30
OUT = 0.5           # seconds an old line shows in red before it is replaced
KEEP = 1.4          # seconds a new line stays green
FADED = 0.35        # opacity of lines outside the highlight

# First match wins, so the specific types come before their parents.
STYLES = [
    (Token.Comment, "dim"), (Token.Literal.String, "green"), (Token.Literal.Number, "orange"),
    (Token.Keyword.Constant, "orange"), (Token.Keyword.Type, "cyan"), (Token.Keyword, "magenta"),
    (Token.Name.Function, "blue"), (Token.Name.Class, "yellow"), (Token.Name.Decorator, "yellow"),
    (Token.Name.Builtin, "cyan"), (Token.Name.Tag, "blue"), (Token.Name.Attribute, "yellow"),
    (Token.Operator.Word, "magenta"), (Token.Literal.Scalar, "green"),
]


def _dedent(source):
    lines = source.strip("\n").rstrip().split("\n")
    cut = min((len(s) - len(s.lstrip()) for s in lines if s.strip()), default=0)
    return "\n".join(s[cut:] for s in lines)


def _color(source, lang):
    """The source as one list of (character, colour name) per line."""
    lexer = get_lexer_by_name(lang, stripnl=False, ensurenl=False)
    lines = [[]]
    for token, text in lexer.get_tokens(source):
        color = next((c for kind, c in STYLES if token in kind), "text")
        for ch in text:
            if ch == "\n":
                lines.append([])
            else:
                lines[-1].append((ch, color))
    return lines


class Code:
    """
    changes: {line number: new text}, shown when `change` cues it in draw().
    box:     (x, y, width) to fit the height to the code, or (x, y, width, height).
             Default: centred in the frame.
    """

    def __init__(self, source, lang="python", title="", changes=None, box=None,
                 numbers=True, theme="mocha", font_size=30, line_height=1.5,
                 size=(1920, 1080), scale=1):
        self.title, self.scale, self.size, self.font_size = title, scale, size, font_size
        self.colors = load(theme)
        self.lines = _color(_dedent(source), lang)
        self.changes = {}
        for n, text in (changes or {}).items():
            if not 1 <= n <= len(self.lines):
                raise ValueError(f"changes: there is no line {n}, the code has {len(self.lines)}")
            self.changes[n] = _color(text, lang)[0]
        self.cw, self.lh = round(font_size * 0.602), round(font_size * line_height)
        self.gutter = (len(str(len(self.lines))) + 2) * self.cw if numbers else 0
        fit = BAR + 2 * PAD_Y + len(self.lines) * self.lh
        if box is None:
            box = (120, round((size[1] - fit) / 2), size[0] - 240)
        height = box[3] if len(box) == 4 else fit
        if height < fit:
            raise ValueError(f"code {title!r} needs a height of {fit}px, got {height}px. "
                             "Use a smaller font_size or fewer lines")
        self.box = (*box[:3], height)
        check_inside(f"code {title!r}", self.box, size)
        self.cols = (box[2] - 2 * PAD_X - self.gutter) // self.cw
        for n, line in [*enumerate(self.lines, 1), *self.changes.items()]:
            if len(line) > self.cols:
                raise ValueError(f"code {title!r}: line {n} has {len(line)} characters, "
                                 f"{self.cols} fit at {font_size}px")
        self._chrome = None

    def seconds(self, cps=45):
        """How long the whole text takes to type."""
        return sum(len(line) + 3 for line in self.lines) / cps

    def _label(self, d, rect):
        x, y, w, _ = self.box
        d.text(((x + w / 2) * self.scale, (y + BAR // 2) * self.scale), self.title,
               font=mono(23 * self.scale), fill=self.colors["dim"], anchor="mm")

    def draw(self, img, t, at=0.0, typing=None, cps=45, highlight=None, change=None,
             alpha=1.0):
        """Draw the window at time t onto an RGBA frame, in place.

        typing: when the code starts to type itself out; None shows it at once.
        """
        shown = during(t, at) * alpha
        if shown <= 0:
            return
        s, c = self.scale, self.colors
        total = len(self.lines)
        change = known(change, self.changes, "entry in changes for line")
        focus = [0.0] * (total + 1)
        for key, cue in (highlight or {}).items():
            first, last = key if isinstance(key, tuple) else (key, key)
            if not 1 <= first <= last <= total:
                raise ValueError(f"highlight: no line {key}, the code has {total}")
            for n in range(first, last + 1):
                focus[n] = max(focus[n], during(t, cue))
        strongest = max(focus)

        x, y, w, h = self.box
        body = Image.new("RGB", ((w - 4) * s, total * self.lh * s), c["bg"])
        d = ImageDraw(body)
        font, small = mono(self.font_size * s), mono(round(self.font_size * 0.8) * s)
        left = PAD_X - 2 + self.gutter
        base = self.lh / 2 + self.font_size * 0.36
        budget = None if typing is None else max(0, (t - typing) * cps)
        caret = None

        for n, cells in enumerate(self.lines, 1):
            top = (n - 1) * self.lh
            visible, back = len(cells), c["bg"]
            if budget is not None:
                if budget <= 0 and n > 1:
                    break
                visible = min(visible, int(budget))
                if budget < len(cells) + 3:
                    caret = (visible, n)
                budget -= len(cells) + 3
            if n in change and t >= start(change[n]):
                since = t - start(change[n])
                if since < OUT:
                    back = mix(back, c["red"], 0.28 * clamp(since / 0.2))
                else:
                    cells = self.changes[n]
                    typed = (since - OUT) * cps
                    visible = min(len(cells), int(typed))
                    if typed < len(cells) + 8:
                        caret = (visible, n)
                    ending = OUT + len(cells) / cps + KEEP
                    back = mix(back, c["green"], 0.2 - 0.1 * during(t, start(change[n]) + ending))
            back = mix(back, c["blue"], 0.16 * focus[n])
            if back != c["bg"]:
                d.rectangle((0, top * s, body.width, (top + self.lh) * s - 1), fill=back)
            strength = 1 - (1 - FADED) * strongest * (1 - focus[n])
            row = round((top + base) * s)
            if self.gutter:
                d.text(((left - 2 * self.cw) * s, row), str(n), font=small, anchor="rs",
                       fill=mix(back, c["dim"], 0.6 * strength))
            for i, (ch, color) in enumerate(cells[:visible]):
                if ch != " ":
                    d.text(((left + i * self.cw) * s, row), ch, font=font, anchor="ls",
                           fill=mix(back, c[color], strength))
        if caret:
            cx, cy = left + caret[0] * self.cw, (caret[1] - 1) * self.lh
            inset = (self.lh - self.font_size * 1.2) / 2
            d.rectangle((cx * s, round((cy + inset) * s), (cx + 3) * s - 1,
                         round((cy + self.lh - inset) * s) - 1), fill=c["cursor"])

        if self._chrome is None:
            self._chrome = window(self.size, self.box, c, s, self._label)
        win = self._chrome.copy()
        win.paste(body, ((x + 2) * s, (y + BAR + PAD_Y) * s))
        Sprite(win, 0, 0, s).paste(img, shown, rise(t, at))
