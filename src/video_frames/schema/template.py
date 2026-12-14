"""Database tables with their columns, keys and relationships.

    from video_frames.schema import Entity, Relation, Schema

    DB = Schema(
        [Entity("users", ["id int pk", "email text"], pos=(0, 0)),
         Entity("orders", ["id int pk", "user_id int fk", "total numeric"], pos=(1, 0))],
        [Relation("orders.user_id", "users.id")],
    )

    def scene(fr, t, S, T):
        DB.draw(fr.img, t, highlight={"orders.user_id": 0.5 * S})

A column is "name type", with pk or fk at the end for keys. A relation goes from
the many side to the one side. Cues name a table, a "table.column", or a relation
as "orders.user_id>users.id".
"""
from dataclasses import dataclass, field

from ..shared.draw import check_inside, text_width
from ..shared.layout import known, overlap, spread
from ..shared.pen import Pen, length, partial
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, rise, start

HEAD, ROW = 60, 46
NAME, TEXT = 28, 24
PAD = 24
LANE = 24           # distance between lines that run side by side
MIN_GAP = 96        # between tables that a line connects
STAGGER = 0.2


@dataclass
class Entity:
    name: str
    columns: list = field(default_factory=list)
    pos: tuple = (0, 0)         # (column, row) on the grid, whole numbers


@dataclass
class Relation:
    many: str                   # "orders.user_id"
    one: str                    # "users.id"

    @property
    def key(self):
        return f"{self.many}>{self.one}"


def _parse(text):
    """'user_id int fk' as (name, type, key)."""
    name, *rest = text.split()
    key = rest.pop().lower() if rest and rest[-1].lower() in ("pk", "fk") else None
    return name, " ".join(rest), key


class Schema:
    """box: (x, y, width, height) that the grid of tables fills."""

    def __init__(self, entities, relations=(), box=(160, 110, 1600, 860), theme="paper",
                 size=(1920, 1080), scale=1):
        self.entities = {e.name: e for e in entities}
        self.relations = list(relations)
        self.scale, self.colors = scale, load(theme)
        self.columns = {e.name: [_parse(c) for c in e.columns] for e in entities}
        self.width = round(max(
            max([text_width(n, NAME, "semibold") + 2 * PAD]
                + [32 + text_width(c, TEXT) + 36 + text_width(k, TEXT) + 2 * PAD for c, k, _ in cols])
            for n, cols in self.columns.items()))
        x, y, w, h = box
        last_col = max(e.pos[0] for e in entities)
        last_row = max(e.pos[1] for e in entities)
        tall = [max([HEAD + ROW * len(e.columns) + 10 for e in entities if e.pos[1] == r],
                    default=0) for r in range(last_row + 1)]
        free = h - sum(tall)
        if free < 40 * last_row:
            raise ValueError(f"schema: the tables need {sum(tall) + 40 * last_row}px of height, "
                             f"the box has {h}px")
        between = free / last_row if last_row else 0
        tops = [y + (free / 2 if not last_row else 0) + sum(tall[:r]) + between * r
                for r in range(last_row + 1)]
        self.boxes = {}
        for e in entities:
            spot = (round(spread(e.pos[0], last_col, x, w, self.width)), round(tops[e.pos[1]]),
                    self.width, HEAD + ROW * len(e.columns) + 10)
            check_inside(f"table {e.name!r}", spot, size)
            for other, b in self.boxes.items():
                if overlap(spot, b, 12):
                    raise ValueError(f"tables {e.name!r} and {other!r} overlap. Use a wider box "
                                     f"(each table is {self.width}px wide) or other positions")
            self.boxes[e.name] = spot
        self.paths = {}
        for r in self.relations:
            self.paths[r.key] = self._route(r, size)

    # -- layout ------------------------------------------------------------

    def _port(self, ref):
        table, _, column = ref.partition(".")
        names = [c[0] for c in self.columns.get(table, [])]
        if column not in names:
            raise ValueError(f"relation: there is no column {ref!r}")
        x, y, w, _ = self.boxes[table]
        return table, x, x + w, y + HEAD + ROW * (names.index(column) + 0.5)

    def _route(self, r, size):
        """Path from the many side to the one side, clear of tables and other lines."""
        a, a0, a1, ay = self._port(r.many)
        b, b0, b1, by = self._port(r.one)
        if b0 - a1 >= MIN_GAP or a0 - b1 >= MIN_GAP:
            p, q = (a1, b0) if b0 > a1 else (a0, b1)
            lanes = [(p + q) / 2 + LANE * k for k in (0, 1, -1, 2, -2, 3, -3)]
            lanes = [m for m in lanes if min(p, q) + 34 <= m <= max(p, q) - 34]
        elif abs(a0 - b0) < 1:
            p = q = a1
            lanes = [a1 + 52 + LANE * k for k in range(4)]
            if lanes[0] > size[0] - 20:
                p = q = a0
                lanes = [a0 - 52 - LANE * k for k in range(4)]
        else:
            raise ValueError(f"relation {r.key}: less than {MIN_GAP}px between the tables. "
                             "Use a wider box")
        problem = None
        for m in lanes:
            path = [(p, ay), (m, ay), (m, by), (q, by)]
            problem = self._blocked(path, r, (a, b))
            if not problem:
                return path
        raise ValueError(f"relation {r.key} {problem}. Move one of the tables")

    def _blocked(self, path, r, ends):
        for (x0, y0), (x1, y1) in zip(path, path[1:]):
            seg = (min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0))
            for name, box in self.boxes.items():
                if name not in ends and overlap(seg, box, 6):
                    return f"would run through {name!r}"
            for other in self.relations:
                # Lines that end at the same column may merge.
                if other.key not in self.paths or other.one == r.one:
                    continue
                q = self.paths[other.key]
                for (c0, d0), (c1, d1) in zip(q, q[1:]):
                    o = (min(c0, c1), min(d0, d1), abs(c1 - c0), abs(d1 - d0))
                    same_way = (seg[2] < 1 and o[2] < 1) or (seg[3] < 1 and o[3] < 1)
                    if same_way and seg[2] + seg[3] > 1 and o[2] + o[3] > 1 and overlap(seg, o, 8):
                        return f"would lie on top of {other.key}"
        return None

    # -- drawing -----------------------------------------------------------

    def draw(self, img, t, at=None, highlight=None, dim=None, alpha=1.0):
        """Draw the schema at time t onto an RGBA frame, in place.

        at: {table or relation: cue}. Default: tables in order, then the lines.
        """
        tables = list(self.boxes)
        columns = [f"{n}.{c[0]}" for n, cols in self.columns.items() for c in cols]
        at = known(at, [*tables, *self.paths], "table or relation")
        highlight = known(highlight, [*tables, *columns, *self.paths],
                          "table, column or relation")
        dim = known(dim, [*tables, *self.paths], "table or relation")
        c = self.colors
        cues = {n: at.get(n, i * STAGGER) for i, n in enumerate(tables)}
        lit = {k: during(t, v) for k, v in highlight.items()}

        for r in self.relations:
            ends = [cues[ref.partition(".")[0]] for ref in (r.many, r.one)]
            follow = None if None in ends else max(map(start, ends)) + 0.5
            cue = at.get(r.key, follow)
            if cue is None or t < start(cue):
                continue
            path = self.paths[r.key]
            color = mix(mix(c["dim"], c["bg"], 0.2), c["blue"], lit.get(r.key, 0))
            pen = Pen(img, self.scale, alpha * (1 - 0.6 * during(t, dim.get(r.key)))
                      * (1 - during(t, cue[1]) if isinstance(cue, tuple) else 1))
            p = clamp((t - start(cue)) / max(0.5, length(path) / 900))
            pen.line(partial(path, p), 3.5, color)
            (ax, ay), (bx, _), (_, _), (qx, qy) = path
            d, e = (1 if bx > ax else -1), (1 if path[2][0] > qx else -1)
            # Crow's foot on the many side, a bar on the one side.
            foot = during(t, start(cue), 0.3)
            for dy in (-11, 11):
                pen.line([(ax + 20 * d, ay), (ax + 2 * d, ay + dy)], 3.5, color, foot)
            pen.line([(qx + 16 * e, qy - 11), (qx + 16 * e, qy + 11)], 3.5, color,
                     during(t, start(cue) + max(0.5, length(path) / 900), 0.3))

        for name, (x, y, w, h) in self.boxes.items():
            cue = cues[name]
            pen = Pen(img, self.scale,
                      during(t, cue) * (1 - 0.6 * during(t, dim.get(name))) * alpha, rise(t, cue))
            if pen.alpha <= 0:
                continue
            on = lit.get(name, 0)
            pen.panel(x, y, w, h, c["bg"], c["border"])
            pen.rect(x + 2, y + 2, w - 4, HEAD - 2, mix(c["bar"], c["blue"], 0.14 * on), 14,
                     corners=(True, True, False, False))
            pen.text(x + PAD, y + HEAD / 2 + 1, name, NAME, c["text"], "semibold")
            for i, (col, kind, key) in enumerate(self.columns[name]):
                ry = y + HEAD + ROW * i
                glow = lit.get(f"{name}.{col}", 0)
                if glow:
                    pen.rect(x + 2, ry, w - 4, ROW, mix(c["bg"], c["blue"], 0.15), alpha=glow)
                if key:
                    pen.icon("key", x + PAD + 11, ry + ROW / 2, 24,
                             c["orange"] if key == "pk" else c["blue"])
                pen.text(x + PAD + 32, ry + ROW / 2, col, TEXT, c["text"],
                         "semibold" if key == "pk" else "regular")
                pen.text(x + w - PAD, ry + ROW / 2, kind, TEXT, c["dim"], align="right")
            if on:
                pen.rect(x, y, w, h, c["blue"], 16, on, line=4)
