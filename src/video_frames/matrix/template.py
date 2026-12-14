"""Grids of coloured values: confusion matrix, correlation, attention, convolution.

    from video_frames.matrix import Matrix

    RESULT = Matrix([[86, 14], [9, 91]], rows=["Spam", "Normal"], cols=["Spam", "Normal"],
                    title="Confusion matrix", row_title="Actual", col_title="Predicted")

    def scene(fr, t, S, T):
        RESULT.draw(fr.img, t, highlight={("Spam", "Normal"): 0.5 * S})

Cues name a cell as (row, column); use None for a whole row or column, such as
("Spam", None).
"""
from ..shared.draw import check_inside, text_width
from ..shared.layout import known
from ..shared.pen import Pen
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, ease, rise, start

TITLE, LABEL = 34, 24
PAD, GAP = 44, 4            # panel padding, space between cells
CELL_MIN, CELL_MAX = 44, 150

# Light to dark for values from zero up; blue, grey and red for values around zero.
RAMP = {"light": ((229, 240, 254), (132, 185, 243), (37, 125, 224), (14, 61, 126)),
        "dark": ((38, 46, 72), (23, 87, 172), (51, 140, 237), (182, 213, 248))}
POLES = {"light": ((201, 58, 50), (239, 239, 239), (37, 112, 205)),
         "dark": ((235, 98, 99), (56, 56, 66), (51, 140, 237))}


def _mode(colors):
    return "light" if sum(colors["bg"]) > 380 else "dark"


def _blend(stops, p):
    p = clamp(p) * (len(stops) - 1)
    i = min(int(p), len(stops) - 2)
    return mix(stops[i], stops[i + 1], p - i)


def _ink(color):
    """White or near-black, whichever reads better on a colour."""
    light = 0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2]
    return (25, 25, 28) if light > 150 else (255, 255, 255)


class Matrix:
    """
    values:    list of rows.
    diverging: True for values around zero, such as correlations.
    top:       value with the strongest colour. Default: the largest one.
    fmt:       how a number is written, such as "{:.2f}"; None hides the numbers.
    """

    def __init__(self, values, rows, cols, title="", row_title="", col_title="", fmt="{:g}",
                 diverging=False, top=None, box=(360, 90, 1200, 900), theme="paper",
                 size=(1920, 1080), scale=1):
        self.values, self.rows, self.cols = [list(r) for r in values], list(rows), list(cols)
        self.title, self.row_title, self.col_title = title, row_title, col_title
        self.fmt, self.scale, self.colors = fmt, scale, load(theme)
        what = f"matrix {title!r}"
        if len(self.values) != len(rows) or any(len(r) != len(cols) for r in self.values):
            raise ValueError(f"{what}: values must be {len(rows)} rows of {len(cols)} numbers")
        if len(set(rows)) < len(rows) or len(set(cols)) < len(cols):
            raise ValueError(f"{what}: row and column names must be different from each other")
        flat = [v for r in self.values for v in r]
        if min(flat) < 0 and not diverging:
            raise ValueError(f"{what}: has values below zero, use diverging=True")
        top = top or max(map(abs, flat)) or 1
        mode = _mode(self.colors)
        self.fills = [[_blend(POLES[mode], (v / top + 1) / 2) if diverging
                       else _blend(RAMP[mode], v / top) for v in r] for r in self.values]

        self.side = max(text_width(row_title, LABEL, "semibold"),
                        *(text_width(r, LABEL) for r in self.rows)) + 20
        self.head = (52 if title else 0) + (40 if col_title else 0) + 40
        x, y, w, h = box
        cell = min((w - 2 * PAD - self.side) / len(cols), (h - 2 * PAD - self.head) / len(rows),
                   CELL_MAX)
        texts = [fmt.format(v) for v in flat] if fmt else []
        self.text = min(30, round(cell * 0.34))
        need = max([CELL_MIN, *(text_width(c, LABEL) + 12 for c in self.cols),
                    *(text_width(v, self.text, "semibold") + 10 for v in texts)])
        if cell < need:
            raise ValueError(f"{what}: each cell needs {need:.0f}px, there is room for "
                             f"{cell:.0f}px. Use a larger box, shorter names or fmt=None")
        self.cell = int(cell)
        inner = max(self.side + self.cell * len(cols), text_width(title, TITLE, "semibold"))
        pw, ph = inner + 2 * PAD, self.head + self.cell * len(rows) + 2 * PAD
        self.box = (round(x + (w - pw) / 2), round(y + (h - ph) / 2), round(pw), round(ph))
        check_inside(what, self.box, size)
        self.x0 = self.box[0] + PAD + self.side + (inner - self.side - self.cell * len(cols)) / 2
        self.y0 = self.box[1] + PAD + self.head

    def draw(self, img, t, at=0.0, highlight=None, alpha=1.0):
        """Draw the matrix at time t onto an RGBA frame, in place."""
        keys = [(r, c) for r in (*self.rows, None) for c in (*self.cols, None)][:-1]
        highlight = known(highlight, keys, "cell")
        c, s = self.colors, self.cell
        pen = Pen(img, self.scale, during(t, at) * alpha, rise(t, at))
        if pen.alpha <= 0:
            return
        x, y, w, h = self.box
        pen.panel(x, y, w, h, c["bg"], c["border"])
        ty = y + PAD + 14
        if self.title:
            pen.text(x + PAD, ty, self.title, TITLE, c["text"], "semibold")
            ty += 52
        pen.text(self.x0 + s * len(self.cols) / 2, ty, self.col_title, LABEL, c["dim"],
                 "semibold", "center")
        pen.text(self.x0 - 20, self.y0 - 22, self.row_title, LABEL, c["dim"], "semibold", "right")
        for j, name in enumerate(self.cols):
            pen.text(self.x0 + s * (j + 0.5), self.y0 - 22, name, LABEL, c["text"], align="center")
        lit = {k: during(t, v) for k, v in highlight.items()}
        strongest = max(lit.values(), default=0)
        begin = start(at) + 0.35
        marks = []
        for i, name in enumerate(self.rows):
            cy = self.y0 + s * (i + 0.5)
            pen.text(self.x0 - 20, cy, name, LABEL, c["text"], align="right")
            for j, col in enumerate(self.cols):
                p = ease((t - begin - 0.06 * (i + j)) / 0.4)
                on = max((lit.get(k, 0) for k in ((name, col), (name, None), (None, col))))
                strength = p * (1 - 0.72 * strongest * (1 - on))
                fill = self.fills[i][j]
                cx = self.x0 + s * j
                pen.rect(cx + GAP / 2, self.y0 + s * i + GAP / 2, s - GAP, s - GAP, fill, 6,
                         strength)
                if self.fmt:
                    ink = _ink(mix(c["bg"], fill, strength))
                    pen.text(cx + s / 2, cy, self.fmt.format(self.values[i][j]), self.text, ink,
                             "semibold", "center", strength)
                if on:
                    marks.append((cx, self.y0 + s * i, on))
        for cx, cy, on in marks:
            pen.rect(cx - 1, cy - 1, s + 2, s + 2, c["text"], 8, on, line=4)


class Convolution:
    """A kernel that slides over an image and fills in the feature map.

    image, kernel: lists of rows of numbers. The feature map is worked out from them.
    """

    def __init__(self, image, kernel, names=("Image", "Kernel", "Feature map"),
                 box=(120, 160, 1680, 760), theme="paper", size=(1920, 1080), scale=1):
        self.image, self.kernel = [list(r) for r in image], [list(r) for r in kernel]
        self.names, self.scale, self.colors = names, scale, load(theme)
        n, m, k, q = len(image), len(image[0]), len(kernel), len(kernel[0])
        if k > n or q > m:
            raise ValueError("convolution: the kernel is larger than the image")
        self.out = [[sum(image[i + a][j + b] * kernel[a][b] for a in range(k) for b in range(q))
                     for j in range(m - q + 1)] for i in range(n - k + 1)]
        x, y, w, h = box
        check_inside("convolution", box, size)
        cols = m + q + len(self.out[0])
        self.cell = int(min((w - 2 * PAD - 2 * 110) / cols, (h - 2 * PAD - 60) / n, 96))
        if self.cell < CELL_MIN:
            raise ValueError(f"convolution: cells would be {self.cell}px, the smallest readable "
                             f"size is {CELL_MIN}px. Use a smaller image")
        s = self.cell
        pw, ph = cols * s + 220 + 2 * PAD, n * s + 60 + 2 * PAD
        self.box = (x + (w - pw) / 2, y + (h - ph) / 2, pw, ph)
        left, mid = self.box[0] + PAD, self.box[1] + PAD + 60 + n * s / 2
        self.grids = []
        for g in (self.image, self.kernel, self.out):
            self.grids.append((left, mid - len(g) * s / 2))
            left += len(g[0]) * s + 110
        self.mid = mid

    def draw(self, img, t, slide, at=0.0, alpha=1.0):
        """slide: (start, end) times for the kernel's trip over the image."""
        c, s = self.colors, self.cell
        pen = Pen(img, self.scale, during(t, at) * alpha, rise(t, at))
        if pen.alpha <= 0:
            return
        mode = _mode(c)
        pen.panel(*self.box, c["bg"], c["border"])
        n, m = len(self.out), len(self.out[0])
        reach = (t - slide[0]) / (slide[1] - slide[0]) * n * m
        step = min(n * m - 1, max(0, int(reach)))
        row, col = divmod(step, m)
        on = during(t, slide[0] - 0.4) * (1 - during(t, slide[1] + 0.2))
        for which, (grid, (gx, gy), name) in enumerate(
                zip((self.image, self.kernel, self.out), self.grids, self.names)):
            pen.text(gx + len(grid[0]) * s / 2, gy - 30, name, 26, c["text"], "semibold", "center")
            signed = which > 0
            top = max(abs(v) for r in grid for v in r) or 1
            for i, values in enumerate(grid):
                for j, v in enumerate(values):
                    fill = (_blend(POLES[mode], (v / top + 1) / 2) if signed
                            else _blend(RAMP[mode], v / top * 0.8))
                    p = 1.0
                    if which == 2:
                        p = ease((reach - (i * m + j) - 0.25) / 0.5)
                        pen.rect(gx + j * s + 2, gy + i * s + 2, s - 4, s - 4, c["bar"], 6)
                    pen.rect(gx + j * s + 2, gy + i * s + 2, s - 4, s - 4, fill, 6, p)
                    pen.text(gx + (j + 0.5) * s, gy + (i + 0.5) * s, f"{v:g}", round(s * 0.34),
                             _ink(fill), "semibold", "center", p)
        (ax, ay), (kx, ky), (ox, oy) = self.grids
        k, q = len(self.kernel), len(self.kernel[0])
        accent = c["orange"]
        pen.rect(ax + col * s - 1, ay + row * s - 1, q * s + 2, k * s + 2, accent, 9, on, line=6)
        pen.rect(kx - 1, ky - 1, q * s + 2, k * s + 2, accent, 9, on, line=6)
        pen.rect(ox + col * s - 1, oy + row * s - 1, s + 2, s + 2, accent, 9, on, line=6)
        pen.text(kx - 55, self.mid + 16, "*", 64, c["dim"], "semibold", "center")
        pen.text(ox - 55, self.mid, "=", 48, c["dim"], "semibold", "center")
