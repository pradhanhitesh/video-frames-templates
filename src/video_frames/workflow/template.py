"""An Argo Workflows run: the DAG, its phases and a timeline, from one list of tasks.

    from video_frames.workflow import Task, Workflow

    ETL = Workflow("nightly-etl", [
        Task("extract", seconds=1.5),
        Task("clean", after=["extract"]),
        Task("check", after=["extract"], fails=1),
        Task("load", after=["clean", "check"]),
    ])

    def scene(fr, t, S, T):
        ETL.draw(fr.img, t, start=0.1 * S, pace=0.8 * S / ETL.seconds)

Tasks start once the ones in `after` are done, so there is nothing to time by hand.
A task can retry (fails), fan out over items, be skipped, or fail for good. After a
failure Argo starts no new tasks; those are shown as omitted.
"""
from dataclasses import dataclass
from itertools import combinations

from ..card import Card
from ..diagram import Diagram, Link, Node
from ..shared.draw import check_inside, text_width
from ..shared.pen import Pen
from ..shared.status import STATES, badge
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, rise
from ..shared.timing import start as first

HEAD, SPACE = 88, 34        # header height, space around the DAG
ROW, TIMELINE = 34, 70      # timeline row height, its title and padding
GAP = 0.2                   # seconds between a task and the next one
RETRY = 0.6                 # seconds before a failed task tries again


@dataclass
class Task:
    """
    seconds: how long one attempt takes in the video, at a pace of 1.
    fails:   attempts that fail before one succeeds.
    ok:      False makes the last attempt fail too.
    items:   runs the task once per item, side by side.
    skip:    the task's `when` condition is false.
    row:     moves the task up or down, counted from 0 at the top.
    """
    name: str
    after: list | tuple = ()
    seconds: float = 1.5
    body: str = ""
    icon: str | None = None
    items: list | tuple = ()
    fails: int = 0
    ok: bool = True
    skip: bool = False
    row: float | None = None


class Workflow:
    """timeline: False leaves out the chart under the DAG."""

    def __init__(self, name, tasks, timeline=True, box=(100, 60, 1720, 960), theme="paper",
                 size=(1920, 1080), scale=1):
        self.name, self.box, self.scale, self.colors = name, box, scale, load(theme)
        check_inside(f"workflow {name!r}", box, size)
        by_name = {task.name: task for task in tasks}
        if len(by_name) < len(tasks):
            raise ValueError(f"workflow {name!r}: two tasks share a name")
        # Fanned-out tasks are named as Argo does: train(0:small).
        self.tasks = {n: [f"{n}({i}:{item})" for i, item in enumerate(task.items)] or [n]
                      for n, task in by_name.items()}
        layer = {}

        def depth(n, path=()):
            if n in path:
                raise ValueError(f"workflow {name!r}: {' > '.join([*path, n])} is a loop")
            for before in by_name[n].after:
                if before not in by_name:
                    raise ValueError(f"task {n!r}: there is no task {before!r} to run after")
            if n not in layer:
                layer[n] = max((depth(b, (*path, n)) + 1 for b in by_name[n].after), default=0)
            return layer[n]

        for n in by_name:
            depth(n)
        columns = {}
        for n in by_name:
            columns.setdefault(layer[n], []).extend((n, pod) for pod in self.tasks[n])
        tallest = max(len(v) for v in columns.values())
        nodes = []
        for col, entries in columns.items():
            for i, (n, pod) in enumerate(entries):
                task = by_name[n]
                row = task.row if task.row is not None else (tallest - len(entries)) / 2 + i
                # The box shows the item on its second line, to stay narrow.
                body = pod[len(n) + 1:-1] if task.items else task.body
                nodes.append(Node(pod, n, body, task.icon, (col, row)))
        # Keep the order in which tasks were given, for the timeline.
        order = [pod for n in by_name for pod in self.tasks[n]]
        nodes.sort(key=lambda node: order.index(node.name))
        links = [Link(a, b) for n, task in by_name.items() for before in task.after
                 for a in self.tasks[before] for b in self.tasks[n]]

        x, y, w, h = box
        self.chart = TIMELINE + ROW * len(order) if timeline else 0
        top = y + HEAD + SPACE
        room = h - HEAD - 2 * SPACE - self.chart + (0 if timeline else SPACE)
        if room < 110:
            raise ValueError(f"workflow {name!r}: no room for the DAG above {len(order)} "
                             "timeline rows. Use timeline=False or a taller box")
        pad = next((p for p in (30, 16) if self._height(nodes, p) <= room), None)
        if pad is None:
            raise ValueError(f"workflow {name!r}: too many tasks side by side, the DAG needs "
                             f"{round(self._height(nodes, 16))}px and has {room}px. Use "
                             "timeline=False, fewer items or a taller box")
        # A single row of boxes sits in the middle; more rows spread out a little.
        tall = min(room, 190 * (max(n.pos[1] for n in nodes) + 1))
        self.dag = Diagram(nodes, links, (x + 20, round(top + (room - tall) / 2), w - 40,
                                          round(tall)), theme=theme, size=size, scale=scale,
                           node_pad=pad)
        self.order = order
        self.runs, self.phase = self._run(by_name)
        self.seconds = max((m[0] for moves in self.runs.values() for m in moves), default=0)
        self.label_w = max(text_width(p, 22) for p in order) + 40

    @staticmethod
    def _height(nodes, pad):
        """Height the DAG needs so that boxes in one column keep 14px between them."""
        tall = max(Card(n.title, n.body, n.icon, pad_y=pad,
                        box=(120, 120, Card.natural_width(n.title, n.body, n.icon))).box[3]
                   for n in nodes)
        gaps = [abs(a.pos[1] - b.pos[1]) for a, b in combinations(nodes, 2)
                if a.pos[0] == b.pos[0]]
        if not gaps:
            return tall
        if min(gaps) == 0:
            raise ValueError("two tasks in the same column have the same row")
        return tall + max(n.pos[1] for n in nodes) * (tall + 14) / min(gaps)

    def _run(self, by_name):
        """Phases over time for every pod, as {pod: [(time, phase), ...]}."""
        def simulate(stop):
            runs, ends = {}, {}
            for n in sorted(by_name, key=lambda k: self._rank(by_name, k)):
                task = by_name[n]
                waits = [ends[b] for b in task.after]
                begin = max((w[0] for w in waits), default=0.0) + (GAP if waits else 0)
                if any(w[1] is False for w in waits) or (stop is not None and begin > stop):
                    for pod in self.tasks[n]:
                        runs[pod] = [(stop if stop is not None else begin, "omitted")]
                    ends[n] = (begin, False)
                    continue
                if task.skip:
                    for pod in self.tasks[n]:
                        runs[pod] = [(begin, "skipped")]
                    ends[n] = (begin, True)
                    continue
                last = begin
                for i, pod in enumerate(self.tasks[n]):
                    # Parallel pods do not all finish at the same moment.
                    each = task.seconds * (1 + 0.18 * ((i * 2) % 3))
                    moves, clock = [], begin
                    for _ in range(task.fails if i == 0 else 0):
                        moves += [(clock, "running"), (clock + each * 0.6, "failed")]
                        clock += each * 0.6 + RETRY
                    bad = not task.ok and i == 0
                    moves += [(clock, "running"), (clock + each, "failed" if bad else "succeeded")]
                    runs[pod] = moves
                    last = max(last, clock + each)
                ends[n] = (last, task.ok)
            return runs

        runs = simulate(None)
        broken = [runs[self.tasks[n][0]][-1][0] for n, task in by_name.items()
                  if not task.ok and runs[self.tasks[n][0]][-1][1] == "failed"]
        if broken:
            runs = simulate(min(broken))
        return runs, "failed" if broken else "succeeded"

    def _rank(self, by_name, n):
        return max((self._rank(by_name, b) + 1 for b in by_name[n].after), default=0)

    def draw(self, img, t, at=0.0, start=1.2, pace=1.0, alpha=1.0):
        """Draw the run at time t onto an RGBA frame, in place.

        start: when the first task starts. pace: 2 runs half as fast, 0.5 twice as fast.
        The run lasts `workflow.seconds` at a pace of 1.
        """
        c, (x, y, w, h) = self.colors, self.box
        pen = Pen(img, self.scale, during(t, at) * alpha, rise(t, at))
        if pen.alpha <= 0:
            return
        now = (t - start) / pace
        moves = {pod: [(start + m * pace, s) for m, s in run] for pod, run in self.runs.items()}
        finished = now >= self.seconds
        phase = self.phase if finished else "running" if now >= 0 else "pending"

        pen.panel(x, y, w, HEAD, c["bg"], c["border"])
        since = start + self.seconds * pace if finished else start if now >= 0 else first(at)
        badge(pen, x + 48, y + HEAD / 2, 22, phase, t, since, c)
        pen.text(x + 86, y + HEAD / 2, self.name, 32, c["text"], "semibold")
        # Argo counts the pods that succeeded against all pods it knows of.
        pods = [p for p in self.order if self.runs[p][0][1] not in ("skipped", "omitted")]
        done = sum(m[-1][0] <= now and m[-1][1] == "succeeded"
                   for m in (self.runs[p] for p in pods))
        right = x + w - 36
        pen.text(right, y + HEAD / 2, f"{done}/{len(pods)}", 28, c["text"], "semibold", "right")
        bar = right - 80 - 260
        pen.rect(bar, y + HEAD / 2 - 7, 260, 14, mix(c["bg"], c["green"], 0.18), 7)
        pen.rect(bar, y + HEAD / 2 - 7, 260 * done / max(1, len(pods)), 14, c["green"], 7)
        pen.text(bar - 24, y + HEAD / 2, phase.capitalize(), 28, c[STATES[phase][0]], "semibold",
                 "right")

        cues = {pod: first(at) + 0.2 + 0.08 * i for i, pod in enumerate(self.order)}
        status = {p: [(cues[p], "pending"), *m] for p, m in moves.items()}
        never = {p: m[0][0] for p, m in moves.items() if m[0][1] in ("skipped", "omitted")}
        self.dag.draw(img, t, at=cues, status=status, dim=never, alpha=pen.alpha)
        if self.chart:
            self._timeline(pen, t, start, pace, moves, now)

    def _timeline(self, pen, t, start, pace, moves, now):
        c, (x, y, w, h) = self.colors, self.box
        top = y + h - self.chart
        pen.panel(x, top, w, self.chart, c["bg"], c["border"])
        pen.text(x + 28, top + 30, "Timeline", 22, c["dim"], "semibold")
        x0, x1 = x + 28 + self.label_w, x + w - 36
        wide = (x1 - x0) / (self.seconds * pace)
        for i, pod in enumerate(self.order):
            cy = top + 54 + ROW * (i + 0.5)
            run = moves[pod]
            idle = run[0][1] in ("skipped", "omitted")
            pen.text(x + 28, cy, pod, 22, c["dim"] if idle else c["text"])
            if idle:
                pen.text(x0, cy, run[0][1].capitalize(), 20, c["dim"],
                         alpha=during(t, run[0][0], 0.3))
                continue
            pen.rect(x0, cy - 1, x1 - x0, 2, mix(c["bg"], c["border"], 0.5))
            for (a, _), (b, result) in zip(run[::2], run[1::2]):
                if t < a:
                    break
                left = x0 + (a - start) * wide
                right = x0 + (min(t, b) - start) * wide
                color = mix(c["blue"], c[STATES[result][0]], during(t, b, 0.3))
                pen.rect(left, cy - 10, max(3, right - left - 2), 20, color, 5)
        if 0 <= now:
            px = x0 + (x1 - x0) * clamp(now / self.seconds)
            pen.rect(px - 1, top + 50, 2, ROW * len(self.order) + 8, c["text"], 1,
                     0.6 * (1 - during(t, start + self.seconds * pace)))
