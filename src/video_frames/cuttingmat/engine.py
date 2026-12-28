"""Drawing for the cutting mat: easing, paint, text, rough paper edges and frames.

This theme is drawn with skia-python instead of Pillow, for its shadows, paths and rotation.
Everything is placed in 1080p pixels; `render(..., scale=2)` draws the same picture in 4K.
"""
import math
import random
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

try:
    import skia
except ImportError as e:
    raise ImportError(
        "the cuttingmat theme needs skia-python: run `pip install -e .` again. On Linux it "
        "also needs system libraries: apt install libegl1 libgl1") from e

W, H = 1920, 1080
PAPER_FPS = 12          # paper moves in steps, like stop motion; the video itself can be 30 fps

HERE = Path(__file__).parent
FONTS = {"head": HERE / "fonts" / "BowlbyOne-Regular.ttf",
         "bold": HERE / "fonts" / "FamiljenGrotesk-Bold.ttf",
         "medium": HERE / "fonts" / "FamiljenGrotesk-Medium.ttf",
         "mono": HERE.parent / "shared" / "fonts" / "DejaVuSansMono.ttf"}
LINEAR = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


# -- time ------------------------------------------------------------------

def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def seg(t, a, b):
    """0 before a, 1 after b, straight in between."""
    return clamp((t - a) / (b - a))


def settle(x):
    """Fast, then slower: something put down."""
    return 1 - (1 - clamp(x)) ** 3


def slide(x):
    """Slow, fast, slow: something pushed along the table."""
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2


def lerp(a, b, p):
    return a + (b - a) * p


# -- paint -----------------------------------------------------------------

def color(h, a=1.0):
    return skia.Color(int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16), round(255 * clamp(a)))


def fill(h, a=1.0, blur=0):
    p = skia.Paint(Color=color(h, a), AntiAlias=True)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def stroke(h, w, a=1.0, dash=None, blur=0, trim=None):
    """trim: draw only this share of the path, from its start."""
    p = fill(h, a, blur)
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeWidth(w)
    p.setStrokeCap(skia.Paint.kRound_Cap)
    p.setStrokeJoin(skia.Paint.kRound_Join)
    if dash:
        p.setPathEffect(skia.DashPathEffect.Make(list(dash), 0))
    if trim is not None and trim < .999:
        p.setPathEffect(skia.TrimPathEffect.Make(0, max(trim, 1e-4)))
    return p


# -- text ------------------------------------------------------------------

@lru_cache(None)
def _face(name):
    face = skia.Typeface.MakeFromFile(str(FONTS[name]))
    if face is None:
        raise FileNotFoundError(FONTS[name])
    return face


@lru_cache(4096)
def _font(name, size):
    f = skia.Font(_face(name), size)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    f.setSubpixel(True)
    f.setHinting(skia.FontHinting.kNone)
    return f


def width(s, font, size):
    return _font(font, size).measureText(s)


def text(c, s, x, y, size, font, ink, align="left"):
    """y is the baseline."""
    if not s:
        return
    if align != "left":
        x -= width(s, font, size) / (2 if align == "center" else 1)
    c.drawString(s, x, y, _font(font, size), fill(ink))


def fit(s, font, size, room, smallest=22):
    """The largest size up to `size` at which s is not wider than room."""
    while width(s, font, size) > room:
        size -= 1
        if size < smallest:
            raise ValueError(f"{s!r} doesn't fit in {room:.0f} px. Shorten it or use a wider piece")
    return size


def lines(s, font, size, room):
    """Break s into lines no wider than room. A newline always breaks."""
    out = []
    for block in s.split("\n"):
        line = ""
        for word in block.split():
            longer = f"{line} {word}".strip()
            if line and width(longer, font, size) > room:
                out.append(line)
                longer = word
            line = longer
        out.append(line)
    return out


# -- shapes ----------------------------------------------------------------

def poly(points, close=True):
    p = skia.Path()
    p.moveTo(*points[0])
    for q in points[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p


def box(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def circle(r, n=30):
    return [(r * math.cos(i * math.tau / n), r * math.sin(i * math.tau / n)) for i in range(n)]


def rounded(x, y, w, h, r):
    return skia.RRect.MakeRectXY(skia.Rect(x, y, x + w, y + h), r, r)


def rough(points, amount=1.5, step=26, seed=0):
    """A polygon whose edges look cut by hand."""
    r, pts = random.Random(seed), []
    for a, b in zip(points, points[1:] + points[:1]):
        n = max(1, int(math.dist(a, b) / step))
        for i in range(n):
            f, j = i / n, amount if i else amount * .5
            pts.append((lerp(a[0], b[0], f) + r.uniform(-j, j),
                        lerp(a[1], b[1], f) + r.uniform(-j, j)))
    return poly(pts)


# -- pictures that are drawn once and reused ---------------------------------

def resolution(c, scale=1.0):
    """Pixels per unit needed to draw something sharply on this canvas, as a whole number."""
    m = c.getTotalMatrix()
    return max(1, math.ceil(math.hypot(m.getScaleX(), m.getSkewY()) * scale - .25))


def picture(w, h, paint, size):
    """A drawing of w by h, stored with `size` pixels per unit."""
    s = skia.Surface(math.ceil(w * size), math.ceil(h * size))
    c = s.getCanvas()
    c.scale(size, size)
    paint(c)
    return s.makeImageSnapshot()


def paste(c, img, x, y, size, a=1.0):
    """Draw a picture() with its top left corner at x, y."""
    w, h = img.width() / size, img.height() / size
    p = skia.Paint()
    p.setAlphaf(clamp(a))
    c.drawImageRect(img, skia.Rect(x, y, x + w, y + h), LINEAR, p)


@lru_cache(None)
def _noise(w, h, dark, light, seed):
    n = np.random.default_rng(seed).random((h // 2 + 1, w // 2 + 1))
    n = np.kron(n, np.ones((2, 2)))[:h, :w]
    px = np.zeros((h, w, 4), np.uint8)
    low = n < .5
    px[..., 3] = (np.where(low, dark, light) * np.abs(n - .5) * 2 * 255).astype(np.uint8)
    px[..., :3] = np.where(low, 0, px[..., 3])[..., None]
    return skia.Image.fromarray(px, colorType=skia.kRGBA_8888_ColorType, copy=True)


def grain(c, x, y, w, h, dark=.10, light=.13, seed=3):
    """Paper texture over a rectangle."""
    w, h = math.ceil(w), math.ceil(h)
    c.drawImageRect(_noise(w, h, dark, light, seed), skia.Rect(x, y, x + w, y + h), LINEAR)


# -- frames ----------------------------------------------------------------

def on_twelves(t):
    """Time in steps of 1/12 s. Paper that glides at 30 fps looks like a computer drew it."""
    return math.floor(t * PAPER_FPS + 1e-6) / PAPER_FPS


def render(draw, scale=1):
    """Call draw(canvas) on an empty frame and return it as an RGB image."""
    surface = skia.Surface(W * scale, H * scale)
    c = surface.getCanvas()
    c.scale(scale, scale)
    draw(c)
    px = surface.toarray(colorType=skia.kRGBA_8888_ColorType)
    return Image.fromarray(np.ascontiguousarray(px[..., :3]))
