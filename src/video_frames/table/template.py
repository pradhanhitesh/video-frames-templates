"""Rows and columns: query results, dataframes, data being cleaned.

    from video_frames.table import Table

    USERS = Table(["id", "email"], [[1, "ana@example.com"], [2, None]],
                  title="users", changes={(2, "email"): "bo@example.com"})

    def scene(fr, t, S, T):
        USERS.draw(fr.img, t, flag={(2, "email"): 0.3 * S}, change={(2, "email"): 0.6 * S})

Cues name a row (its number, from 1), a column (its name) or a cell (row, column).
"""
from ..shared.draw import check_inside, text_width
from ..shared.layout import known
from ..shared.pen import Pen
from ..shared.themes import load, mix
from ..shared.timing import during, ease, rise, start

TEXT, HEAD, TITLE = 26, 23, 30
CELL_PAD, ROW, HEAD_H, TITLE_H = 26, 58, 56, 72
STAGGER = 0.07
KEEP = 1.5          # seconds a changed cell stays bright


def _show(value, decimals=0):
    if value is None:
        return "NULL"
    return f"{value:.{decimals}f}" if isinstance(value, float) else str(value)


class Table:
    """
    rows:    lists of values. None shows as NULL. Numbers align right, except in the
             first column, and share their number of decimals.
    changes: {(row, column): new value}, shown when `change` cues it in draw().
    box:     (x, y, width). The height fits the rows. Default: centred, as wide as needed.
    """

    def __init__(self, columns, rows, title="", changes=None, box=None, theme="paper",
                 size=(1920, 1080), scale=1):
        self.columns, self.rows, self.title = list(columns), [list(r) for r in rows], title
        self.scale, self.colors = scale, load(theme)
        for n, row in enumerate(self.rows, 1):
            if len(row) != len(self.columns):
                raise ValueError(f"table {title!r}: row {n} has {len(row)} values for "
                                 f"{len(self.columns)} columns")
        self._cells = [(n, c) for n in range(1, len(self.rows) + 1) for c in self.columns]
        self._keys = [*range(1, len(self.rows) + 1), *self.columns, *self._cells]
        self.changes = known(changes, self._cells, "cell")

        widths, self.right, self.decimals = [], [], []
        for i, name in enumerate(self.columns):
            values = [r[i] for r in self.rows] + [v for (_, c), v in self.changes.items()
                                                  if c == name]
            places = max((len(f"{v:g}".partition(".")[2]) for v in values
                          if isinstance(v, float)), default=0)
            self.decimals.append(places)
            widths.append(2 * CELL_PAD + max(text_width(name, HEAD, "semibold"),
                                             *(text_width(_show(v, places), TEXT) for v in values)))
            filled = [v for v in values if v is not None]
            self.right.append(i > 0 and bool(filled) and all(
                isinstance(v, (int, float)) and not isinstance(v, bool) for v in filled))
        need = max(sum(widths), text_width(title, TITLE, "semibold") + 2 * CELL_PAD)
        self.top = TITLE_H if title else 0
        height = self.top + HEAD_H + len(self.rows) * ROW + 10
        if box is None:
            width = min(max(need, 900), size[0] - 240)
            box = ((size[0] - width) / 2, (size[1] - height) / 2, width)
        if box[2] < need:
            raise ValueError(f"table {title!r} needs a width of {need:.0f}px, got {box[2]:.0f}px")
        self.box = (*box[:3], height)
        check_inside(f"table {title!r}", self.box, size)
        extra = (box[2] - sum(widths)) / len(widths)
        self.x, x = [], box[0]
        for w in widths:
            self.x.append((x, w + extra))
            x += w + extra

    def draw(self, img, t, at=0.0, highlight=None, flag=None, change=None, remove=None,
             alpha=1.0):
        """Draw the table at time t onto an RGBA frame, in place.

        highlight marks in blue, flag in red. change swaps in the new value of a
        cell. remove takes a row out: {row number: cue}.
        """
        highlight = known(highlight, self._keys, "row, column or cell")
        flag = known(flag, self._keys, "row, column or cell")
        change = known(change, self.changes, "entry in changes for cell")
        remove = known(remove, range(1, len(self.rows) + 1), "row")
        c = self.colors
        pen = Pen(img, self.scale, during(t, at) * alpha, rise(t, at))
        if pen.alpha <= 0:
            return
        x, y, w, _ = self.box
        left = {n: 1 - during(t, remove.get(n)) for n in range(1, len(self.rows) + 1)}
        height = self.top + HEAD_H + sum(left.values()) * ROW + 10
        pen.panel(x, y, w, height, c["bg"], c["border"])
        if self.title:
            pen.text(x + CELL_PAD, y + self.top / 2 + 4, self.title, TITLE, c["text"], "semibold")
        hy = y + self.top
        pen.rect(x + 2, hy if self.title else hy + 2, w - 4, HEAD_H - (0 if self.title else 2),
                 c["bar"], 0 if self.title else 14, corners=(True, True, False, False))

        def tint(n, name):
            """Background of one cell; n is None for the column header."""
            keys = [k for k in (n, name, (n, name)) if k is not None]
            back = c["bg"]
            for cues, color in ((highlight, "blue"), (flag, "red")):
                p = max((during(t, cues[k]) for k in keys if k in cues), default=0)
                back = mix(back, c[color], 0.15 * p)
            if (n, name) in change:
                cue = change[n, name]
                fresh = during(t, cue) * (0.2 - 0.1 * during(t, start(cue) + KEEP))
                back = mix(back, c["green"], fresh)
            return back

        def cell(p, i, cy, text, size, color, weight="regular", alpha=1.0):
            cx, cw = self.x[i]
            if self.right[i]:
                p.text(cx + cw - CELL_PAD, cy, text, size, color, weight, "right", alpha)
            else:
                p.text(cx + CELL_PAD, cy, text, size, color, weight, "left", alpha)

        for i, name in enumerate(self.columns):
            back = tint(None, name)
            if back != c["bg"]:
                pen.rect(self.x[i][0] + 2, hy + 2, self.x[i][1] - 4, HEAD_H - 2, back)
            cell(pen, i, hy + HEAD_H / 2, name, HEAD, c["dim"], "semibold")

        ry = hy + HEAD_H
        for n, row in enumerate(self.rows, 1):
            rh = ROW * left[n]
            row_in = ease((t - start(at) - 0.25 - n * STAGGER) / 0.4)
            p = pen.faded(row_in * left[n])
            if rh > 1:
                for i, name in enumerate(self.columns):
                    back = tint(n, name)
                    if back != c["bg"]:
                        # Neighbouring cells overlap by a hair, so no seams show.
                        x0 = max(self.x[i][0], x + 2)
                        x1 = min(self.x[i][0] + self.x[i][1], x + w - 2)
                        p.rect(round(x0), ry, round(x1) - round(x0), rh, back)
                    swap = during(t, change.get((n, name)), 0.35)
                    for value, show in ((row[i], 1 - swap), (self.changes.get((n, name)), swap)):
                        if show > 0:
                            color = mix(c["dim"], back, 0.3) if value is None else c["text"]
                            cell(p, i, ry + rh / 2, _show(value, self.decimals[i]), TEXT, color,
                                 alpha=show)
                p.rect(x + 2, ry, w - 4, 1.5, mix(c["bg"], c["border"], 0.7))
            ry += rh
