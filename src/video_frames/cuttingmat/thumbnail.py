"""A YouTube thumbnail on the cutting mat: two or three words and one thing to look at.

    def art(S):
        S.put(house(), 1420, 800, 3, scale=2.6)

    Thumbnail([("WHAT IS", WHITE), ("THIS?", RED)], art, badge="Episode 1").save("EP01.png")

The words go on the left, one strip per line, as large as they fit. art(stage) draws on the
right, from about x=1000. Keep the bottom right corner free: YouTube puts the length there.
"""
from pathlib import Path

from .engine import fit, lerp
from .pieces import INK, RED, WHITE, headline, label
from .stage import still

LARGEST, SMALLEST, ROOM = 240, 110, 850


class Thumbnail:
    """lines: [(text, colour), ...], at most three. art: a function that takes a Stage."""

    def __init__(self, lines, art=None, badge=""):
        if not 1 <= len(lines) <= 3:
            raise ValueError(f"a thumbnail has one to three lines, not {len(lines)}")
        self.lines = [(s.upper(), paper) for s, paper in lines]
        self.art, self.badge = art, badge
        room = ROOM if art else 1640
        # Lines may differ in size, so that short words get big.
        self.sizes = [fit(s, "head", LARGEST, room - 90, SMALLEST) for s, _ in self.lines]
        if len(self.lines) == 3:
            self.sizes = [min(s, 170) for s in self.sizes]

    def _draw(self, S):
        if self.art:
            self.art(S)
        gap, tall = 14, [s * 1.5 for s in self.sizes]
        y = lerp(0, 1080, .55 if self.badge else .5) - (sum(tall) + gap * (len(tall) - 1)) / 2
        for i, ((s, paper), size, h) in enumerate(zip(self.lines, self.sizes, tall)):
            piece = headline(s, size, paper, WHITE if paper == RED else INK)
            w = piece.path.getBounds().width()
            S.put(piece, 70 + w / 2, y + h / 2, (-2, 1.6, -1.4)[i], -9)
            y += h + gap
        if self.badge:
            piece = label(self.badge, 64, INK, WHITE, 38)
            S.put(piece, 80 + piece.path.getBounds().width() / 2, 110, -2.5, -9)

    def image(self, scale=2):
        """An RGB image of 1920x1080 times scale."""
        return still(self._draw, 99, scale)     # late enough for everything to have landed

    def save(self, path, scale=2):
        """Write a PNG or JPG; scale=2 gives 3840x2160, the size YouTube recommends."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        jpg = path.suffix.lower() in (".jpg", ".jpeg")
        self.image(scale).save(path, **({"quality": 92, "subsampling": 0} if jpg else {}))
        return path
