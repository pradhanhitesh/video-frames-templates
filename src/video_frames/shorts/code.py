"""The flat half of the look: an editor, a terminal, and a grid of servers with their queues."""
import math

import skia

from pygments.lexers import get_lexer_by_name
from pygments.token import Comment, Keyword, Name, Number, Operator, String

from ..cuttingmat.engine import fill, fit, rounded, settle, seg, width
from .look import (AMBER, BLUE, CODE, EDGE, GREEN, HEAD, LEFT, MUTED, PANEL, ROOM, WHITE,
                   enter, mix, panel, words)

INKS = [(Comment, MUTED), (Keyword, BLUE), (Name.Builtin, BLUE), (Name.Function, BLUE),
        (Number, AMBER), (String, AMBER), (Operator, MUTED)]
BAR = 76                # height of the title bar


def editor(S, source, y, title="", lang="python", at=0.0, gone=None, cps=None, lit=(), size=52,
           pictures=None):
    """A window with code in it. Returns where it ends.

    cps:      type it at this many characters a second; None shows it at once.
    lit:      [(row, from, to), ...] marks rows, counted from 1.
    pictures: {"@": draw} draws a picture in place of a character, such as a flag that not every
              computer has in its fonts. draw(c, x, y, w) gets the left end, middle and width.
    """
    rows = source.strip("\n").split("\n")
    longest = max(rows, key=len)
    size = fit(longest, CODE, size, ROOM - 72, 30)
    step, em = size * 1.7, width("m", CODE, size)
    h = BAR + step * len(rows) + 50
    a = S.shown(at, gone)
    if not a:
        return y + h
    c = S.c
    _window(c, y, h, title, lang, a)
    for row, start, end in lit:
        if not 1 <= row <= len(rows):
            raise ValueError(f"lit row {row}, but the code has {len(rows)}")
        if start <= S.t < end:
            p = enter(S.t, start)
            c.drawRect(_rect(LEFT + 2, y + BAR + 25 + (row - 1) * step, (ROOM - 4) * p, step),
                       fill(GREEN, .13))
            c.drawRect(_rect(LEFT + 2, y + BAR + 25 + (row - 1) * step, 7, step), fill(GREEN))
    typed = math.inf if cps is None else max(0, S.t - at) * cps
    row, col, n = 0, 0, 0
    for token, s in get_lexer_by_name(lang, stripnl=False).get_tokens("\n".join(rows)):
        ink = next((k for kind, k in INKS if token in kind), WHITE)
        for ch in s:
            if ch == "\n":
                row, col = row + 1, 0
                continue
            n += 1
            if n > typed:
                break
            x, base = LEFT + 36 + col * em, y + BAR + 25 + row * step + step * .66
            if pictures and ch in pictures:
                c.save()
                pictures[ch](c, x + em * .1, base - size * .35, em * 1.8)
                c.restore()
                col += 1        # as wide as two letters
            else:
                words(c, ch, x, base, size, CODE, ink, a=a)
            col += 1
    return y + h


def terminal(S, lines, y, title="", rows=None, at=0.0, gone=None, cps=30, size=46):
    """A window in which commands are typed and answer. Returns where it ends.

    lines: [(text, time), ...] or [(text, time, colour), ...]. What starts with "$ " or "# " is
    typed, the rest appears at once.
    rows:  how many lines fit in the window; older ones scroll away. None makes room for all.
    """
    rows = rows or len(lines)
    size = fit(max((ln[0] for ln in lines), key=len), CODE, size, ROOM - 72, 30)
    step = size * 1.6
    h = BAR + step * rows + 46
    a = S.shown(at, gone)
    if not a:
        return y + h
    _window(S.c, y, h, title, "", a)
    now = [ln for ln in lines if S.t >= ln[1]][-rows:]
    for i, (s, start, *ink) in enumerate(now):
        base, command = y + BAR + 23 + i * step + step * .66, s[:2] in ("$ ", "# ")
        if command:
            words(S.c, s[0], LEFT + 36, base, size, CODE, GREEN, a=a)
            n = len(s) if start <= 0 else 2 + int((S.t - start) * cps)
            s = "  " + s[2:n]
        words(S.c, s, LEFT + 36, base, size, CODE, ink[0] if ink else WHITE if command else MUTED, a=a)
    return y + h


def _window(c, y, h, title, corner, a):
    panel(c, LEFT, y, ROOM, h, a=a)
    c.drawRect(_rect(LEFT + 1, y + BAR, ROOM - 2, 2), fill(EDGE, a))
    words(c, title, LEFT + 36, y + 49, 30, CODE, MUTED, a=a)
    words(c, corner, LEFT + ROOM - 36, y + 49, 30, CODE, MUTED, "right", a)


def servers(S, queues, y, asked=None, best=None, at=0.0, gone=None, columns=5, name="s", h=240):
    """Cards that hide how long each queue is. Returns where they end.

    asked: {number: time} turns a card over, counted from 1. The others step back.
    best:  (number, time) marks the one that wins.
    """
    asked = asked or {}
    wrong = [n for n in [*asked, *([best[0]] if best else [])] if not 1 <= n <= len(queues)]
    if wrong:
        raise ValueError(f"no server {wrong[0]}, there are {len(queues)}")
    gap, count = 18, math.ceil(len(queues) / columns)
    w = (ROOM - gap * (columns - 1)) / columns
    shown, c = S.shown(at, gone), S.c
    back = enter(S.t, min(asked.values())) if asked else 0
    for i, queue in enumerate(queues):
        n = i + 1
        x, top = LEFT + i % columns * (w + gap), y + i // columns * (h + gap)
        open_ = enter(S.t, asked[n], .5) if n in asked else 0
        win = enter(S.t, best[1]) if best and best[0] == n else 0
        a = shown * (1 if n in asked else 1 - .62 * back)
        if not a:
            continue
        if win:
            c.drawRRect(rounded(x, top, w, h, 20), fill(GREEN, .30 * win * a, blur=26))
        panel(c, x, top, w, h, mix(PANEL, "#12291f", win), mix(EDGE, GREEN, win), a=a)
        words(c, f"{name}{n}", x + 20, top + 42, 30, CODE, MUTED, a=a)
        if open_ < .5:
            words(c, "?", x + w / 2, top + h * .66, 84, HEAD, MUTED, "center", a * (1 - 2 * open_))
        else:
            bar = min(20, (h - 84) / max(queue, 1) - 5)
            for k in range(queue):
                grow = settle(seg(S.t, asked[n] + .2 + .04 * k, asked[n] + .4 + .04 * k))
                c.drawRRect(rounded(x + 20, top + h - 20 - (k + 1) * (bar + 5) + 5, (w - 40) * grow,
                                    bar, 4), fill(mix(AMBER, GREEN, win), a))
    return y + count * (h + gap) - gap


def _rect(x, y, w, h):
    return skia.Rect(x, y, x + w, y + h)
