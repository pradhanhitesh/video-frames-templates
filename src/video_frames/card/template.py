"""A rounded box with a title, text and an icon.

    from video_frames.card import Card

    CARD = Card("Trust the registry", "Every node needs the CA.", icon="lock",
                box=(160, 300, 520))

    def scene(fr, t, S, T):
        CARD.draw(fr.img, t, at=0.1 * S, highlight=0.5 * S)

Cues (at, highlight, dim) are a start time, a (start, end) pair or None.
highlight and dim also take a list of pairs.
"""
from PIL import Image

from ..shared.draw import (ImageDraw, Sprite, check_inside, panel, sans, text_width,
                           wrap)
from ..shared.icons import icon as icon_mask
from ..shared.themes import load, mix
from ..shared.timing import during, rise

PAD, RADIUS, ICON, ICON_GAP = 30, 16, 46, 22
BODY_GAP = 8        # between title and body
DIMMED = 0.4        # opacity of a dimmed card


class Card:
    """
    box:    (x, y, width) to fit the height to the text, or (x, y, width, height).
    accent: colour of the icon and the highlight, a name from the theme.
    valign: "top" or "middle", when the box is taller than the text.
    pad_y:  space above and below the text.
    """

    def __init__(self, title, body="", icon=None, box=(120, 120, 520), accent="blue",
                 theme="paper", title_size=32, body_size=26, valign="top", pad_y=PAD,
                 size=(1920, 1080), scale=1):
        self.title, self.icon, self.scale = title, icon, scale
        self.title_size, self.body_size, self.valign = title_size, body_size, valign
        self.pad_y = pad_y
        self.colors = load(theme)
        self.accent = self.colors[accent]
        self.text_x = PAD + (ICON + ICON_GAP if icon else 0)
        room = box[2] - self.text_x - PAD
        self.title_lines = wrap(title, title_size, room, "semibold")
        self.body_lines = wrap(body, body_size, room)
        self.title_lh, self.body_lh = round(title_size * 1.3), round(body_size * 1.45)
        self.text_h = (len(self.title_lines) * self.title_lh
                       + len(self.body_lines) * self.body_lh
                       + (BODY_GAP if self.title_lines and self.body_lines else 0))
        self.content_h = max(self.text_h, ICON if icon else 0)
        fit = self.content_h + 2 * pad_y
        height = box[3] if len(box) == 4 else fit
        if height < fit:
            raise ValueError(f"card {title!r} needs a height of {fit}px, got {height}px")
        self.box = (box[0], box[1], box[2], height)
        check_inside(f"card {title!r}", self.box, size)
        self._sprites = {}

    @staticmethod
    def natural_width(title, body="", icon=None, title_size=32, body_size=26):
        """Width that keeps every line of text unwrapped."""
        text = max([text_width(s, title_size, "semibold") for s in title.split("\n")]
                   + [text_width(s, body_size) for s in body.split("\n")])
        return round(text + 0.5) + 2 * PAD + (ICON + ICON_GAP if icon else 0)

    def _sprite(self, lit):
        if lit not in self._sprites:
            self._sprites[lit] = self._render(lit)
        return self._sprites[lit]

    def _render(self, lit):
        s, c = self.scale, self.colors
        x, y, w, h = self.box
        fill = mix(c["bg"], self.accent, 0.07) if lit else c["bg"]
        img, m = panel(w, h, RADIUS, fill, self.accent if lit else c["border"],
                       line=4 if lit else 2, scale=s)
        d = ImageDraw(img)
        top = m + (self.pad_y if self.valign == "top" else (h - self.content_h) / 2)
        if self.icon:
            # Centred beside short text, level with the title beside long text.
            block = self.content_h if self.text_h <= 2 * ICON else self.title_lh
            iy = top + (block - ICON) / 2
            img.paste(self.accent, (round((m + PAD) * s), round(iy * s)),
                      icon_mask(self.icon, ICON * s))
        ty = top + (self.content_h - self.text_h) / 2

        def lines(rows, size, lh, weight, color):
            nonlocal ty
            for row in rows:
                base = ty + lh / 2 + size * 0.364       # centres the capitals
                d.text(((m + self.text_x) * s, round(base * s)), row,
                       font=sans(size * s, weight), fill=color, anchor="ls")
                ty += lh

        lines(self.title_lines, self.title_size, self.title_lh, "semibold", c["text"])
        ty += BODY_GAP
        lines(self.body_lines, self.body_size, self.body_lh, "regular", c["dim"])
        return Sprite(img, x - m, y - m, s)

    def draw(self, img, t, at=0.0, highlight=None, dim=None, alpha=1.0):
        """Draw the card at time t onto an RGBA frame, in place."""
        shown = during(t, at) * alpha
        if shown <= 0:
            return
        shown *= 1 - (1 - DIMMED) * during(t, dim)
        lit = during(t, highlight)
        sprite = self._sprite(lit >= 1)
        if 0 < lit < 1:
            blend = Image.blend(sprite.image, self._sprite(True).image, lit)
            sprite = Sprite(blend, sprite.x, sprite.y, self.scale)
        sprite.paste(img, shown, rise(t, at))


def card_row(cards, box=(120, 380, 1680), gap=36, **options):
    """Cards of equal width and height, side by side.

    cards: one dict of Card arguments per card, e.g. {"title": ..., "body": ...}.
    box:   (x, y, width) of the whole row.
    """
    x, y, width = box
    w = (width - gap * (len(cards) - 1)) / len(cards)
    spots = [(round(x + i * (w + gap)), y, round(w)) for i in range(len(cards))]
    tallest = max(Card(**{**options, **c}, box=b).box[3] for c, b in zip(cards, spots))
    return [Card(**{**options, **c}, box=(*b, tallest)) for c, b in zip(cards, spots)]
