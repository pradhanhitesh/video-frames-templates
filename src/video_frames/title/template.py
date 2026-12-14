"""A title with an accent line and a subtitle, for openings, closings and headings.

    from video_frames.title import Title

    TITLE = Title("One server, seven VMs", "Building a Kubernetes cluster at home")

    def scene(fr, t, S, T):
        TITLE.draw(fr.img, t, at=0.0)

It has no background, so it sits on whatever the scene paints.
"""
from PIL import Image

from ..shared.draw import (ImageDraw, Sprite, check_inside, rounded, sans, text_width,
                           tinted, wrap)
from ..shared.themes import load
from ..shared.timing import during, ease, rise, start

STAGGER = 0.14      # seconds between one line appearing and the next


class Title:
    """
    box:   (x, y, width, height). The text is centred vertically inside it.
    align: "left" or "center".
    line:  False leaves out the accent line.
    """

    def __init__(self, title, subtitle="", box=(160, 90, 1600, 900), align="left",
                 accent="blue", theme="paper", title_size=104, subtitle_size=None,
                 line=True, size=(1920, 1080), scale=1):
        if align not in ("left", "center"):
            raise ValueError(f"align must be 'left' or 'center', not {align!r}")
        check_inside(f"title {title!r}", box, size)
        self.scale, self.align, self.box = scale, align, box
        colors = load(theme)
        sub_size = subtitle_size or max(28, round(title_size * 0.38))
        x, y, w, h = box
        title_lh, sub_lh = round(title_size * 1.12), round(sub_size * 1.4)
        rows = [(r, title_size, "display", title_lh, colors["text"])
                for r in wrap(title, title_size, w, "display")]
        sub = [(r, sub_size, "regular", sub_lh, colors["dim"])
               for r in wrap(subtitle, sub_size, w)]
        gap = round(title_size * 0.3)
        bar_h = max(4, round(title_size * 0.07)) if line else 0
        height = (len(rows) * title_lh + len(sub) * sub_lh
                  + (gap + bar_h if line else 0) + (gap if sub else 0))
        if height > h:
            raise ValueError(f"title {title!r} needs a height of {height}px, the box has "
                             f"{h}px. Use a smaller title_size or a taller box")

        self._rows, self._bar = [], None
        ty = y + (h - height) / 2
        for row in rows:
            self._rows.append(self._text(row, ty))
            ty += title_lh
        if line:
            ty += gap
            bar_w = round(title_size * 1.3)
            bx = x if align == "left" else x + (w - bar_w) / 2
            self._bar = (tinted(rounded(bar_w, bar_h, bar_h / 2, scale), colors[accent]),
                         bx, ty)
            ty += bar_h
        self._title_rows = len(self._rows)
        ty += gap
        for row in sub:
            self._rows.append(self._text(row, ty))
            ty += sub_lh

    def _text(self, row, y):
        text, size, weight, lh, color = row
        s, x = self.scale, self.box[0]
        width = text_width(text, size, weight)
        if self.align == "center":
            x += (self.box[2] - width) / 2
        pad = round(size * 0.2)         # glyphs can overhang their own width
        mask = Image.new("L", (round((width + 2 * pad) * s), (lh + 2 * pad) * s), 0)
        base = pad + lh / 2 + size * 0.364
        ImageDraw(mask).text((pad * s, round(base * s)), text, font=sans(size * s, weight),
                             fill=255, anchor="ls")
        return Sprite(tinted(mask, color), x - pad, y - pad, s)

    def draw(self, img, t, at=0.0, alpha=1.0):
        """Draw the title at time t onto an RGBA frame, in place."""
        if at is None:
            return
        begin = start(at)
        leave = 1 - during(t, at[1]) if isinstance(at, tuple) else 1.0
        for i, sprite in enumerate(self._rows):
            # The subtitle waits for the accent line.
            cue = begin + i * STAGGER + (0.2 if i >= self._title_rows else 0)
            sprite.paste(img, during(t, cue) * leave * alpha, rise(t, cue))
        if self._bar:
            image, x, y = self._bar
            grown = ease((t - begin - self._title_rows * STAGGER) / 0.6)
            w = round(image.width * grown)
            if w > 0:
                left = 0 if self.align == "left" else (image.width - w) // 2
                part = image.crop((left, 0, left + w, image.height))
                Sprite(part, x + left / self.scale, y, self.scale).paste(img, leave * alpha)
