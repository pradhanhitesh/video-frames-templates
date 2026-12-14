"""A browser window with simple pages: forms, dashboards, error pages.

    from video_frames.browser import Browser, Button, Field, Heading, Page

    SHOP = Browser({
        "login": Page("https://shop.example/login",
                      [Heading("Sign in"), Field("Email", "ana@example.com"),
                       Field("Password", "secret12", secret=True), Button("Sign in")]),
        "home": Page("https://shop.example", [Heading("Welcome back")]),
    })

    def scene(fr, t, S, T):
        SHOP.draw(fr.img, t, typing={"Email": 0.1 * S, "Password": 0.3 * S},
                  click={"Sign in": 0.5 * S}, show={"home": 0.6 * S})

Cues name a field by its label, and buttons, notices and list rows by their text.
"""
from dataclasses import dataclass, field

from ..shared.draw import Sprite, check_inside, text_width, wrap
from ..shared.layout import known
from ..shared.pen import Pen
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, ease, rise
from ..shared.window import BAR, window

GAP = 24
CARD = 44           # padding of the box around a form


@dataclass
class Heading:
    text: str


@dataclass
class Text:
    text: str


@dataclass
class Field:
    label: str
    value: str = ""         # typed when `typing` cues the label
    secret: bool = False


@dataclass
class Button:
    text: str


@dataclass
class Notice:
    """A coloured message. Give it a `reveal` cue to show it later."""
    text: str
    kind: str = "red"       # red, green, blue or orange


@dataclass
class Stats:
    """Number tiles side by side: [(label, value), ...]."""
    tiles: list


@dataclass
class Items:
    """A list with two columns: [(left, right), ...]."""
    rows: list


@dataclass
class Page:
    """
    card: True puts the content in a centred box, for forms and messages.
          False fills the page from the top, for dashboards.
    """
    url: str
    blocks: list = field(default_factory=list)
    card: bool = True
    width: int | None = None        # default: 560 for a card, 1400 otherwise


class Browser:
    """pages: {name: Page}. The first one is open at the start."""

    def __init__(self, pages, box=None, theme="paper", size=(1920, 1080), scale=1):
        self.pages, self.scale, self.size, self.colors = dict(pages), scale, size, load(theme)
        self.box = box or (200, 90, size[0] - 400, size[1] - 180)
        check_inside("browser", self.box, size)
        self.layouts = {name: self._layout(name, p) for name, p in self.pages.items()}
        self._chrome = None

    # -- layout ------------------------------------------------------------

    def _layout(self, name, page):
        """Every block with its box, plus the box around a card."""
        x, y, w, h = self.box
        top, room = y + BAR, h - BAR
        width = page.width or (560 if page.card else min(1400, w - 120))
        heights = []
        for b in page.blocks:
            if isinstance(b, Heading):
                heights.append(52 * len(wrap(b.text, 40, width, "semibold")))
            elif isinstance(b, Text):
                heights.append(38 * len(wrap(b.text, 26, width)))
            elif isinstance(b, Notice):
                heights.append(24 + 34 * len(wrap(b.text, 24, width - 48)))
            else:
                heights.append({Field: 96, Button: 60, Stats: 136}.get(type(b))
                               or 56 * len(b.rows) + 12)
        total = sum(heights) + GAP * max(0, len(heights) - 1)
        pad = CARD if page.card else 40
        if total + 2 * pad > room - 20 or width + 2 * pad > w:
            raise ValueError(f"browser page {name!r} needs {width + 2 * pad} x "
                             f"{total + 2 * pad}px, the window has {w} x {room}px")
        bx = x + (w - width) / 2
        by = top + (room - total) / 2 if page.card else top + pad
        card = (bx - pad, by - pad, width + 2 * pad, total + 2 * pad) if page.card else None
        placed = []
        for b, bh in zip(page.blocks, heights):
            placed.append((b, (bx, by, width, bh)))
            by += bh + GAP
        return card, placed

    def _targets(self, kinds):
        """Names that a cue may use, for blocks of these kinds."""
        names = []
        for page in self.pages.values():
            for b in page.blocks:
                if isinstance(b, kinds):
                    names += [r[0] for r in b.rows] if isinstance(b, Items) else [
                        getattr(b, "label", None) or b.text]
        return names

    def _spot(self, page, name):
        """Where the mouse points for a name on one page, or None."""
        for b, (x, y, w, h) in self.layouts[page][1]:
            if isinstance(b, Items):
                for i, row in enumerate(b.rows):
                    if row[0] == name:
                        return x + w * 0.3, y + 6 + 56 * (i + 0.5)
            elif isinstance(b, Field) and b.label == name:
                return x + w * 0.5, y + 68
            elif isinstance(b, Button) and b.text == name:
                return x + w * 0.5 + 40, y + h / 2 + 6
        return None

    # -- drawing -----------------------------------------------------------

    def draw(self, img, t, at=0.0, show=None, typing=None, click=None, reveal=None, cps=14,
             alpha=1.0):
        """Draw the window at time t onto an RGBA frame, in place.

        show:   {page name: time it opens}. typing: {field label: start}.
        click:  {button, field or list row: time}. The mouse moves there by itself.
        reveal: {notice text: cue}.
        """
        show = known(show, self.pages, "page")
        typing = known(typing, self._targets(Field), "field")
        click = known(click, self._targets((Button, Field, Items)), "button, field or row")
        reveal = known(reveal, self._targets(Notice), "notice")
        shown = during(t, at) * alpha
        if shown <= 0:
            return
        c, s = self.colors, self.scale
        x, y, w, h = self.box
        if self._chrome is None:
            self._chrome = window(self.size, self.box, {**c, "bg": c["bar"]}, s)
        win = self._chrome.copy()
        pen = Pen(win, s)

        opened = sorted([(-1e9, next(iter(self.pages)))] + [(v, k) for k, v in show.items()])

        def page_at(when):
            return [k for v, k in opened if v <= when][-1]

        now = page_at(t)
        since = t - max(v for v, k in opened if v <= t)
        url = self.pages[now].url
        pen.rect(x + 140, y + 10, w - 280, 40, c["bg"], 20)
        pen.rect(x + 140, y + 10, w - 280, 40, c["border"], 20, line=1.5)
        secure = url.startswith("https://")
        if secure:
            pen.icon("lock", x + 168, y + 29, 22, c["dim"])
        pen.text(x + (190 if secure else 164), y + 30, url, 22, c["text"])
        loading = [(t - v + 0.5) / 0.6 for v, _ in opened[1:] if -0.5 <= t - v < 0.1]
        if loading:
            pen.rect(x + 2, y + BAR - 4, (w - 4) * ease(clamp(loading[0])), 4, c["blue"])

        self._page(pen.faded(ease(since / 0.3)), now, t, typing, click, reveal, cps)

        clicks = sorted((v, k) for k, v in click.items())
        if clicks:
            self._mouse(pen, t, clicks, page_at)
        Sprite(win, 0, 0, s).paste(img, shown, rise(t, at))

    def _page(self, pen, name, t, typing, click, reveal, cps):
        c = self.colors
        card, blocks = self.layouts[name]
        if card:
            pen.panel(*card, c["bg"], c["border"])
        for b, (x, y, w, h) in blocks:
            if isinstance(b, Heading):
                for i, line in enumerate(wrap(b.text, 40, w, "semibold")):
                    pen.text(x, y + 52 * (i + 0.5), line, 40, c["text"], "semibold")
            elif isinstance(b, Text):
                for i, line in enumerate(wrap(b.text, 26, w)):
                    pen.text(x, y + 38 * (i + 0.5), line, 26, c["dim"])
            elif isinstance(b, Notice):
                p = 1.0 if b.text not in reveal else during(t, reveal[b.text], 0.3)
                color = c[b.kind]
                pen.rect(x, y, w, h, mix(c["bg"], color, 0.12), 10, p)
                pen.rect(x, y, w, h, color, 10, p, line=2)
                for i, line in enumerate(wrap(b.text, 24, w - 48)):
                    pen.text(x + 24, y + 12 + 34 * (i + 0.5), line, 24, color, "semibold", alpha=p)
            elif isinstance(b, Button):
                pressed = b.text in click and 0 <= t - click[b.text] < 0.25
                color = mix(c["blue"], c["text"], 0.3) if pressed else c["blue"]
                pen.rect(x, y, w, h, color, 10)
                pen.text(x + w / 2, y + h / 2, b.text, 26, c["bg"], "semibold", "center")
            elif isinstance(b, Field):
                self._field(pen, b, x, y, w, t, typing.get(b.label), cps)
            elif isinstance(b, Stats):
                tw = (w - GAP * (len(b.tiles) - 1)) / len(b.tiles)
                for i, (label, value) in enumerate(b.tiles):
                    tx = x + i * (tw + GAP)
                    pen.panel(tx, y, tw, h, c["bg"], c["border"], shadow=False)
                    pen.text(tx + 26, y + 40, label, 22, c["dim"])
                    pen.text(tx + 26, y + 92, str(value), 44, c["text"], "semibold")
            elif isinstance(b, Items):
                pen.panel(x, y, w, h, c["bg"], c["border"], shadow=False)
                for i, (left, right) in enumerate(b.rows):
                    ry = y + 6 + 56 * i
                    if left in click:
                        lit = 1.0 if 0 <= t - click[left] < 0.4 else 0.0
                        pen.rect(x + 4, ry, w - 8, 56, mix(c["bg"], c["blue"], 0.14), 8, lit)
                    if i:
                        pen.rect(x + 2, ry, w - 4, 1.5, mix(c["bg"], c["border"], 0.7))
                    pen.text(x + 26, ry + 28, left, 24, c["text"])
                    pen.text(x + w - 26, ry + 28, str(right), 24, c["dim"], align="right")

    def _field(self, pen, b, x, y, w, t, begin, cps):
        c = self.colors
        pen.text(x, y + 14, b.label, 22, c["dim"], "semibold")
        typed = 0 if begin is None else int(clamp((t - begin) * cps / max(1, len(b.value)))
                                            * len(b.value))
        focus = begin is not None and begin - 0.2 <= t < begin + len(b.value) / cps + 0.5
        pen.rect(x, y + 36, w, 60, c["bg"], 10)
        pen.rect(x, y + 36, w, 60, c["blue"] if focus else c["border"], 10,
                 line=3 if focus else 2)
        text = ("•" * typed) if b.secret else b.value[:typed]
        pen.text(x + 20, y + 66, text, 26, c["text"])
        if focus and (t - begin < len(b.value) / cps or t % 1 < 0.5):
            pen.rect(x + 22 + (text_width(text, 26) if text else 0), y + 50, 2.5, 32, c["text"])

    def _mouse(self, pen, t, clicks, page_at):
        x, y, w, h = self.box
        here = (x + w * 0.78, y + h * 0.86)
        pos = here
        for when, name in clicks:
            spot = self._spot(page_at(when - 0.001), name)
            if spot is None:
                raise ValueError(f"click: {name!r} is not on the page that is open at {when:.1f} s")
            p = clamp((t - when + 0.8) / 0.7)
            p = p * p * (3 - 2 * p)
            pos = (pos[0] + (spot[0] - pos[0]) * p, pos[1] + (spot[1] - pos[1]) * p)
            ring = (t - when) / 0.4
            if 0 <= ring < 1:
                pen.circle(*spot, 8 + 26 * ease(ring), self.colors["blue"], 1 - ring, line=4)
        visible = during(t, (clicks[0][0] - 1.4, clicks[-1][0] + 1.0), 0.3)
        mx, my = pos
        shape = [(0, 0), (0, 30), (7.5, 23.5), (12.5, 35), (17.5, 32.8), (12.6, 21.6), (22, 21.2)]
        pts = [(mx + a, my + b) for a, b in shape]
        pen.line([*pts, pts[0]], 5, (255, 255, 255), visible)
        pen.poly(pts, (20, 22, 28), visible)
