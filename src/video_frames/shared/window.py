"""The window frame shared by the terminal, code and browser templates."""
from PIL import Image, ImageChops, ImageFilter

from .draw import ImageDraw, rounded_mask
from .themes import mix

DOTS = ("#ff5f57", "#febc2e", "#28c840")
BAR, RADIUS = 60, 18


def window(size, box, colors, scale=1, paint=None):
    """An empty window on a transparent full frame.

    paint(draw, rect) may add to the title bar; rect takes 1080p coordinates.
    """
    s, c = scale, colors
    x, y, w, h = box
    full = (size[0] * s, size[1] * s)
    outer = rounded_mask(size, box, RADIUS, s)
    inner = rounded_mask(size, (x + 2, y + 2, w - 4, h - 4), RADIUS - 2, s)

    img = Image.new("RGBA", full, (0, 0, 0, 0))
    shadow = ImageChops.offset(outer, 0, 22 * s).filter(ImageFilter.GaussianBlur(30 * s))
    img.putalpha(shadow.point(lambda v: int(v * 0.42)))

    # Painted flat first, then cut out with the rounded masks.
    face = Image.new("RGB", full, c["bg"])
    d = ImageDraw(face)

    def rect(x0, y0, x1, y1, col):
        d.rectangle((x0 * s, y0 * s, x1 * s - 1, y1 * s - 1), fill=col)

    rect(x, y, x + w, y + BAR, c["bar"])
    rect(x, y + BAR - 2, x + w, y + BAR, mix(c["bar"], c["border"], 0.6))
    if paint:
        paint(d, rect)

    img.paste(Image.new("RGB", full, c["border"]), (0, 0), outer)
    # paste() blends alpha too; lift it so the window itself is opaque.
    img.putalpha(ImageChops.lighter(img.getchannel("A"), outer))
    out = Image.composite(face, img.convert("RGB"), inner)
    for i, col in enumerate(DOTS):
        dot = rounded_mask(size, (x + 28 + i * 30, y + BAR // 2 - 9, 18, 18), 9, s)
        out.paste(Image.new("RGB", full, col), (0, 0), dot)
    out.putalpha(img.getchannel("A"))
    return out
