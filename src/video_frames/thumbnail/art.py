"""The pictures a thumbnail can show. Each is a function (pen, colors, accent, box, options).

They use few, thick shapes, because a thumbnail is often seen 170 pixels wide.
"""
from math import hypot
from pathlib import Path

from PIL import Image, ImageOps

from ..shared.dotted import dots, dotted_box
from ..shared.draw import rounded, text_width
from ..shared.icons import ICONS
from ..shared.themes import mix

LINE, DOT, RADIUS, HEAD = 9, 13, 30, 40


def _fit(text, size, width, weight="display"):
    """The size, made smaller if the text is wider than the space for it."""
    size = min(size, int(size * width / max(1, text_width(text, size, weight))))
    if size < 40:
        raise ValueError(f"{text!r} is too long for a thumbnail picture")
    return size


def _labelled(pen, colors, x, y, w, h, text, size, fill=None):
    pen.rect(x, y, w, h, fill or colors["bg"], RADIUS)
    pen.rect(x, y, w, h, fill or colors["border"], RADIUS, line=LINE)
    pen.text(x + w / 2, y + h / 2, text, _fit(text, size, w - 50),
             colors["bg"] if fill else colors["text"], "display", "center")


def _path(pen, colors, begin, end):
    """A straight dotted line with an arrowhead at its end."""
    far = hypot(end[0] - begin[0], end[1] - begin[1])
    dx, dy = (end[0] - begin[0]) / far, (end[1] - begin[1]) / far
    dots(pen, [begin, (end[0] - dx * (HEAD + 8), end[1] - dy * (HEAD + 8))], DOT,
         colors["border"])
    pen.arrow(*end, dx, dy, colors["border"], HEAD)


def _icon(pen, name, cx, cy, size, color):
    if name not in ICONS:
        raise ValueError(f"no icon named {name!r}. Available: {', '.join(ICONS)}")
    pen.icon(name, cx, cy, size, color)


def flow(pen, colors, accent, box, label, result="?"):
    """A dotted line into a box, and a big result coming out."""
    x, y, w, h = box
    mid, side = y + h / 2, w * 0.44
    left = x + w * 0.17
    _path(pen, colors, (x, mid), (left - 14, mid))
    _labelled(pen, colors, left, mid - side / 2, side, side, label, 170)
    _path(pen, colors, (left + side + 28, mid), (x + w * 0.75, mid))
    pen.text(x + w * 0.885, mid, result, _fit(result, 420, w * 0.23), accent, "display",
             "center")


def pixels(pen, colors, accent, box, rows, highlight=()):
    """A grid of digits: 0 is white, 9 is dark. highlight lists (row, column) cells."""
    if not rows or len({len(r) for r in rows}) != 1 or not all(r.isdigit() for r in rows):
        raise ValueError("pixels needs rows of digits that are all equally long")
    x, y, w, h = box
    cell = min(w / len(rows[0]), h / len(rows))
    x += (w - cell * len(rows[0])) / 2
    y += (h - cell * len(rows)) / 2
    lit = {tuple(c) for c in highlight}
    for r, row in enumerate(rows):
        for c, digit in enumerate(row):
            dark = int(digit) / 9
            ink = accent if (r, c) in lit else colors["text"]
            fill = mix(colors["bg"], ink, dark * 0.92)
            left, top = x + c * cell, y + r * cell
            pen.rect(left + 1.5, top + 1.5, cell - 3, cell - 3, fill, 6)
            pen.text(left + cell / 2, top + cell / 2, digit, round(cell * 0.5),
                     colors["bg"] if dark > 0.45 else colors["dim"], "semibold", "center")


def prompt(pen, colors, accent, box, text):
    """A chat input with a cursor after the text."""
    x, y, w, h = box
    tall = min(h, 250)
    y += (h - tall) / 2
    mid, send = y + tall / 2, tall * 0.29
    pen.rect(x, y, w, tall, colors["bg"], 60)
    pen.rect(x, y, w, tall, colors["border"], 60, line=LINE)
    size = _fit(text, 120, w - 4 * send - 130, "semibold")
    pen.text(x + 70, mid, text, size, colors["text"], "semibold")
    pen.rect(x + 70 + text_width(text, size, "semibold") + 18, mid - size * 0.56, 12,
             size * 1.12, accent, 4)
    pen.circle(x + w - send - 40, mid, send, accent)
    _icon(pen, "up", x + w - send - 40, mid, send * 1.1, colors["bg"])


def room(pen, colors, accent, box, label, icons=("file", "database", "phone")):
    """A box shut in a dotted room, with up to three icons out of reach."""
    if not 1 <= len(icons) <= 3:
        raise ValueError(f"room has space for 1 to 3 icons, got {len(icons)}")
    x, y, w, h = box
    side = w * 0.66
    dotted_box(pen, x, y, side, h, colors["border"], 50, DOT)
    inner = side * 0.66
    _labelled(pen, colors, x + (side - inner) / 2, y + (h - inner * 0.8) / 2, inner,
              inner * 0.8, label, 150, fill=accent)
    for i, name in enumerate(icons):
        _icon(pen, name, x + w * 0.86, y + h * (i + 0.5) / len(icons), 170, colors["text"])


def loop(pen, colors, accent, box, labels, gate=None):
    """Four boxes in a circle. gate (0 to 3) puts a red bar on the line after that box."""
    if len(labels) != 4:
        raise ValueError(f"loop needs 4 labels, got {len(labels)}")
    if gate not in (None, 0, 1, 2, 3):
        raise ValueError(f"gate must be 0 to 3 or None, not {gate!r}")
    x, y, w, h = box
    bw, bh = w * 0.36, h * 0.33
    spots = [(x, y), (x + w - bw, y), (x + w - bw, y + h - bh), (x, y + h - bh)]
    size = min(_fit(label, 90, bw - 50) for label in labels)
    space = 18
    for i, ((bx, by), label) in enumerate(zip(spots, labels)):
        nx, ny = spots[(i + 1) % 4]
        if by == ny:
            d = 1 if nx > bx else -1
            line = [((bx + bw if d > 0 else bx) + d * space, by + bh / 2),
                    ((nx if d > 0 else nx + bw) - d * space, by + bh / 2)]
        else:
            d = 1 if ny > by else -1
            line = [(bx + bw / 2, (by + bh if d > 0 else by) + d * space),
                    (bx + bw / 2, (ny if d > 0 else ny + bh) - d * space)]
        _path(pen, colors, *line)
        if gate == i:
            mx, my = (line[0][0] + line[1][0]) / 2, (line[0][1] + line[1][1]) / 2
            across = 80
            ends = ([(mx, my - across), (mx, my + across)] if by == ny
                    else [(mx - across, my), (mx + across, my)])
            pen.line(ends, 44, colors["page"])
            pen.line(ends, 28, colors["red"])
        _labelled(pen, colors, bx, by, bw, bh, label, size)


def symbol(pen, colors, accent, box, icon):
    """One icon on a block of colour."""
    x, y, w, h = box
    side = min(w, h) * 0.9
    pen.rect(x + (w - side) / 2, y + (h - side) / 2, side, side, accent, 70)
    _icon(pen, icon, x + w / 2, y + h / 2, side * 0.58, colors["bg"])


def picture(pen, colors, accent, box, file):
    """An image file, such as a photo or a frame of the video, cropped to fill the space."""
    x, y, w, h = box
    s = pen.scale
    with Image.open(Path(file)) as img:
        img = ImageOps.fit(ImageOps.exif_transpose(img).convert("RGBA"),
                           (round(w * s), round(h * s)), Image.LANCZOS)
    card = Image.new("RGBA", img.size)
    card.paste(img, (0, 0), rounded(w, h, RADIUS, s))
    pen.img.alpha_composite(card, (round(x * s), round(y * s)))
    pen.rect(x, y, w, h, colors["border"], RADIUS, line=LINE)


ART = {f.__name__: f for f in (flow, pixels, prompt, room, loop, symbol, picture)}
