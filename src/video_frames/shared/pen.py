"""Antialiased drawing straight onto an RGBA frame, in 1080p pixels.

    pen = Pen(img, scale, alpha=during(t, at), dy=rise(t, at))
    pen.circle(400, 300, 20, colors["blue"])
    pen.text(440, 300, "worker-1", 28, colors["text"])

Text is placed by the middle of its capital letters, so a label and an icon
given the same y line up.
"""
from functools import lru_cache
from math import ceil, cos, floor, hypot, radians, sin

from PIL import Image

from .draw import ImageDraw, font, panel, text_width, tinted
from .icons import icon

CAP = 0.364     # half the height of a capital letter, relative to the font size


@lru_cache(maxsize=4096)
def _text_mask(text, px, weight):
    f = font(px, weight)
    pad = ceil(px * 0.3)
    mask = Image.new("L", (ceil(f.getlength(text)) + 2 * pad, ceil(px * 1.5) + 2 * pad), 0)
    base = round(mask.height / 2 + px * CAP)
    ImageDraw(mask).text((pad, base), text, font=f, fill=255, anchor="ls")
    return mask, pad


@lru_cache(maxsize=32)
def _panel(*args):
    return panel(*args)


def length(points):
    return sum(hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(points, points[1:]))


def partial(points, p):
    """The first part of a polyline, up to fraction p of its length."""
    if p >= 1:
        return list(points)
    left, out = length(points) * max(0, p), [points[0]]
    for a, b in zip(points, points[1:]):
        seg = hypot(b[0] - a[0], b[1] - a[1])
        if seg >= left:
            f = left / seg if seg else 0
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            break
        out.append(b)
        left -= seg
    return out


class Pen:
    def __init__(self, img, scale=1, alpha=1.0, dy=0.0):
        self.img, self.scale, self.alpha, self.dy = img, scale, alpha, dy

    def faded(self, alpha, dy=0.0):
        """The same pen with extra transparency and vertical offset."""
        return Pen(self.img, self.scale, self.alpha * alpha, self.dy + dy)

    def _put(self, mask, left, top, color, alpha):
        a = alpha * self.alpha
        if a < 1:
            mask = mask.point([round(v * max(0, a)) for v in range(256)])
        crop = (max(0, -left), max(0, -top), min(mask.width, self.img.width - left),
                min(mask.height, self.img.height - top))
        if crop[2] > crop[0] and crop[3] > crop[1]:
            if crop != (0, 0, *mask.size):
                mask = mask.crop(crop)
            self.img.alpha_composite(tinted(mask, color), (left + crop[0], top + crop[1]))

    def _shape(self, box, paint, color, alpha):
        """Draw oversized inside the bounding box, then shrink."""
        if alpha * self.alpha <= 0:
            return
        s, ss = self.scale, 4 if self.scale == 1 else 2
        left, top = floor(box[0] * s) - 1, floor((box[1] + self.dy) * s) - 1
        right, bottom = ceil(box[2] * s) + 1, ceil((box[3] + self.dy) * s) + 1
        big = Image.new("L", ((right - left) * ss, (bottom - top) * ss), 0)
        k = s * ss
        paint(ImageDraw(big), k, lambda x, y: (x * k - left * ss,
                                               (y + self.dy) * k - top * ss))
        self._put(big.reduce(ss), left, top, color, alpha)

    # -- shapes ------------------------------------------------------------

    def lines(self, polylines, width, color, alpha=1.0, weights=None):
        """Several polylines in one go. weights (0 to 1) fade them individually."""
        pts = [p for line in polylines for p in line]
        if not pts:
            return
        r = width / 2
        box = (min(p[0] for p in pts) - r, min(p[1] for p in pts) - r,
               max(p[0] for p in pts) + r, max(p[1] for p in pts) + r)

        def paint(d, k, at):
            for i, line in enumerate(polylines):
                v = 255 if weights is None else round(255 * weights[i])
                xy = [at(*p) for p in line]
                if len(xy) > 1:
                    d.line(xy, fill=v, width=max(1, round(width * k)))
                for x, y in xy:
                    d.ellipse((x - r * k, y - r * k, x + r * k, y + r * k), fill=v)

        self._shape(box, paint, color, alpha)

    def line(self, points, width, color, alpha=1.0, dash=None):
        """A polyline with round ends; dash is (on, off) for a straight-line pattern."""
        if not dash:
            return self.lines([points], width, color, alpha)
        total, pieces, d = length(points), [], 0.0
        while d < total:
            piece = partial(points, min(1, (d + dash[0]) / total))
            head = partial(points, d / total) if d else [points[0]]
            pieces.append([head[-1], *piece[len(head) - 1 if d else 1:]])
            d += sum(dash)
        self.lines(pieces, width, color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0, line=None):
        """A disc, or a ring when line is given."""
        def paint(d, k, at):
            x, y = at(cx, cy)
            box = (x - r * k, y - r * k, x + r * k, y + r * k)
            if line:
                d.ellipse(box, outline=255, width=round(line * k))
            else:
                d.ellipse(box, fill=255)
        self._shape((cx - r, cy - r, cx + r, cy + r), paint, color, alpha)

    def arc(self, cx, cy, r, begin, end, width, color, alpha=1.0):
        """Part of a circle. Angles in degrees, clockwise from 3 o'clock."""
        steps = max(2, int(abs(end - begin) / 6))
        self.line([(cx + r * cos(radians(begin + (end - begin) * i / steps)),
                    cy + r * sin(radians(begin + (end - begin) * i / steps)))
                   for i in range(steps + 1)], width, color, alpha)

    def rect(self, x, y, w, h, color, radius=0, alpha=1.0, line=None,
             corners=(True, True, True, True)):
        """Corners run clockwise from the top left."""
        if w <= 0 or h <= 0:
            return
        r = min(radius, w / 2, h / 2)

        def paint(d, k, at):
            (x0, y0), (x1, y1) = at(x, y), at(x + w, y + h)
            style = dict(outline=255, width=round(line * k)) if line else dict(fill=255)
            d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), r * k, corners=corners, **style)
        self._shape((x, y, x + w, y + h), paint, color, alpha)

    def poly(self, points, color, alpha=1.0):
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        self._shape((min(xs), min(ys), max(xs), max(ys)),
                    lambda d, k, at: d.polygon([at(*p) for p in points], fill=255),
                    color, alpha)

    def arrow(self, x, y, dx, dy, color, size=18, alpha=1.0):
        """An arrowhead with its tip at x, y, pointing along the unit vector dx, dy."""
        bx, by, half = x - dx * size, y - dy * size, size * 0.42
        self.poly([(x, y), (bx - dy * half, by + dx * half), (bx + dy * half, by - dx * half)],
                  color, alpha)

    # -- ready-made parts --------------------------------------------------

    def panel(self, x, y, w, h, fill, border, radius=16, line=2, shadow=True, alpha=1.0):
        """A bordered box with a soft shadow."""
        a = alpha * self.alpha
        if a <= 0 or w <= 0 or h <= 0:
            return
        s = self.scale
        img, m = _panel(round(w), round(h), radius, fill, border, line, shadow, s)
        left, top = round((x - m) * s), round((y - m + self.dy) * s)
        crop = (max(0, -left), max(0, -top), min(img.width, self.img.width - left),
                min(img.height, self.img.height - top))
        if crop[2] <= crop[0] or crop[3] <= crop[1]:
            return
        img = img.crop(crop)
        if a < 1:
            img.putalpha(img.getchannel("A").point([round(v * a) for v in range(256)]))
        self.img.alpha_composite(img, (left + crop[0], top + crop[1]))

    def text(self, x, y, text, size, color, weight="regular", align="left", alpha=1.0):
        """Weights: regular, semibold, display, mono, mono-bold."""
        if alpha * self.alpha <= 0 or not text:
            return
        s = self.scale
        if align != "left":
            x -= text_width(text, size, weight) / (2 if align == "center" else 1)
        mask, pad = _text_mask(text, round(size * s), weight)
        self._put(mask, round(x * s) - pad, round((y + self.dy) * s - mask.height / 2),
                  color, alpha)

    def icon(self, name, cx, cy, size, color, alpha=1.0):
        if alpha * self.alpha <= 0:
            return
        s, px = self.scale, round(size * self.scale)
        self._put(icon(name, px), round(cx * s - px / 2),
                  round((cy + self.dy) * s - px / 2), color, alpha)
