"""Arrangements of several pieces: chats, typed code, flows, loops, tables, charts, networks.

Each function takes the Stage first and can be called on every frame. Positions are middles.
"""
import math
import random

import skia

from .engine import fill, fit, lerp, lines, poly, rounded, seg, settle, slide, stroke, text, width
from .pieces import (GOLD, GREY, INK, KRAFT, NAVY, PINK, RED, SKY, WHITE, card, dot, headline,
                     label, seed_of, sheet, slip, window)


def typed(c, s, x, y, size, font, ink, p):
    """The first part of a text. p from 0 to 1."""
    text(c, s[:round(len(s) * max(0, min(1, p)))], x, y, size, font, ink)


def chat(S, turns, x=960, y=480, w=1200, h=760, at=0.0, gone=None, title="Assistant", rot=-.6,
         prompt="Ask anything", cps=22, size=42):
    """A chat window. turns: [(who, text, start, how), ...] with who "you" or "ai".

    how: "type" writes it letter by letter, "now" shows it at once, "wait" shows three dots.
    """
    if not S.put(window(title, w, h), x, y, rot, at, gone):
        return
    with S.on(x, y, rot, gone) as c:
        if prompt:
            c.drawRRect(rounded(-w / 2 + 40, h / 2 - 112, w - 80, 76, 38), stroke("#9fb0c4", 5))
            text(c, prompt, -w / 2 + 80, h / 2 - 60, 38, "medium", "#5d6b7d")
    top = -h / 2 + 116
    for who, said, start, how in turns:
        rows = ["..."] if how == "wait" else lines(said, "medium", size, w * .72)
        bw = max(width(r, "medium", size) for r in rows) + 64
        bw = max(bw, 150)
        bh = len(rows) * size * 1.32 + 38
        bx = (w / 2 - 36 - bw / 2) if who == "you" else (-w / 2 + 36 + bw / 2)
        by = top + bh / 2
        top += bh + 24
        if S.t < start:
            continue
        a = math.radians(rot)
        px, py = x + bx * math.cos(a) - by * math.sin(a), y + bx * math.sin(a) + by * math.cos(a)
        S.put(slip(round(bw), round(bh), SKY if who == "you" else "#e6ecf1", None,
                   seed_of(said, who)), px, py, rot, start, gone)
        with S.on(px, py, rot, gone) as c:
            if how == "wait":
                for i in range(3):
                    up = 8 * max(0, math.sin((S.t - start) * 5 - i * .8))
                    c.drawCircle(-30 + i * 30, -up, 9, fill("#5d6b7d"))
                continue
            done = 10 ** 6 if how == "now" else int((S.t - start - .3) * cps)
            for i, row in enumerate(rows):
                text(c, row[:max(0, done)], -bw / 2 + 32, -bh / 2 + 19 + size + i * size * 1.32,
                     size, "medium", INK)
                done -= len(row)


def strip(S, s, x=960, y=250, w=1300, at=0.0, typing=None, gone=None, size=48, rot=-.8, cps=16):
    """An input strip in which a question types itself, with a cursor that blinks."""
    if not S.put(slip(w, 130, WHITE, None, seed_of(s)), x, y, rot, at, gone):
        return
    n = len(s) if typing is None else int(max(0, S.t - typing) * cps)
    with S.on(x, y, rot, gone) as c:
        size = fit(s, "medium", size, w - 130)
        text(c, s[:n], -w / 2 + 50, size * .34, size, "medium", INK)
        if n < len(s) or int(S.t * 2) % 2 == 0:
            cx = -w / 2 + 56 + width(s[:n], "medium", size)
            c.drawRect(skia.Rect(cx, -34, cx + 6, 34), fill(RED))


def code(S, rows, x, y, w, h, title, at=0.0, gone=None, lit=(), size=46, rot=-.6, numbers=True,
         cps=26):
    """Lined paper on which code or a log is typed.

    rows: [(text, start, ink), ...]. lit: [(first row, last row, from, to), ...] to mark rows.
    """
    step = size * 1.6
    if not S.put(window(title, w, h, font="mono", ruled=round(step)), x, y, rot, at, gone):
        return
    left = -w / 2 + (110 if numbers else 44)
    with S.on(x, y, rot, gone) as c:
        top = -h / 2 + 84
        for a, b, start, end in lit:
            if start <= S.t < end:
                p = settle(seg(S.t, start, start + .5))
                c.drawRect(skia.Rect(left - 14, top + a * round(step) + 5,
                                     left - 14 + (w / 2 - 20 - left) * p,
                                     top + (b + 1) * round(step) - 4), fill("#ffd76a", .9))
        for i, (row, start, ink) in enumerate(rows):
            base = top + i * round(step) + step * .68
            if numbers:
                text(c, str(i + 1), left - 34, base, size * .74, "mono", "#8793a3", "right")
            typed(c, row, left, base, size, "mono", ink or INK,
                  (S.t - start) * cps / max(1, len(row)))


def flow(S, cards, y, at, gone=None, gold=None, w=430, x0=330, x1=1590):
    """Cards in a row, joined by arrows of string.

    cards: [(title, sub, colour, icon), ...]; at: a time for each; gold: {index: cue}.
    """
    n = len(cards)
    xs = [lerp(x0, x1, i / max(1, n - 1)) for i in range(n)]
    for i in range(1, n):
        S.string([(xs[i - 1] + w / 2, y), (xs[i] - w / 2 - 10, y)], at[i] - .1, gone, .35,
                 arrow=True)
    for i, (title, sub, paper, icon) in enumerate(cards):
        S.put(card(title, sub, paper, icon, w), xs[i], y, (1.2, -1, .8, -1.2)[i % 4], at[i], gone,
              gold=(gold or {}).get(i))


def ring(S, cards, at, gone=None, back=None, gold=None, laps=(), x=960, y=480, dx=430, dy=210,
         w=470, h=180, lap=2.0):
    """Four cards in a loop, clockwise from the top left.

    back: when the arrow from the last to the first is pulled. laps: when a bead goes round.
    """
    spots = [(x - dx, y - dy), (x + dx, y - dy), (x + dx, y + dy), (x - dx, y + dy)]
    left, right, up, down = x - dx, x + dx, y - dy, y + dy
    arrows = [[(left + w / 2, up), (right - w / 2 - 10, up)],
              [(right, up + h / 2), (right, down - h / 2 - 10)],
              [(right - w / 2, down), (left + w / 2 + 10, down)],
              [(left, down - h / 2), (left, up + h / 2 + 10)]]
    for i, line in enumerate(arrows):
        start = at[i + 1] - .1 if i < 3 else back
        if start is not None:
            S.string(line, start, gone, .4, arrow=True)
    for start in laps:
        if gone is None or start + lap < gone:
            S.bead([*spots, spots[0]], start, lap)
    for i, ((title, sub, paper, icon), (cx, cy)) in enumerate(zip(cards, spots)):
        S.put(card(title, sub, paper, icon, w, h, size=50), cx, cy, (-1.2, 1, -.8, 1.2)[i], at[i],
              gone, gold=(gold or {}).get(i))


def table(S, head, rows, at, gone=None, x=960, y=200, widths=(560, 560), row_h=104, size=40,
          marks=None, papers=None):
    """Rows of paper strips under a dark header. y is the middle of the header.

    rows: one tuple of texts per row; "" leaves a cell empty. at: a time per row, or one time.
    marks: {(row, column) or row: (colour, cue)} lays coloured paper over cells.
    """
    total, papers = sum(widths) + 14 * (len(widths) - 1), papers or {}
    lefts, left = [], x - total / 2
    for w in widths:
        lefts.append(left + w / 2)
        left += w + 14
    start = at[0] if isinstance(at, (list, tuple)) else at
    for cx, w, s in zip(lefts, widths, head):
        S.put(_cell(s, w, 78, NAVY, WHITE, size), cx, y, -.3, start, gone)
    for j, row in enumerate(rows):
        when = at[j] if isinstance(at, (list, tuple)) else at + .25 + .12 * j
        cy = y + 78 / 2 + row_h * (j + .5) + 12
        for i, (cx, w, s) in enumerate(zip(lefts, widths, row)):
            if s == "":
                continue
            tilt = ((i * 3 + j * 5) % 5 - 2) * .25
            S.put(_cell(s, w, row_h - 14, papers.get(i, WHITE), INK, size), cx, cy, tilt, when, gone)
            for key in (j, (j, i)):
                if key in (marks or {}):
                    paper, cue = marks[key]
                    a, b = cue if isinstance(cue, tuple) else (cue, math.inf)
                    if a <= S.t < b:
                        S.put(_cell(s, w, row_h - 8, paper, WHITE if paper == RED else INK, size),
                              cx, cy, tilt, a, gone)


def _cell(s, w, h, paper, ink, size):
    return card(s, "", paper, None, round(w), round(h), ink, size)


def bars(S, items, at, gone=None, x=960, base=830, h=480, w=190, gap=110, top=100, unit="%",
         gold=None):
    """Paper bars that grow. items: [(name, value, colour), ...]; at: one time, or one per bar."""
    n = len(items)
    left = x - ((n - 1) * (w + gap)) / 2
    S.put(slip(n * (w + gap) + 60, 14, WHITE, None, n), x, base + 6, 0,
          at[0] if isinstance(at, (list, tuple)) else at, gone)
    for i, (name, value, paper) in enumerate(items):
        start = at[i] if isinstance(at, (list, tuple)) else at + .2 + .15 * i
        if not S.there(start, gone):
            continue
        cx, tall = left + i * (w + gap), max(10, h * value / top)
        p = settle(seg(S.t, start, start + .7))
        with S.on(cx, base, 0, gone) as c:
            c.save()
            c.clipRect(skia.Rect(-w, -tall * p - 30, w, 0))
            slip(w, round(tall), paper, None, i + 40).draw(c, 0, tall / 2 - tall * p)
            c.restore()
        S.put(label(f"{value}{unit}", 46, GOLD if i == gold else WHITE), cx, base - tall * p - 56,
              (-2, 2)[i % 2], start, gone)
        S.put(label(name, 42), cx, base + 62, (1, -1.5)[i % 2], start, gone)


def curve(S, values, at, gone=None, x=960, y=470, w=1200, h=560, seconds=5.0, across="", up=""):
    """A string laid through values from left to right, with a pin at each."""
    hi = max(values)
    points = [(x - w / 2 + i * w / (len(values) - 1), y + h / 2 - v / hi * h)
              for i, v in enumerate(values)]
    corner = [(x - w / 2 - 40, y - h / 2 - 20), (x - w / 2 - 40, y + h / 2 + 40),
              (x + w / 2 + 30, y + h / 2 + 40)]
    S.string(corner[:2], at, gone, .3, 6, WHITE, pins=False)
    S.string(corner[1:], at, gone, .3, 6, WHITE, pins=False)
    if across:
        S.put(label(across, 38), x, y + h / 2 + 88, -.6, at + .3, gone)
    if up:
        S.put(label(up, 38), x - w / 2 - 40, y - h / 2 - 62, -2, at + .3, gone)
    step = seconds / (len(values) - 1)
    for i, (a, b) in enumerate(zip(points, points[1:])):
        S.string([a, b], at + .6 + i * step, gone, step, 9, pins=False)
    for i, (px, py) in enumerate(points):
        S.put(dot((SKY, PINK, WHITE)[i % 3]), px, py, 0, at + .6 + i * step, gone)


NET_X, NET_Y = 1500, 620


def network(S, layers, at, gone=None, x=960, y=450, answers=None, scores=None, passes=(),
            errors=(), seconds=2.4, w=NET_X, h=NET_Y):
    """A neural network of paper dots on threads.

    layers:  [(name, dots), ...]. answers: names for the last layer. scores: {name: (text, time)}.
    passes:  times, or (time, seconds), at which a signal runs from left to right.
    errors:  the same, for a red signal that runs from right to left.
    """
    if not S.there(at, gone):
        return
    n = len(layers)
    xs = [x - w / 2 + w * i / (n - 1) for i in range(n)]
    nodes = [[(xs[i], y - h / 2 + h * (j + .5) / k) for j in range(k)]
             for i, (_, k) in enumerate(layers)]
    r = random.Random(8)
    glow = [[r.random() for _ in layer] for layer in nodes]
    with S.on(0, 0, 0, gone) as c:
        for i in range(n - 1):
            p = slide(seg(S.t, at + .2 * i, at + .2 * i + .5))
            for a in nodes[i]:
                for b in nodes[i + 1]:
                    c.drawLine(*a, lerp(a[0], b[0], p), lerp(a[1], b[1], p),
                               stroke("#d5efe4", 2, .34))
        for kind, runs in (("pass", passes), ("error", errors)):
            for run in runs:
                start, length = run if isinstance(run, tuple) else (run, seconds)
                where = (S.t - start) / length * (n - 1)
                if not 0 <= where < n - 1:
                    continue
                i = int(where)
                f = where - i
                k = i if kind == "pass" else n - 2 - i
                for ai, a in enumerate(nodes[k]):
                    for bi, b in enumerate(nodes[k + 1]):
                        if (ai * 7 + bi * 5 + k) % 4:
                            continue
                        p, q = (a, b) if kind == "pass" else (b, a)
                        c.drawLine(lerp(p[0], q[0], max(0, f - .4)), lerp(p[1], q[1], max(0, f - .4)),
                                   lerp(p[0], q[0], f), lerp(p[1], q[1], f),
                                   stroke(GOLD if kind == "pass" else RED, 7))
    for i, (name, _) in enumerate(layers):
        heat = 0
        for run in passes:
            start, length = run if isinstance(run, tuple) else (run, seconds)
            here = start + length * i / (n - 1)
            if here <= S.t:
                heat = max(0, 1 - max(0, S.t - here - .5) / 3)
        for j, (nx, ny) in enumerate(nodes[i]):
            lit = heat * glow[i][j] > .38
            S.put(dot(GOLD if lit else WHITE, 27), nx, ny, 0, at + .2 * i, gone)
        S.put(label(name, 40, NAVY, WHITE), xs[i], y + h / 2 + 62, (-1, 1.4)[i % 2], at + .2 * i, gone)
    for j, name in enumerate(answers or []):
        nx, ny = nodes[-1][j]
        S.put(label(name, 44), nx + 60 + width(name, "bold", 44) / 2, ny, (1, -1)[j % 2],
              at + .2 * n, gone)
        if scores and name in scores:
            s, when = scores[name]
            S.put(label(s, 46, GOLD if j == 0 else GREY), nx + 150 + width(name, "bold", 44) + 40, ny,
                  -2, when, gone)


def arcs(S, words, target, weights, at, gone=None, y=640, size=54, x0=130, x1=1790, reveal=None,
         paper=WHITE):
    """A sentence, and strings from one word back to the others; more weight, thicker string.

    weights: {index: share from 0 to 1}. reveal: {index: time}, default all at once after at.
    """
    pad, gap = 24, 20
    ws = [width(w, "bold", size) + 2 * pad for w in words]
    gap = min(gap, (x1 - x0 - sum(ws)) / max(1, len(ws) - 1))
    left, xs = (x0 + x1 - sum(ws) - gap * (len(ws) - 1)) / 2, []
    for w in ws:
        xs.append(left + w / 2)
        left += w + gap
    for i, share in weights.items():
        when = (reveal or {}).get(i, at + 1.0 + .15 * i)
        reach = xs[target] - xs[i]
        S.string([(xs[target], y - 56), (xs[i], y - 56)], when, gone, .6, max(3, share * 44),
                 RED if share > .2 else "#e9b8a8", sag=-min(210, 40 + reach * .16), pins=False)
        S.put(label(f"{round(share * 100)}%", 40 if share > .2 else 32, GOLD if share > .2 else GREY),
              xs[i], y + 98, (-2, 2)[i % 2], when + .4, gone)
    for i, w in enumerate(words):
        S.put(label(w, size, GOLD if i == target else paper, INK, pad), xs[i], y, (-1.2, 1, -.6)[i % 3],
              at + .08 * i, gone)
    return xs


def desk(S, blocks, limit, x=960, y=470, w=1120, h=640, at=0.0, gone=None, title="", sub=""):
    """A desk seen from above that fills up with sheets, from the bottom.

    blocks: [(text, share of the desk, colour, start, end), ...]; end None keeps it.
    limit:  height of the desk as a share. Sheets above it stick out over the edge.
    """
    S.put(sheet(w, h, "#8a5a3a", title, sub, WHITE), x, y, 0, at, gone)
    floor = y + h / 2 - 24
    room = (h - 130) / limit
    for text_, share, paper, start, end in blocks:
        tall = max(56, share * room)
        # Sheets that were taken away let the ones above them come down.
        if S.t >= start:
            left = None if end is None else end
            stop = gone if left is None else left
            drop = 0 if left is None else slide(seg(S.t, left - .1, left + .5))
            S.put(card(text_, "", paper, None, w - 90, round(tall - 8), size=42), x,
                  floor - tall / 2, (.5, -.5)[seed_of(text_) % 2], start, stop,
                  sweep=(2300, 0) if left is not None else (-2300, 0))
            floor -= tall * (1 - drop)


def _stripes(c):
    for i in range(6):
        left = -180 + i * 66
        c.drawPath(poly([(left, 26), (left + 30, -26), (left + 62, -26), (left + 32, 26)]),
                   fill(RED))


def gate(S, x, y, at, gone=None, raised=None):
    """A barrier with red stripes. raised: when it opens."""
    if not S.put(slip(46, 210, NAVY, None, 60), x - 170, y + 30, 0, at, gone):
        return
    up = -62 * settle(seg(S.t, raised, raised + .6)) if raised is not None else 0
    p = settle(seg(S.t, at, at + .35))
    with S.on(x - 170, y - 30, up, gone) as c:
        slip(380, 50, WHITE, _stripes, 61).draw(c, 180, 0, 0, 1 + .14 * (1 - p), 1 - p)
    S.put(dot(GOLD, 20), x - 170, y - 30, 0, at, gone)


def hatch(S, x, y, at, gone=None, opened=None, sign="API", sign_at=None, gold=None):
    """A counter in a brick wall. opened: when its shutter goes up. sign_at: when the sign is hung.

    The opening is 420 wide and 230 high with its middle at x, y + 40.
    """
    if not S.put(slip(760, 560, "#b9674a", _bricks, 62), x, y, 0, at, gone):
        return
    S.put(slip(460, 270, INK, None, 63), x, y + 40, 0, at, gone)
    up = settle(seg(S.t, opened, opened + .5)) if opened is not None else 0
    with S.on(x, y + 40, 0, gone) as c:
        c.clipRect(skia.Rect(-210, -115, 210, 115))
        c.drawRect(skia.Rect(-210, -115, 210, 115), fill("#ffe2a0"))
        c.translate(0, -205 * up)
        slip(420, 230, "#9fb0bb", _slats, 64).draw(c, 0, 0)
    S.put(slip(540, 40, KRAFT, None, 65), x, y + 190, 0, at, gone)
    if sign:
        S.put(headline(sign, 84, WHITE), x, y - 190, -2, at if sign_at is None else sign_at, gone,
              gold=gold)


def _bricks(c):
    for j in range(12):
        for i in range(-5, 6):
            left = i * 96 + (48 if j % 2 else 0)
            c.drawRect(skia.Rect(left, -280 + j * 48, left + 96, -232 + j * 48),
                       stroke("#e0a68c", 4, .55))


def _slats(c):
    for y in range(-92, 115, 23):
        c.drawLine(-210, y, 210, y, stroke("#6f808c", 4))


__all__ = ["arcs", "bars", "chat", "code", "curve", "desk", "flow", "gate", "hatch", "network", "ring",
           "strip", "table", "typed"]
