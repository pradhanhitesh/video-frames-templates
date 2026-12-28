"""Boxes inside boxes, with a camera that zooms in and out.

    from video_frames.nested import Layer, Nested

    STACK = Nested([Layer("AI", "The umbrella term"), Layer("Machine learning"),
                    Layer("Deep learning")])

    def scene(fr, t, S, T):
        STACK.draw(fr.img, t, at={"Machine learning": 0.2 * S, "Deep learning": 0.4 * S},
                   zoom=[(0.5 * S, "Deep learning"), (0.8 * S, None)])

Layers run from the outside in, and cues name a layer by its title. zoom moves the
camera to a layer, or back to the whole picture with None. While zoomed in, the outer
layers run past the edges of the frame.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import ceil, floor

from PIL import Image

from ..shared.draw import ImageDraw, check_inside, sans, text_width, tinted
from ..shared.layout import known
from ..shared.pen import CAP, Pen
from ..shared.themes import load, mix
from ..shared.timing import clamp, during

INSET = 34          # between the sides of one box and the next
RADIUS = 26
STAGGER = 0.45      # seconds between layers without an `at` cue
MOVE = 1.4          # seconds a zoom takes
DIMMED = 0.65       # how far a dimmed layer fades into its background
SHARP = 3           # text is drawn this much larger, so it stays sharp when zoomed


@dataclass
class Layer:
    title: str
    body: str = ""
    accent: str = "blue"


@lru_cache(maxsize=64)
def _label(text, px, weight):
    """Text as (mask, padding), with its capitals centred vertically."""
    f, pad = sans(px, weight), ceil(px * 0.3)
    mask = Image.new("L", (ceil(f.getlength(text)) + 2 * pad, ceil(px * 1.5) + 2 * pad), 0)
    ImageDraw(mask).text((pad, round(mask.height / 2 + px * CAP)), text, font=f, fill=255,
                         anchor="ls")
    return mask, pad


class Nested:
    """
    layers:     from the outside in, each with its own title.
    box:        (x, y, width, height) of the outermost layer.
    title_size: size of the titles; the text next to them is smaller.
    """

    def __init__(self, layers, box=(120, 90, 1680, 900), title_size=38, theme="paper",
                 size=(1920, 1080), scale=1):
        self.layers, self.box, self.scale = list(layers), box, scale
        self.title_size, self.body_size = title_size, round(title_size * 0.72)
        self.colors = load(theme)
        check_inside("nested boxes", box, size)
        names = [layer.title for layer in self.layers]
        if not names or len(set(names)) < len(names):
            raise ValueError("nested boxes need at least one layer, each with its own title")
        x, y, w, h = box
        row = round(title_size * 2.3)       # height of a title row
        self.rects = {}
        for i, layer in enumerate(self.layers):
            last = i == len(names) - 1
            title = text_width(layer.title, title_size, "semibold")
            body = text_width(layer.body, self.body_size)
            # The innermost layer has its text in the middle, the others in one row.
            need_w = (max(title, body) if last else title + body + 28) + 2 * INSET
            need_h = row + (round(self.body_size * 1.5) if last and layer.body else 0)
            if w < need_w or h < need_h:
                raise ValueError(
                    f"layer {layer.title!r} needs {need_w:.0f}x{need_h}px, but only "
                    f"{w}x{h}px are left. Use fewer layers, shorter text, a smaller "
                    f"title_size or a larger box")
            self.rects[layer.title] = (x, y, w, h)
            x, y, w, h = x + INSET, y + row, w - 2 * INSET, h - row - INSET
        self.row = row
        self._last = None       # (state, picture) of the previous frame

    # -- camera ------------------------------------------------------------

    def _view(self, name):
        """(zoom, centre x, centre y) that fits a layer into the box."""
        x, y, w, h = self.rects[name] if name else self.box
        return min(self.box[2] / w, self.box[3] / h), x + w / 2, y + h / 2

    def _camera(self, t, zoom):
        view = self._view(None)
        for time, name in sorted(zoom, key=lambda z: z[0]):
            p = clamp((t - time) / MOVE)
            if p <= 0:
                break
            view = self._between(view, self._view(name), p * p * (3 - 2 * p))
        return view

    @staticmethod
    def _between(a, b, p):
        if p >= 1:
            return b
        k = a[0] * (b[0] / a[0]) ** p
        # Tied to the visible width, so the camera zooms towards one fixed point.
        q = p if abs(a[0] - b[0]) < 1e-6 else (1 / k - 1 / a[0]) / (1 / b[0] - 1 / a[0])
        return k, a[1] + (b[1] - a[1]) * q, a[2] + (b[2] - a[2]) * q

    # -- drawing -----------------------------------------------------------

    def draw(self, img, t, at=None, highlight=None, dim=None, zoom=(), alpha=1.0):
        """Draw the layers at time t onto an RGBA frame, in place.

        at, highlight and dim map a title to a cue. Without an `at` cue, layers appear
        one after another. zoom is [(time, title or None), ...].
        """
        names = list(self.rects)
        at, highlight, dim = (known(c, names, "layer") for c in (at, highlight, dim))
        known({name: 0 for _, name in zoom if name is not None}, names, "layer")
        states = tuple((during(t, at.get(n, i * STAGGER)), during(t, highlight.get(n)),
                        during(t, dim.get(n))) for i, n in enumerate(names))
        if alpha <= 0 or not any(shown for shown, _, _ in states):
            return
        state = (img.size, self._camera(t, zoom), states)
        if self._last is None or self._last[0] != state:
            self._last = state, self._picture(*state)
        picture = self._last[1]
        if alpha < 1:
            picture = picture.copy()
            picture.putalpha(picture.getchannel("A").point(lambda v: int(v * alpha)))
        img.alpha_composite(picture)

    def _picture(self, size, camera, states):
        img = Image.new("RGBA", size, (*self.colors["bg"], 0))
        k, cx, cy = camera
        mx, my = self.box[0] + self.box[2] / 2, self.box[1] + self.box[3] / 2
        c = self.colors
        for i, (layer, (shown, lit, faint)) in enumerate(zip(self.layers, states)):
            if shown <= 0:
                continue
            x, y, w, h = self.rects[layer.title]
            x, y, w, h = mx + (x - cx) * k, my + (y - cy) * k, w * k, h * k
            accent = c[layer.accent]
            fill = mix(c["bg"], accent, 0.045 * i + 0.1 * lit)

            def tone(color):
                return mix(color, fill, DIMMED * faint)

            self._frame(img, (x, y, w, h), (2 + 2 * lit) * k ** 0.5, RADIUS * k, fill,
                        tone(mix(c["border"], accent, lit)), shown)
            title, body = tone(mix(c["text"], accent, lit)), tone(c["dim"])
            if i == len(self.layers) - 1:
                gap = self.body_size * 1.5 * k if layer.body else 0
                middle = y + h / 2
                self._text(img, x + w / 2, middle - gap / 2, layer.title, self.title_size,
                           k, title, "semibold", shown, centred=True)
                self._text(img, x + w / 2, middle + gap / 2, layer.body, self.body_size,
                           k, body, "regular", shown, centred=True)
            else:
                middle = y + self.row * k / 2
                self._text(img, x + INSET * k, middle, layer.title, self.title_size, k,
                           title, "semibold", shown)
                width = text_width(layer.body, self.body_size) * k
                self._text(img, x + w - INSET * k - width, middle, layer.body,
                           self.body_size, k, body, "regular", shown)
        return img

    def _frame(self, img, rect, line, radius, fill, border, alpha):
        """A bordered box. Parts far outside the frame are left out."""
        x, y, w, h = rect
        far = radius + 40
        x1 = min(x + w, img.width / self.scale + far)
        y1 = min(y + h, img.height / self.scale + far)
        x, y = max(x, -far), max(y, -far)
        pen = Pen(img, self.scale, alpha)
        # The fill stops under the border, so that neither shows through in a fade.
        half = line / 2
        pen.rect(x + half, y + half, x1 - x - line, y1 - y - line, fill, radius - half)
        pen.rect(x, y, x1 - x, y1 - y, border, radius, line=line)

    def _text(self, img, x, y, text, size, zoom, color, weight, alpha, centred=False):
        """Text at any zoom, placed between pixels so that it doesn't shake."""
        if not text:
            return
        mask, pad = _label(text, size * self.scale * SHARP, weight)
        k = zoom / SHARP                    # frame pixels per mask pixel
        left, top = x * self.scale - pad * k, y * self.scale - mask.height * k / 2
        if centred:
            left = x * self.scale - mask.width * k / 2
        # Whole pixels inside the text; its padding is wide enough to lose the rest.
        x0, y0 = max(0, ceil(left)), max(0, ceil(top))
        x1 = min(img.width, floor(left + mask.width * k))
        y1 = min(img.height, floor(top + mask.height * k))
        if x1 <= x0 or y1 <= y0:
            return
        part = mask.resize((x1 - x0, y1 - y0), Image.BICUBIC,
                           box=((x0 - left) / k, (y0 - top) / k,
                                min(mask.width, (x1 - left) / k),
                                min(mask.height, (y1 - top) / k)))
        if alpha < 1:
            part = part.point(lambda v: int(v * alpha))
        img.alpha_composite(tinted(part, color), (x0, y0))
