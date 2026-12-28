"""Dotted outlines, for things that are still open: a box without a name yet, a free slot."""
from math import cos, pi, sin

from .pen import length, partial


def outline(x, y, w, h, radius):
    """A rounded box as a closed polyline, clockwise from the middle of its left side."""
    r = min(radius, w / 2, h / 2)
    points = [(x, y + h / 2)]
    corners = [(x + r, y + r, pi), (x + w - r, y + r, 1.5 * pi),
               (x + w - r, y + h - r, 0), (x + r, y + h - r, 0.5 * pi)]
    for cx, cy, begin in corners:
        points += [(cx + r * cos(begin + a * pi / 24), cy + r * sin(begin + a * pi / 24))
                   for a in range(13)]
    return points + [points[0]]


def dots(pen, points, width, color, gap=2.6, drawn=1.0, alpha=1.0):
    """Round dots along a polyline. gap is between centres, in dot widths; the dots are
    spread evenly from end to end. drawn (0 to 1) shows only the first part."""
    n = max(1, round(length(points) / (width * gap)))
    shown = [[partial(points, i / n)[-1]] for i in range(n + 1) if i / n <= drawn]
    if drawn > 0:
        pen.lines(shown, width, color, alpha)


def dotted_box(pen, x, y, w, h, color, radius=20, width=4, drawn=1.0, alpha=1.0):
    dots(pen, outline(x, y, w, h, radius), width, color, drawn=drawn, alpha=alpha)
