"""A row of small boxes that shows where an episode sits in its series.

Finished parts have a solid outline, the current one is coloured in, and the parts still to
come are dotted.
"""
from .dotted import dots, dotted_box
from .draw import text_width
from .pen import Pen
from .themes import load
from .timing import during, rise

HEIGHT, PAD, GAP = 64, 26, 56
STAGGER = 0.1       # seconds between one box and the next


class Trail:
    """
    parts:   the names, in order.
    current: the name of the part to colour in, or None when all are finished.
    y:       top of the row, which runs from x to at most x + width.
    align:   "left" or "center" within that space.
    """

    def __init__(self, parts, current=None, x=160, y=880, width=1600, accent="blue",
                 text_size=27, align="center", theme="paper", scale=1):
        self.parts, self.scale, self.y, self.size = list(parts), scale, y, text_size
        if current is not None and current not in self.parts:
            raise ValueError(f"no part named {current!r}. Available: {', '.join(self.parts)}")
        self.now = len(self.parts) if current is None else self.parts.index(current)
        self.colors = load(theme)
        self.accent = self.colors[accent]
        widths = [text_width(p, text_size, "semibold") + 2 * PAD for p in self.parts]
        total = sum(widths) + GAP * (len(widths) - 1)
        if total > width:
            raise ValueError(f"the row of parts needs {total:.0f}px, but only {width}px are "
                             f"free. Use shorter names or fewer parts")
        left, self.spots = x + ((width - total) / 2 if align == "center" else 0), []
        for w in widths:
            self.spots.append((left, w))
            left += w + GAP

    def draw(self, img, t, at=0.0, alpha=1.0):
        if at is None:
            return
        c, y, mid = self.colors, self.y, self.y + HEIGHT / 2
        for i, (name, (x, w)) in enumerate(zip(self.parts, self.spots)):
            cue = at + i * STAGGER
            shown = during(t, cue) * alpha
            if shown <= 0:
                continue
            pen = Pen(img, self.scale, shown, rise(t, cue))
            if i:
                dots(pen, [(x - GAP + 14, mid), (x - 14, mid)], 4, c["dim"])
            if i > self.now:
                dotted_box(pen, x, y, w, HEIGHT, c["dim"], 14, 3)
            else:
                lit = i == self.now
                line = self.accent if lit else c["border"]
                pen.rect(x, y, w, HEIGHT, self.accent if lit else c["bg"], 14)
                pen.rect(x, y, w, HEIGHT, line, 14, line=3)
            color = c["bg"] if i == self.now else c["text"] if i < self.now else c["dim"]
            pen.text(x + w / 2, mid, name, self.size, color, "semibold", "center")
