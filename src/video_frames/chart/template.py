"""Animated bars, lines, scatter plots and meters.

    from video_frames.chart import LineChart

    LOSS = LineChart(range(1, 6), {"Training": [2.1, 1.2, 0.8, 0.6, 0.5],
                                   "Validation": [2.2, 1.4, 1.1, 1.0, 1.1]},
                     title="Loss", x_title="Epoch")

    def scene(fr, t, S, T):
        LOSS.draw(fr.img, t, at=0.0, seconds=0.6 * S)

Series colours come in a fixed order that stays distinct for colour-blind viewers.
"""
from math import ceil, floor, log10

from ..shared.draw import check_inside, text_width
from ..shared.layout import known
from ..shared.pen import Pen, partial
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, ease, rise, start

# Checked for colour-blind separation in this order, on white and on #1e1e2e.
SERIES = {"light": ((37, 125, 224), (244, 114, 48), (0, 184, 148), (242, 166, 0)),
          "dark": ((51, 140, 237), (231, 102, 36), (0, 168, 136), (210, 142, 5))}
TITLE, LABEL = 34, 24
PAD = 40
BAR_MAX = 64        # thickest bar


def series_colors(colors):
    return SERIES["light" if sum(colors["bg"]) > 380 else "dark"]


def ticks(low, high, count=5):
    """Round numbers that cover the range."""
    if high <= low:
        high = low + 1
    raw = (high - low) / count
    unit = 10 ** floor(log10(raw))
    step = next(m * unit for m in (1, 2, 2.5, 5, 10) if m * unit >= raw * 0.999)
    first = floor(low / step + 1e-9)
    last = ceil(high / step - 1e-9)
    return [round(i * step, 10) for i in range(first, last + 1)]


def number(v, unit="", decimals=None):
    if decimals is None:
        decimals = 0 if abs(v) >= 1000 else len(f"{v:g}".partition(".")[2])
    return f"{v:,.{decimals}f}{unit}"


def places(values):
    """Decimals that a set of tick labels should share."""
    return max(len(f"{v:g}".partition(".")[2]) for v in values)


class _Plot:
    """Panel, title, axes, grid, legend and limit line."""

    def __init__(self, what, title, box, theme, size, scale, unit, limit, legend=()):
        self.title, self.scale, self.colors, self.unit = title, scale, load(theme), unit
        self.what, self.limit, self.legend = f"{what} {title!r}", limit, list(legend)
        self.series = series_colors(self.colors)
        self.box = box or (200, 130, size[0] - 400, size[1] - 260)
        if len(self.box) != 4:
            raise ValueError(f"{self.what}: box is (x, y, width, height)")
        check_inside(self.what, self.box, size)

    def _axes(self, y_ticks, right=0, x_title="", y_title=""):
        """Work out the plot area once the tick labels are known."""
        self.y_ticks, self.x_title, self.y_title = y_ticks, x_title, y_title
        x, y, w, h = self.box
        self.y_labels = [number(v, self.unit, places(y_ticks)) for v in y_ticks]
        wide = max(text_width(v, LABEL) for v in self.y_labels)
        if self.limit:
            # The limit's name sits beside the plot, clear of the marks.
            right = max(right, 16 + max(text_width(self.limit[1], LABEL, "semibold"),
                                        text_width(number(self.limit[0], self.unit), LABEL)))
        top = y + PAD + (48 if self.title else 0) + (46 if self.legend else 0) + (
            40 if y_title else 0)
        bottom = y + h - PAD - 44 - (42 if x_title else 0)
        self.plot = (x + PAD + wide + 18, top + 12, x + w - PAD - right, bottom)
        if self.plot[2] - self.plot[0] < 200 or bottom - top < 120:
            raise ValueError(f"{self.what}: box {self.box} is too small")

    def _y(self, v):
        lo, hi = self.y_ticks[0], self.y_ticks[-1]
        return self.plot[3] - (v - lo) / (hi - lo) * (self.plot[3] - self.plot[1])

    def _frame(self, img, t, at, alpha):
        c = self.colors
        pen = Pen(img, self.scale, during(t, at) * alpha, rise(t, at))
        if pen.alpha <= 0:
            return None
        x, y, w, h = self.box
        x0, y0, x1, y1 = self.plot
        pen.panel(x, y, w, h, c["bg"], c["border"])
        pen.text(x + PAD, y + PAD + 14, self.title, TITLE, c["text"], "semibold")
        ly = y + PAD + (48 if self.title else 0) + 18
        lx = x + PAD
        for name, color in self.legend:
            pen.circle(lx + 9, ly, 9, color)
            pen.text(lx + 28, ly, name, LABEL, c["dim"])
            lx += 28 + text_width(name, LABEL) + 36
        if self.y_title:
            pen.text(x + PAD, ly + (44 if self.legend else 0), self.y_title, LABEL, c["dim"])
        for v, label in zip(self.y_ticks, self.y_labels):
            gy = self._y(v)
            axis = v == self.y_ticks[0]
            pen.line([(x0, gy), (x1, gy)], 2,
                     c["border"] if axis else mix(c["bg"], c["rule"], 0.55))
            pen.text(x0 - 18, gy, label, LABEL, c["dim"], align="right")
        if self.x_title:
            pen.text((x0 + x1) / 2, y1 + 78, self.x_title, LABEL, c["dim"], align="center")
        return pen

    def _limit(self, pen, t, cue):
        if not self.limit:
            return
        p, c = during(t, cue, 0.8), self.colors
        if p > 0:
            x0, _, x1, _ = self.plot
            ly = self._y(self.limit[0])
            pen.line([(x0, ly), (x0 + (x1 - x0) * p, ly)], 3, c["dim"], dash=(12, 10))
            pen.text(x1 + 16, ly - 17, self.limit[1], LABEL, c["text"], "semibold", alpha=p)
            pen.text(x1 + 16, ly + 17, number(self.limit[0], self.unit), LABEL, c["dim"], alpha=p)


class BarChart(_Plot):
    """
    limit: (value, name) draws a dashed line; bars that pass it turn red.
    unit:  text after every number, such as " ms" or "%".
    """

    def __init__(self, labels, values, title="", unit="", limit=None, y_title="", box=None,
                 theme="paper", size=(1920, 1080), scale=1):
        super().__init__("bar chart", title, box, theme, size, scale, unit, limit)
        self.labels, self.values = [str(v) for v in labels], list(values)
        if len(self.labels) != len(self.values):
            raise ValueError(f"{self.what}: {len(self.labels)} labels, {len(self.values)} values")
        if min(self.values) < 0:
            raise ValueError(f"{self.what}: bars need values of zero or more")
        self._axes(ticks(0, max(*self.values, limit[0] if limit else 0)), y_title=y_title)
        self.slot = (self.plot[2] - self.plot[0]) / len(self.values)
        for name in [*self.labels, *(number(v, unit) for v in self.values)]:
            if text_width(name, LABEL) > self.slot - 8:
                raise ValueError(f"{self.what}: {name!r} is wider than its {self.slot:.0f}px slot")

    def draw(self, img, t, at=0.0, highlight=None, limit=None, alpha=1.0):
        """limit: when the limit line appears; default is once the bars are up."""
        highlight = known(highlight, self.labels, "bar")
        pen = self._frame(img, t, at, alpha)
        if not pen:
            return
        c, (x0, _, _, y1) = self.colors, self.plot
        up = start(at) + 0.4
        cue = limit if limit is not None else up + 0.8 + 0.1 * len(self.values)
        lit = {k: during(t, v) for k, v in highlight.items()}
        for i, (name, v) in enumerate(zip(self.labels, self.values)):
            p = ease((t - up - 0.1 * i) / 0.8)
            color = self.series[0]
            if self.limit and v > self.limit[0]:
                color = mix(color, c["red"], during(t, cue))
            strength = 1 - 0.6 * max(lit.values(), default=0) * (1 - lit.get(name, 0))
            cx, w = x0 + self.slot * (i + 0.5), min(BAR_MAX, self.slot * 0.6)
            top = y1 - (y1 - self._y(v)) * p
            pen.rect(cx - w / 2, top, w, y1 - top, color, 8, strength,
                     corners=(True, True, False, False))
            label, shown = number(v, self.unit), ease((t - up - 0.1 * i - 0.5) / 0.4)
            half = text_width(label, LABEL, "semibold") / 2 + 4
            # Covers the grid line, so that it does not run through the number.
            pen.rect(cx - half, top - 38, 2 * half, 32, c["bg"], alpha=shown)
            pen.text(cx, top - 22, label, LABEL, c["text"], "semibold", "center",
                     strength * shown)
            pen.text(cx, y1 + 32, name, LABEL, c["dim"], align="center")
        self._limit(pen, t, cue)


class LineChart(_Plot):
    """
    x:      numbers or labels shared by every series.
    series: {name: values}, up to four.
    marker: (x value, name) draws a vertical line, such as "Early stop".
    y_range: (low, high) to override the axis, which otherwise starts at zero.
    """

    def __init__(self, x, series, title="", unit="", limit=None, marker=None, x_title="",
                 y_title="", y_range=None, box=None, theme="paper", size=(1920, 1080), scale=1):
        self.x, self.data = list(x), {k: list(v) for k, v in series.items()}
        if not 1 <= len(self.data) <= 4:
            raise ValueError(f"line chart {title!r}: use one to four series, or split the chart")
        for name, values in self.data.items():
            if len(values) != len(self.x):
                raise ValueError(f"line chart {title!r}: series {name!r} has {len(values)} "
                                 f"values for {len(self.x)} x positions")
        colors = series_colors(load(theme))
        everything = [v for s in self.data.values() for v in s] + ([limit[0]] if limit else [])
        lo, hi = y_range or (min(0, *everything), max(everything))
        y_ticks = ticks(lo, hi)
        # Name the lines at their ends if the ends are far enough apart.
        x0, y0, w, h = box or (200, 130, size[0] - 400, size[1] - 260)
        span = (h - 260) / (y_ticks[-1] - y_ticks[0])
        ends = sorted(s[-1] * span for s in self.data.values())
        if limit:
            ends = sorted([*ends, limit[0] * span])
        apart = all(b - a >= (52 if limit else 36) for a, b in zip(ends, ends[1:]))
        self.direct = len(self.data) > 1 and apart
        legend = [] if self.direct or len(self.data) == 1 else list(zip(self.data, colors))
        super().__init__("line chart", title, box, theme, size, scale, unit, limit, legend)
        right = max(text_width(n, LABEL, "semibold") for n in self.data) + 24 if self.direct else 24
        self._axes(y_ticks, right, x_title, y_title)
        self.marker = marker
        if marker and marker[0] not in self.x:
            raise ValueError(f"{self.what}: marker {marker[0]!r} is not one of the x values")

    def _x(self, i):
        x0, _, x1, _ = self.plot
        return x0 + 16 + (x1 - x0 - 32) * i / max(1, len(self.x) - 1)

    def draw(self, img, t, at=0.0, seconds=2.5, highlight=None, limit=None, marker=None,
             alpha=1.0):
        """seconds: how long the lines take to draw. limit, marker: when they appear."""
        highlight = known(highlight, self.data, "series")
        pen = self._frame(img, t, at, alpha)
        if not pen:
            return
        c, (x0, y0, x1, y1) = self.colors, self.plot
        begin = start(at) + 0.5
        done = begin + seconds
        step = max(1, ceil(len(self.x) / 12))
        for i in range(0, len(self.x), step):
            pen.text(self._x(i), y1 + 32, str(self.x[i]), LABEL, c["dim"], align="center")
        self._limit(pen, t, limit if limit is not None else done)
        if self.marker:
            p = during(t, marker if marker is not None else done)
            if p > 0:
                mx = self._x(self.x.index(self.marker[0]))
                pen.line([(mx, y1), (mx, y1 - (y1 - y0) * p)], 3, c["dim"], dash=(12, 10))
                on_left = mx > (x0 + x1) / 2
                pen.text(mx + (-14 if on_left else 14), y0 + 10, self.marker[1], LABEL, c["text"],
                         "semibold", "right" if on_left else "left", p)
        lit = {k: during(t, v) for k, v in highlight.items()}
        reach = clamp((t - begin) / seconds) * (len(self.x) - 1)
        if t < begin:
            return
        for (name, values), color in zip(self.data.items(), self.series):
            strength = 1 - 0.65 * max(lit.values(), default=0) * (1 - lit.get(name, 0))
            whole = int(reach)
            pts = [(self._x(i), self._y(values[i])) for i in range(whole + 1)]
            if whole < len(values) - 1:
                v = values[whole] + (values[whole + 1] - values[whole]) * (reach - whole)
                pts.append((self._x(reach), self._y(v)))
            if len(pts) > 1:
                pen.line(pts, 5, color, strength)
            pen.circle(*pts[-1], 12, c["bg"])
            pen.circle(*pts[-1], 9, color, strength)
            if self.direct:
                pen.text(x1 + 12, pts[-1][1], name, LABEL, c["text"], "semibold",
                         alpha=strength * during(t, done - 0.1))


class ScatterChart(_Plot):
    """
    groups:   {name: [(x, y), ...]}, up to three.
    boundary: points of a line that separates the groups, or fits them.
    """

    def __init__(self, groups, title="", boundary=None, x_title="", y_title="", box=None,
                 theme="paper", size=(1920, 1080), scale=1):
        self.groups = {k: list(v) for k, v in groups.items()}
        if not 1 <= len(self.groups) <= 3:
            raise ValueError(f"scatter chart {title!r}: use one to three groups; more cannot "
                             "be told apart by colour")
        colors = series_colors(load(theme))
        legend = list(zip(self.groups, colors)) if len(self.groups) > 1 else []
        super().__init__("scatter chart", title, box, theme, size, scale, "", None, legend)
        pts = [p for g in self.groups.values() for p in g]
        self.x_ticks = ticks(min(p[0] for p in pts), max(p[0] for p in pts))
        self._axes(ticks(min(p[1] for p in pts), max(p[1] for p in pts)), 10, x_title, y_title)
        self.boundary = list(boundary or [])
        for bx, by in self.boundary:
            if not (self.x_ticks[0] <= bx <= self.x_ticks[-1]
                    and self.y_ticks[0] <= by <= self.y_ticks[-1]):
                raise ValueError(f"{self.what}: boundary point ({bx}, {by}) is outside the axes")

    def _x(self, v):
        lo, hi = self.x_ticks[0], self.x_ticks[-1]
        return self.plot[0] + (v - lo) / (hi - lo) * (self.plot[2] - self.plot[0])

    def draw(self, img, t, at=0.0, reveal=None, boundary=None, alpha=1.0):
        """reveal: when grey points take their group's colour; None colours them at once.
        boundary: when the line is drawn; default is after the points."""
        pen = self._frame(img, t, at, alpha)
        if not pen:
            return
        c, (_, _, _, y1) = self.colors, self.plot
        for v in self.x_ticks:
            pen.text(self._x(v), y1 + 32, number(v, "", places(self.x_ticks)), LABEL, c["dim"], align="center")
        grey = mix(c["dim"], c["bg"], 0.35)
        known_by = 1.0 if reveal is None else during(t, reveal, 0.8)
        i, begin = 0, start(at) + 0.4
        total = sum(len(g) for g in self.groups.values())
        for pts, color in zip(self.groups.values(), self.series):
            for px, py in pts:
                # A fixed shuffle, so the groups do not appear one after another.
                p = ease((t - begin - (i * 37 % total) / total * 1.0) / 0.35)
                i += 1
                if p > 0:
                    sx, sy = self._x(px), self._y(py)
                    pen.circle(sx, sy, 12 * p, c["bg"])
                    pen.circle(sx, sy, 9.5 * p, mix(grey, color, known_by))
        if self.boundary:
            cue = boundary if boundary is not None else begin + 1.6
            p = during(t, cue, 1.0)
            if p > 0:
                pen.line(partial([(self._x(a), self._y(b)) for a, b in self.boundary], p),
                         5, c["text"])


class Meter:
    """One value on a track, such as disk or GPU memory. Red once it passes the limit."""

    def __init__(self, label, total, unit="", limit=None, box=(460, 470, 1000), theme="paper",
                 size=(1920, 1080), scale=1):
        self.label, self.total, self.unit, self.limit = label, total, unit, limit
        self.scale, self.colors = scale, load(theme)
        self.box = (*box[:3], 150)
        check_inside(f"meter {label!r}", self.box, size)

    def draw(self, img, t, values, at=0.0, alpha=1.0):
        """values: a number, or [(time, number), ...] that the meter moves between."""
        c = self.colors
        pen = Pen(img, self.scale, during(t, at) * alpha, rise(t, at))
        if pen.alpha <= 0:
            return
        moves = values if isinstance(values, list) else [(start(at) + 0.3, values)]
        v = 0.0
        for when, target in moves:
            v += (target - v) * ease((t - when) / 1.2)
        x, y, w, h = self.box
        pen.panel(x, y, w, h, c["bg"], c["border"])
        over = self.limit is not None and v > self.limit
        color = c["red"] if over else series_colors(c)[0]
        pen.text(x + PAD, y + 48, self.label, 28, c["text"], "semibold")
        shown = round(v) if float(self.total).is_integer() else round(v, 1)
        pen.text(x + w - PAD, y + 48, f"{number(shown)} of {number(self.total, self.unit)}", 28,
                 c["dim"], align="right")
        tw, ty = w - 2 * PAD, y + 88
        pen.rect(x + PAD, ty, tw, 26, mix(c["bg"], color, 0.18), 13)
        pen.rect(x + PAD, ty, max(26, tw * clamp(v / self.total)) if v > 0 else 0, 26, color, 13)
        if self.limit is not None:
            lx = x + PAD + tw * self.limit / self.total
            pen.rect(lx - 1.5, ty - 8, 3, 42, c["text"], 1.5)
