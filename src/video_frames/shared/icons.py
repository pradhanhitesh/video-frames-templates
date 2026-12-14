"""Line icons on a 24-unit grid, drawn as masks so they take any colour."""
from functools import lru_cache
from math import cos, pi, sin

from PIL import Image

from .draw import ImageDraw


def _pen(d, k, width):
    """Stroke a polyline with round joins and ends."""
    def stroke(*points, closed=False):
        pts = [(x * k, y * k) for x, y in points]
        pts = pts + pts[:1] if closed else pts
        d.line(pts, fill=255, width=round(width * k))
        r = width * k / 2
        for x, y in pts:
            d.ellipse((x - r, y - r, x + r, y + r), fill=255)
    return stroke


def _server(d, k, w, stroke):
    for top in (3, 13):
        d.rounded_rectangle((2 * k, top * k, 22 * k, (top + 8) * k), 2.2 * k,
                            outline=255, width=round(w * k))
        stroke((6.5, top + 4), (6.5, top + 4))
        stroke((12, top + 4), (17.5, top + 4))


def _hexagon(d, k, w, stroke):
    stroke((12, 2), (20.7, 7), (20.7, 17), (12, 22), (3.3, 17), (3.3, 7), closed=True)


def _lock(d, k, w, stroke):
    d.rounded_rectangle((4 * k, 10.5 * k, 20 * k, 22 * k), 2.4 * k,
                        outline=255, width=round(w * k))
    r = w / 2
    d.arc(((7.5 - r) * k, (2.8 - r) * k, (16.5 + r) * k, (11.8 + r) * k), 180, 360,
          fill=255, width=round(w * k))
    stroke((7.5, 7.3), (7.5, 10.5))
    stroke((16.5, 7.3), (16.5, 10.5))
    stroke((12, 15.3), (12, 17.2))


def _check(d, k, w, stroke):
    stroke((4.5, 12.8), (9.8, 18), (19.5, 6.8))


def _cross(d, k, w, stroke):
    stroke((5.8, 5.8), (18.2, 18.2))
    stroke((18.2, 5.8), (5.8, 18.2))


def _ring(d, k, w, cx, cy, rx, ry=None, begin=0, end=360):
    """An ellipse outline centred on its radius, or part of one."""
    ry, h = ry or rx, w / 2
    d.arc(((cx - rx - h) * k, (cy - ry - h) * k, (cx + rx + h) * k, (cy + ry + h) * k),
          begin, end, fill=255, width=round(w * k))


def _box(d, k, w, x0, y0, x1, y1, r=2.2):
    d.rounded_rectangle((x0 * k, y0 * k, x1 * k, y1 * k), r * k, outline=255,
                        width=round(w * k))


def _user(d, k, w, stroke):
    _ring(d, k, w, 12, 7.2, 4.4)
    _ring(d, k, w, 12, 21.5, 8, 6.5, 180, 360)
    stroke((4, 21.5), (20, 21.5))


def _browser(d, k, w, stroke):
    _box(d, k, w, 1.5, 3.5, 22.5, 20.5)
    stroke((2.5, 9), (21.5, 9))
    stroke((5.6, 6.3), (5.6, 6.3))
    stroke((9, 6.3), (9, 6.3))


def _phone(d, k, w, stroke):
    _box(d, k, w, 6, 1.5, 18, 22.5, 2.8)
    stroke((11, 18.8), (13, 18.8))


def _database(d, k, w, stroke):
    _ring(d, k, w, 12, 5, 8, 2.8)
    for y in (12, 19):
        _ring(d, k, w, 12, y, 8, 2.8, 0, 180)
    stroke((4, 5), (4, 19))
    stroke((20, 5), (20, 19))


def _key(d, k, w, stroke):
    _ring(d, k, w, 7.3, 16.7, 4.4)
    stroke((10.5, 13.5), (21, 3))
    stroke((17.5, 6.5), (20.5, 9.5))
    stroke((14, 10), (16.4, 12.4))


def _cloud(d, k, w, stroke):
    for inset, fill in ((0, 255), (w, 0)):
        for x, y, r in ((7.2, 14.2, 5.7), (13.3, 10.6, 7), (18.2, 15.2, 4.7)):
            r -= inset
            d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), fill=fill)
        d.rectangle((7.2 * k, 12 * k, 18.2 * k, (19.9 - inset) * k), fill=fill)


def _queue(d, k, w, stroke):
    _box(d, k, w, 1.5, 6.5, 22.5, 17.5)
    for x in (8.7, 15.3):
        stroke((x, 7.5), (x, 16.5))


def _file(d, k, w, stroke):
    stroke((5, 2.2), (14, 2.2), (19.5, 7.7), (19.5, 21.8), (5, 21.8), closed=True)
    stroke((14, 2.2), (14, 7.7), (19.5, 7.7))
    stroke((8.8, 13), (15.7, 13))
    stroke((8.8, 17), (15.7, 17))


def _bucket(d, k, w, stroke):
    _ring(d, k, w, 12, 5.6, 9, 2.9)
    stroke((3, 5.6), (5.8, 19.5))
    stroke((21, 5.6), (18.2, 19.5))
    _ring(d, k, w, 12, 19.5, 6.2, 2.2, 0, 180)


def _container(d, k, w, stroke):
    _hexagon(d, k, w, stroke)
    stroke((3.3, 7), (12, 12), (20.7, 7))
    stroke((12, 12), (12, 22))


def _gear(d, k, w, stroke):
    teeth = _pen(d, k, w * 1.5)
    for i in range(8):
        c, s = cos(i * pi / 4), sin(i * pi / 4)
        teeth((12 + 7.4 * c, 12 + 7.4 * s), (12 + 9.4 * c, 12 + 9.4 * s))
    _ring(d, k, w, 12, 12, 6.8)
    _ring(d, k, w, 12, 12, 2.4)


def _clock(d, k, w, stroke):
    _ring(d, k, w, 12, 12, 9.5)
    stroke((12, 6.5), (12, 12), (15.8, 14.2))


def _gpu(d, k, w, stroke):
    _box(d, k, w, 4.5, 4.5, 19.5, 19.5)
    _box(d, k, w, 8.8, 8.8, 15.2, 15.2, 1)
    for v in (8.8, 15.2):
        for a, b in ((1.8, 4.5), (19.5, 22.2)):
            stroke((v, a), (v, b))
            stroke((a, v), (b, v))


def _model(d, k, w, stroke):
    hub, ends = (12, 12), ((4.2, 5), (4.2, 19), (19.8, 5), (19.8, 19))
    for x, y in ends:
        stroke(hub, (x, y))
    for x, y, r in (*((x, y, 2.6) for x, y in ends), (*hub, 3)):
        d.ellipse(((x - r) * k, (y - r) * k, (x + r) * k, (y + r) * k), fill=0)
        _ring(d, k, w, x, y, r - w / 2 + 0.4)


def _git(d, k, w, stroke):
    stroke((6, 8), (6, 16))
    stroke((18, 11), (17.3, 13), (15.4, 13.9), (8.4, 14.3), (6, 15.6))
    for x, y in ((6, 5.2), (6, 18.8), (18, 8.2)):
        _ring(d, k, w, x, y, 2.7)


def _sync(d, k, w, stroke):
    _ring(d, k, w, 12, 12, 8.2, None, 195, 338)
    _ring(d, k, w, 12, 12, 8.2, None, 15, 158)
    stroke((20.4, 3.6), (20.4, 9.2), (14.8, 9.2))
    stroke((3.6, 20.4), (3.6, 14.8), (9.2, 14.8))


def _heart(d, k, w, stroke):
    points = []
    for i in range(48):
        a = i * pi / 24
        points.append((12 + 0.6 * 16 * sin(a) ** 3, 11.2 - 0.6 * (
            13 * cos(a) - 5 * cos(2 * a) - 2 * cos(3 * a) - cos(4 * a))))
    stroke(*points, closed=True)


def _broken(d, k, w, stroke):
    _heart(d, k, w, stroke)
    stroke((12, 8), (9.6, 11.2), (13.6, 13.4), (11.8, 17))


def _pause(d, k, w, stroke):
    stroke((8, 6), (8, 18))
    stroke((16, 6), (16, 18))


def _calendar(d, k, w, stroke):
    _box(d, k, w, 2.5, 4.5, 21.5, 21.5)
    stroke((3.5, 10), (20.5, 10))
    for x in (8, 16):
        stroke((x, 2.4), (x, 6))
    for x in (8, 12, 16):
        stroke((x, 14), (x, 14))
    stroke((8, 17.8), (8, 17.8))


def _bolt(d, k, w, stroke):
    stroke((13.2, 2.2), (4.2, 13.8), (11.4, 13.8), (10.6, 21.8), (19.8, 10), (12.6, 10),
           closed=True)


def _chart(d, k, w, stroke):
    stroke((3, 3), (3, 21), (21.5, 21))
    for x, y in ((8, 14), (13, 9.5), (18, 5.5)):
        stroke((x, 16.8), (x, y))


def _minus(d, k, w, stroke):
    stroke((5.5, 12), (18.5, 12))


def _up(d, k, w, stroke):
    stroke((12, 19.2), (12, 5))
    stroke((5.8, 11), (12, 4.8), (18.2, 11))


BOLD = ("check", "cross", "pause", "minus", "up")
ICONS = {
    "user": _user, "browser": _browser, "phone": _phone, "server": _server,
    "database": _database, "cloud": _cloud, "bucket": _bucket, "queue": _queue,
    "file": _file, "container": _container, "hexagon": _hexagon, "gear": _gear,
    "gpu": _gpu, "model": _model, "key": _key, "lock": _lock, "clock": _clock,
    "git": _git, "sync": _sync, "bolt": _bolt, "calendar": _calendar, "chart": _chart,
    "heart": _heart, "heart-broken": _broken, "pause": _pause, "up": _up, "minus": _minus,
    "check": _check, "cross": _cross,
}


@lru_cache(maxsize=64)
def icon(name, px):
    """The icon as a px by px mask."""
    if name not in ICONS:
        raise ValueError(f"unknown icon {name!r}. Available: {', '.join(ICONS)}")
    big = Image.new("L", (px * 4, px * 4), 0)
    d, k = ImageDraw(big), px * 4 / 24
    width = 2.8 if name in BOLD else 2.0
    ICONS[name](d, k, width, _pen(d, k, width))
    return big.resize((px, px), Image.LANCZOS)
