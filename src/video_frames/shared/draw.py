"""Drawing helpers on top of Pillow. Boxes are (x, y, w, h) in 1080p pixels.

Import ImageDraw from here. It is Pillow's class, not the ImageDraw.Draw
function, so a 4K wrapper that patches that function does not scale twice.
"""
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter
from PIL.ImageDraw import ImageDraw
from PIL.ImageFont import FreeTypeFont

FONTS = Path(__file__).parent / "fonts"


@lru_cache(maxsize=64)
def mono(px, bold=False):
    """The monospaced font at an exact pixel size (multiply by scale first)."""
    return FreeTypeFont(str(FONTS / f"DejaVuSansMono{'-Bold' if bold else ''}.ttf"), px)


@lru_cache(maxsize=64)
def sans(px, weight="regular"):
    """Inter at an exact pixel size. Weights: regular, semibold, display."""
    name = {"regular": "Inter-Regular", "semibold": "Inter-SemiBold",
            "display": "InterDisplay-Bold"}[weight]
    return FreeTypeFont(str(FONTS / f"{name}.ttf"), px)


def font(px, weight="regular"):
    """Any of the fonts: regular, semibold, display, mono, mono-bold."""
    return mono(px, weight == "mono-bold") if weight.startswith("mono") else sans(px, weight)


@lru_cache(maxsize=4096)
def text_width(text, size, weight="regular"):
    """Width in 1080p pixels. The same at every scale, so layouts never shift."""
    return font(size * 4, weight).getlength(text) / 4


def wrap(text, size, width, weight="regular"):
    """Split text into lines that fit the width. Raises if a word is too long."""
    lines = []
    for paragraph in text.split("\n") if text else []:
        line = ""
        for word in paragraph.split():
            if text_width(word, size, weight) > width:
                raise ValueError(f"{word!r} is wider than the {width:.0f}px available "
                                 f"at {size}px text")
            joined = f"{line} {word}".strip()
            if text_width(joined, size, weight) > width:
                lines.append(line)
                line = word
            else:
                line = joined
        lines.append(line)
    return lines


def check_inside(what, box, size):
    """Raise if a box runs off the frame."""
    x, y, w, h = box
    if x < 0 or y < 0 or x + w > size[0] or y + h > size[1]:
        raise ValueError(f"{what} at x={x:.0f} y={y:.0f} w={w:.0f} h={h:.0f} runs off "
                         f"the {size[0]}x{size[1]} frame")


class Sprite:
    """A picture drawn once and composited many times. x, y are 1080p pixels."""

    def __init__(self, image, x, y, scale=1):
        self.image, self.x, self.y, self.scale = image, x, y, scale

    def paste(self, img, alpha=1.0, dy=0.0):
        if alpha <= 0:
            return
        x, y = round(self.x * self.scale), round((self.y + dy) * self.scale)
        src = self.image
        crop = (max(0, -x), max(0, -y),
                min(src.width, img.width - x), min(src.height, img.height - y))
        if crop[2] <= crop[0] or crop[3] <= crop[1]:
            return
        src = src.crop(crop)
        if alpha < 1:
            src.putalpha(src.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(src, (x + crop[0], y + crop[1]))


def tinted(mask, color):
    """A mask filled with one colour."""
    img = Image.new("RGBA", mask.size, (*color, 0))
    img.putalpha(mask)
    return img


def rounded(w, h, radius, scale=1):
    """Antialiased rounded-rectangle mask (Pillow draws hard edges)."""
    ss = 4 if scale == 1 else 2
    w, h = round(w * scale), round(h * scale)
    big = Image.new("L", (w * ss, h * ss), 0)
    ImageDraw(big).rounded_rectangle((0, 0, w * ss - 1, h * ss - 1),
                                     radius * scale * ss, fill=255)
    return big.resize((w, h), Image.LANCZOS)


def rounded_mask(size, box, radius, scale=1):
    """The same mask, placed on an otherwise empty frame."""
    x, y, w, h = box
    mask = Image.new("L", (size[0] * scale, size[1] * scale), 0)
    mask.paste(rounded(w, h, radius, scale), (round(x * scale), round(y * scale)))
    return mask


def panel(w, h, radius, fill, border, line=2, shadow=True, scale=1):
    """A rounded box as (image, margin). The margin leaves room for the shadow."""
    m = 48 if shadow else 0
    size = (round((w + 2 * m) * scale), round((h + 2 * m) * scale))
    outer = Image.new("L", size, 0)
    outer.paste(rounded(w, h, radius, scale), (m * scale, m * scale))
    inner = Image.new("L", size, 0)
    inner.paste(rounded(w - 2 * line, h - 2 * line, radius - line, scale),
                ((m + line) * scale, (m + line) * scale))
    img = tinted(outer, border)
    if shadow:
        soft = ImageChops.offset(outer, 0, 8 * scale).filter(
            ImageFilter.GaussianBlur(14 * scale))
        under = tinted(soft.point(lambda v: int(v * 0.16)), (18, 20, 28))
        under.alpha_composite(img)
        img = under
    img.alpha_composite(tinted(inner, fill))
    return img, m
