"""Boxes joined by dotted lines that grow from one box to the next.

    from video_frames.diagram import Diagram, Link, Node

    MAP = Diagram(
        nodes=[Node("worker", "worker-1", "10.20.0.11", icon="server", pos=(0, 0)),
               Node("registry", "Registry", icon="lock", pos=(1, 0))],
        links=[Link("worker", "registry", "TLS", icon="lock")],
    )

    def scene(fr, t, S, T):
        MAP.draw(fr.img, t, at={"registry": 0.4 * S, "worker>registry": 0.5 * S},
                 highlight={"registry": 0.8 * S})

Boxes can carry a state, for workflows such as Argo:

    MAP.draw(fr.img, t, status={"worker": [(0, "pending"), (1, "running"), (3, "failed"),
                                           (4, "running"), (6, "succeeded")]})

Events can travel along a line; travel() says how long one takes:

    MAP.draw(fr.img, t, send={"worker>registry": [2.0, 2.4, 2.8]})

pos is (column, row) on a grid that fills the box; fractions such as 0.5 work.
Links follow their boxes. A layout that overlaps raises an error when the
Diagram is created, before any frame is rendered.
"""
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations
from math import hypot

from PIL import Image

from ..card import Card
from ..shared.draw import ImageDraw, Sprite, panel, sans, text_width, tinted
from ..shared.icons import icon as icon_mask
from ..shared.layout import known, overlap
from ..shared.pen import Pen, length, partial
from ..shared.status import STATES, badge, check, state_at
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, rise

DOT, SPACING = 3.2, 13      # dot radius and distance between dots
GAP = 8                     # between a line and the box it touches
ARROW = 18                  # arrowhead length
MIN_LINK = 60               # shortest readable line
SPEED = 900                 # pixels a line grows per second
EVENT_SPEED = 520           # pixels an event travels per second
STAGGER = 0.15              # between boxes that have no cue of their own
LABEL_SIZE, LABEL_H = 24, 48
PORT = 34                   # offset between lines of different colours on one side
DIMMED = 0.4


@dataclass
class Node:
    name: str
    title: str
    body: str = ""
    icon: str | None = None
    pos: tuple = (0, 0)
    accent: str = "blue"


@dataclass
class Link:
    a: str
    b: str
    label: str = ""
    icon: str | None = None
    color: str | None = None    # default: neutral grey

    @property
    def key(self):
        return f"{self.a}>{self.b}"


@lru_cache(maxsize=8)
def _dot(scale):
    r = DOT * scale
    n = int(2 * r) + 3
    big = Image.new("L", (n * 8, n * 8), 0)
    c = n * 4
    ImageDraw(big).ellipse((c - r * 8, c - r * 8, c + r * 8, c + r * 8), fill=255)
    return big.resize((n, n), Image.LANCZOS)


class Diagram:
    """
    box:        (x, y, width, height) that the grid of boxes fills.
    node_width: width of every box; default fits the longest text.
    node_pad:   space above and below the text in a box.
    """

    def __init__(self, nodes, links=(), box=(120, 120, 1680, 840), node_width=None,
                 theme="paper", size=(1920, 1080), scale=1, node_pad=30):
        self.scale, self.links, self.colors = scale, list(links), load(theme)
        self.names = [n.name for n in nodes]
        if len(set(self.names)) < len(nodes):
            raise ValueError("two nodes share a name")
        for ln in self.links:
            for end in (ln.a, ln.b):
                if end not in self.names:
                    raise ValueError(f"link {ln.key}: no node named {end!r}")

        width = node_width or max(Card.natural_width(n.title, n.body, n.icon) for n in nodes)
        x, y, w, h = box
        cols = max(n.pos[0] for n in nodes)
        rows = max(n.pos[1] for n in nodes)

        def make(n, height=None):
            cx = (x + width / 2 + n.pos[0] * (w - width) / cols) if cols else x + w / 2
            cy = y + h / 2
            if height and rows:
                cy = y + height / 2 + n.pos[1] * (h - height) / rows
            spot = (round(cx - width / 2), round(cy - (height or 0) / 2), width)
            return Card(n.title, n.body, n.icon, box=spot + ((height,) if height else ()),
                        accent=n.accent, theme=theme, valign="middle", pad_y=node_pad,
                        size=size, scale=scale)

        height = max(make(n).box[3] for n in nodes)
        self.cards = {n.name: make(n, height) for n in nodes}
        for a, b in combinations(self.names, 2):
            if overlap(self.cards[a].box, self.cards[b].box, 12):
                raise ValueError(f"nodes {a!r} and {b!r} overlap. Use a larger box, a "
                                 f"smaller node_width (now {width}px) or other positions")
        self.paths = {ln.key: self._route(ln) for ln in self.links}
        if len(self.paths) < len(self.links):
            raise ValueError("two links join the same nodes in the same direction")
        self._check_lines()
        self._labels = self._place_labels()
        self._full = {}

    # -- layout ------------------------------------------------------------

    def _route(self, ln):
        """Corner points from one box to the other, with right angles only."""
        ax, ay, aw, ah = self.cards[ln.a].box
        bx, by, bw, bh = self.cards[ln.b].box
        acx, acy, bcx, bcy = ax + aw / 2, ay + ah / 2, bx + bw / 2, by + bh / 2
        across = max(bx - ax - aw, ax - bx - bw)
        down = max(by - ay - ah, ay - by - bh)
        if across < MIN_LINK and down < MIN_LINK:
            raise ValueError(f"link {ln.key}: only {max(across, down):.0f}px between the "
                             f"boxes, a line needs {MIN_LINK}px")
        if across >= MIN_LINK:
            d = 1 if bx > ax else -1
            p, q = acx + d * (aw / 2 + GAP), bcx - d * (bw / 2 + GAP)
            m = (p + q) / 2
            ya = acy + self._port(ln, ln.a, "x", d, bcy - acy)
            yb = bcy + self._port(ln, ln.b, "x", -d, acy - bcy)
            path = [(p, ya), (m, ya), (m, yb), (q, yb)]
        else:
            d = 1 if by > ay else -1
            p, q = acy + d * (ah / 2 + GAP), bcy - d * (bh / 2 + GAP)
            m = (p + q) / 2
            xa = acx + self._port(ln, ln.a, "y", d, bcx - acx)
            xb = bcx + self._port(ln, ln.b, "y", -d, acx - bcx)
            path = [(xa, p), (xa, m), (xb, m), (xb, q)]
        if path[1] == path[2]:
            path = [path[0], path[3]]

        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            seg = (min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
            for name, card in self.cards.items():
                if name not in (ln.a, ln.b) and overlap(seg, card.box, GAP):
                    raise ValueError(f"link {ln.key} would run through {name!r}. "
                                     "Move one of the nodes")
        return path

    def _side(self, name, other):
        """Which side of a node faces another: an axis and a direction."""
        ax, ay, aw, ah = self.cards[name].box
        bx, by, bw, bh = self.cards[other].box
        if max(bx - ax - aw, ax - bx - bw) >= MIN_LINK:
            return "x", 1 if bx > ax else -1
        return "y", 1 if by > ay else -1

    def _port(self, ln, name, axis, d, turn):
        """Shift a bending line off the middle if another colour uses that side."""
        if abs(turn) < 1:
            return 0
        for other in self.links:
            if other.color != ln.color and name in (other.a, other.b):
                end = other.b if name == other.a else other.a
                if self._side(name, end) == (axis, d):
                    return PORT if turn > 0 else -PORT
        return 0

    def _check_lines(self):
        """Lines of one colour may merge. Different colours must stay apart."""
        for p, q in combinations(self.links, 2):
            if p.color == q.color:
                continue
            for a, b in zip(self.paths[p.key], self.paths[p.key][1:]):
                for c, d in zip(self.paths[q.key], self.paths[q.key][1:]):
                    for i, j in ((0, 1), (1, 0)):
                        flat = a[i] == b[i] and c[i] == d[i] and abs(a[i] - c[i]) < 2 * DOT
                        shared = min(max(a[j], b[j]), max(c[j], d[j])) - max(
                            min(a[j], b[j]), min(c[j], d[j]))
                        if flat and shared > 1:
                            raise ValueError(f"links {p.key} and {q.key} would be drawn on "
                                             "top of each other. Give them one colour or "
                                             "move a node")

    def _split(self, a, b):
        """Cut a stretch where other lines join it, so merged lines share dots."""
        joins = {pt for path in self.paths.values() for pt in path}
        inside = [pt for pt in joins if pt not in (a, b)
                  and min(a[0], b[0]) <= pt[0] <= max(a[0], b[0])
                  and min(a[1], b[1]) <= pt[1] <= max(a[1], b[1])]
        return sorted(inside, key=lambda pt: hypot(pt[0] - a[0], pt[1] - a[1]))

    def _place_labels(self):
        """Put each label on its line's longest straight stretch."""
        placed = {}
        for ln in self.links:
            if not (ln.label or ln.icon):
                continue
            path = self.paths[ln.key]
            (x0, y0), (x1, y1) = max(zip(path, path[1:]),
                                     key=lambda s: hypot(s[1][0] - s[0][0], s[1][1] - s[0][1]))
            w = 36 + (28 if ln.icon else 0)
            if ln.label:
                w += round(text_width(ln.label, LABEL_SIZE, "semibold")) + (10 if ln.icon else 0)
            need = (w if y0 == y1 else LABEL_H) + ARROW + 2 * SPACING
            have = abs(x1 - x0) + abs(y1 - y0)
            if have < need:
                raise ValueError(f"link {ln.key}: label {ln.label!r} needs a {need}px line, "
                                 f"this one is {have:.0f}px")
            spot = (round((x0 + x1) / 2 - w / 2), round((y0 + y1) / 2 - LABEL_H / 2), w, LABEL_H)
            others = [(f"node {k!r}", c.box) for k, c in self.cards.items()]
            others += [(f"the label of {k}", b) for k, (b, _) in placed.items()]
            for what, other in others:
                if overlap(spot, other, 6):
                    raise ValueError(f"link {ln.key}: label {ln.label!r} overlaps {what}")
            placed[ln.key] = (spot, self._label(ln, spot))
        return placed

    def _label(self, ln, spot):
        s, c = self.scale, self.colors
        x, y, w, h = spot
        color = c[ln.color] if ln.color else c["dim"]
        img, _ = panel(w, h, h / 2, c["bg"], color, shadow=False, scale=s)
        tx = 18
        if ln.icon:
            img.paste(color, (tx * s, round((h - 28) / 2 * s)), icon_mask(ln.icon, 28 * s))
            tx += 38
        ImageDraw(img).text((tx * s, round((h / 2 + LABEL_SIZE * 0.364) * s)), ln.label,
                            font=sans(LABEL_SIZE * s, "semibold"), fill=color, anchor="ls")
        return Sprite(img, x, y, s)

    # -- drawing -----------------------------------------------------------

    def _line(self, key, p):
        """Mask of a line grown to p, as (mask, x, y)."""
        if p >= 1 and key in self._full:
            return self._full[key]
        s, path = self.scale, self.paths[key]
        m = 16
        x = round(min(q[0] for q in path)) - m
        y = round(min(q[1] for q in path)) - m
        mask = Image.new("L", (round(max(q[0] for q in path) - x + m) * s,
                               round(max(q[1] for q in path) - y + m) * s), 0)
        # The last stretch stops where the arrowhead begins.
        (x0, y0), (x1, y1) = path[-2:]
        span = hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / span, (y1 - y0) / span
        pts = [path[0]]
        for a, b in zip(path, path[1:]):
            pts += [*self._split(a, b), b]
        pts[-1] = (x1 - ux * (ARROW + 4), y1 - uy * (ARROW + 4))
        total = sum(hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
        dot, done = _dot(s), 0.0
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            seg = hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, round(seg / SPACING))
            for j in range(0 if i == 0 else 1, n + 1):
                if done + seg * j / n > p * total:
                    break
                cx, cy = a[0] + (b[0] - a[0]) * j / n - x, a[1] + (b[1] - a[1]) * j / n - y
                mask.paste(255, (round(cx * s - dot.width / 2), round(cy * s - dot.height / 2)),
                           dot)
            done += seg
        if p >= 1:
            k, half = s * 4, ARROW * 0.42
            area = [round(v) for v in (x1 - x - ARROW - 2, y1 - y - ARROW - 2)]
            big = Image.new("L", ((2 * ARROW + 4) * k,) * 2, 0)
            ex, ey = x1 - x - area[0], y1 - y - area[1]
            bx, by = ex - ux * ARROW, ey - uy * ARROW
            ImageDraw(big).polygon([(ex * k, ey * k),
                                    ((bx - uy * half) * k, (by + ux * half) * k),
                                    ((bx + uy * half) * k, (by - ux * half) * k)], fill=255)
            tip = big.resize(((2 * ARROW + 4) * s,) * 2, Image.LANCZOS)
            mask.paste(255, (area[0] * s, area[1] * s), tip)
            self._full[key] = (mask, x, y)
        return mask, x, y

    def cues(self, at=None):
        """Start cue of every node and link, with defaults filled in."""
        at, out, clock = self._known(at), {}, 0.0
        for name in self.names:
            out[name] = at.get(name, clock)
            clock += STAGGER
        for ln in self.links:
            ends = [c[0] if isinstance(c, tuple) else c for c in (out[ln.a], out[ln.b])]
            follow = None if None in ends else max(ends) + 0.4
            out[ln.key] = at.get(ln.key, follow)
        return out

    def travel(self, key):
        """Seconds an event needs for a link such as "worker>registry"."""
        return length(self.paths[key]) / EVENT_SPEED

    def _known(self, cues):
        return known(cues, [*self.names, *self.paths], "node or link")

    def draw(self, img, t, at=None, highlight=None, dim=None, status=None, send=None,
             alpha=1.0):
        """Draw the diagram at time t onto an RGBA frame, in place.

        at, highlight and dim map a node name, or "a>b" for a link, to a cue:
        a start time, a (start, end) pair or None. Without an `at` cue, boxes
        appear in order and each line grows once both of its boxes are in.

        status maps a node to [(time, state), ...]; the states are pending,
        running, succeeded, failed, skipped and omitted.
        send maps a link to the times at which an event leaves.
        """
        highlight, dim, c = self._known(highlight), self._known(dim), self.colors
        status = check(status, self.names, "node")
        send = known(send, self.paths, "link")
        cues = self.cues(at)
        # Highlighted lines go on top of the ones they merge with.
        for ln in sorted(self.links, key=lambda n: during(t, highlight.get(n.key))
                         - during(t, dim.get(n.key))):
            cue = cues[ln.key]
            if cue is None:
                continue
            begin, leave = cue if isinstance(cue, tuple) else (cue, None)
            path = self.paths[ln.key]
            seconds = max(0.5, length(path) / SPEED)
            p = clamp((t - begin) / seconds)
            shown = alpha * (1 - during(t, leave)) * (1 - (1 - DIMMED) * during(t, dim.get(ln.key)))
            if p <= 0 or shown <= 0:
                continue
            base = c[ln.color] if ln.color else mix(c["dim"], c["bg"], 0.25)
            color = mix(base, c["blue"], during(t, highlight.get(ln.key)))
            mask, x, y = self._line(ln.key, p)
            Sprite(tinted(mask, color), x, y, self.scale).paste(img, shown)
            pen = Pen(img, self.scale, shown)
            for leaves in send.get(ln.key, ()):
                q = (t - leaves) / self.travel(ln.key)
                if 0 <= q <= 1:
                    ex, ey = partial(path, q)[-1]
                    glow = c[ln.color] if ln.color else c["blue"]
                    pen.circle(ex, ey, 19, glow, 0.22)
                    pen.circle(ex, ey, 11, glow)
            if ln.key in self._labels:
                self._labels[ln.key][1].paste(img, shown * during(t, begin + seconds, 0.3))
        for name, card in self.cards.items():
            card.draw(img, t, at=cues[name], highlight=highlight.get(name),
                      dim=dim.get(name), alpha=alpha)
            now = state_at(status.get(name, []), t)
            if now:
                since, state = now
                x, y, w, h = card.box
                pen = Pen(img, self.scale, during(t, cues[name]) * alpha
                          * (1 - (1 - DIMMED) * during(t, dim.get(name))), rise(t, cues[name]))
                if state != "pending":
                    pen.rect(x, y, w, h, c[STATES[state][0]], 16, during(t, since, 0.3), line=4)
                pen.circle(x + w - 10, y + 10, 26, c["bg"])
                badge(pen, x + w - 10, y + 10, 22, state, t, since, c)
