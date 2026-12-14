"""A Kubernetes cluster: nodes that hold pods, which start, crash and move.

    from video_frames.cluster import Cluster, Pod, Worker

    K8S = Cluster("production", [
        Worker("worker-1", [Pod("api-1"), Pod("web-1", containers=2)]),
        Worker("worker-2", [Pod("api-2")]),
    ])

    def scene(fr, t, S, T):
        K8S.draw(fr.img, t, down={"worker-1": 0.4 * S},
                 move={"api-1": (0.6 * S, "worker-2"), "web-1": (0.65 * S, "worker-2")})

Pods run unless `status` says otherwise: {"api-1": [(2.0, "failed"), (3.5, "running")]}.
"""
from dataclasses import dataclass, field

from ..shared.draw import check_inside, text_width
from ..shared.layout import known
from ..shared.pen import Pen
from ..shared.status import badge, check, state_at
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, rise, start

PAD, HEAD, NODE_HEAD = 32, 72, 66
POD, GAP = 72, 14           # pod height, space between pods
STAGGER = 0.1


@dataclass
class Pod:
    name: str
    containers: int = 1


@dataclass
class Worker:
    name: str
    pods: list = field(default_factory=list)


class Cluster:
    """box: (x, y, width, height). Its height decides how many pods fit on a node."""

    def __init__(self, title, workers, box=(120, 150, 1680, 780), theme="paper",
                 size=(1920, 1080), scale=1):
        self.title, self.workers, self.box = title, list(workers), box
        self.scale, self.colors = scale, load(theme)
        check_inside(f"cluster {title!r}", box, size)
        x, y, w, h = box
        n = len(self.workers)
        self.node_w = (w - 2 * PAD - 24 * (n - 1)) / n
        self.node_y, self.node_h = y + HEAD, h - HEAD - PAD
        self.slots = int((self.node_h - NODE_HEAD - 8) // (POD + GAP))
        self.left = {k.name: x + PAD + i * (self.node_w + 24) for i, k in enumerate(self.workers)}
        self.pods = {p.name: (p, k.name, i) for k in self.workers for i, p in enumerate(k.pods)}
        if len(self.pods) < sum(len(k.pods) for k in self.workers):
            raise ValueError(f"cluster {title!r}: two pods share a name")
        for k in self.workers:
            if len(k.pods) > self.slots:
                raise ValueError(f"{k.name!r} has {len(k.pods)} pods, {self.slots} fit. "
                                 "Use a taller box")
            for p in k.pods:
                need = 74 + text_width(p.name, 26, "semibold") + 34 * p.containers + 50
                if need > self.node_w:
                    raise ValueError(f"pod {p.name!r} needs {need:.0f}px, a node has "
                                     f"{self.node_w:.0f}px")

    def _places(self, move):
        """Where each pod goes when it moves: {pod: (time, worker, slot)}."""
        used = {k.name: len(k.pods) for k in self.workers}
        places = {}
        for pod, (when, target) in sorted(move.items(), key=lambda m: m[1][0]):
            if target not in used:
                raise ValueError(f"move: there is no worker named {target!r}")
            if used[target] >= self.slots:
                raise ValueError(f"move: {target!r} is full, {self.slots} pods fit. "
                                 "Use a taller box")
            places[pod] = (when, target, used[target])
            used[target] += 1
        return places

    def _spot(self, worker, slot):
        return (self.left[worker] + 16, self.node_y + NODE_HEAD + slot * (POD + GAP))

    def draw(self, img, t, at=None, status=None, move=None, down=None, highlight=None,
             alpha=1.0):
        """Draw the cluster at time t onto an RGBA frame, in place.

        at:     {worker or pod: cue}. Default: one after the other.
        status: {pod: [(time, state), ...]}; pending, running, succeeded or failed.
        move:   {pod: (time, worker)}. down: {worker: cue}.
        """
        c, names = self.colors, list(self.left)
        at = known(at, [*names, *self.pods], "worker or pod")
        status = check(status, self.pods, "pod")
        places = self._places(known(move, self.pods, "pod"))
        down = known(down, names, "worker")
        highlight = known(highlight, [*names, *self.pods], "worker or pod")
        x, y, w, h = self.box

        base = Pen(img, self.scale, during(t, 0.0) * alpha, rise(t, 0.0))
        if base.alpha <= 0:
            return
        base.panel(x, y, w, h, c["bar"], c["border"])
        base.icon("hexagon", x + PAD + 18, y + HEAD / 2 + 2, 36, c["blue"])
        base.text(x + PAD + 50, y + HEAD / 2 + 2, self.title, 30, c["text"], "semibold")

        cues, clock = {}, 0.2
        for k in self.workers:
            cues[k.name] = at.get(k.name, clock)
            clock += STAGGER
        for name in self.pods:
            cues[name] = at.get(name, clock + 0.3)
            clock += STAGGER

        for k in self.workers:
            nx, ny = self.left[k.name], self.node_y
            pen = Pen(img, self.scale, during(t, cues[k.name]) * alpha, rise(t, cues[k.name]))
            if pen.alpha <= 0:
                continue
            off = during(t, down.get(k.name))
            pen.panel(nx, ny, self.node_w, self.node_h, c["bg"], c["border"], shadow=False)
            pen.icon("server", nx + 38, ny + 34, 32, mix(c["dim"], c["red"], off))
            pen.text(nx + 66, ny + 34, k.name, 26, c["text"], "semibold")
            if off:
                pen.text(nx + self.node_w - 20, ny + 34, "Not ready", 22, c["red"], "semibold",
                         "right", off)
                pen.rect(nx, ny, self.node_w, self.node_h, c["red"], 16, off, line=4)
            on = during(t, highlight.get(k.name))
            pen.rect(nx, ny, self.node_w, self.node_h, c["blue"], 16, on, line=4)

        # Moving pods are drawn last, so they pass over the others.
        def moving(name):
            return name in places and places[name][0] <= t < places[name][0] + 1.0

        for name in sorted(self.pods, key=moving):
            pod, home, slot = self.pods[name]
            px, py = self._spot(home, slot)
            here = home
            if name in places:
                when, target, to = places[name]
                p = clamp((t - when) / 0.9)
                p = p * p * (3 - 2 * p)
                qx, qy = self._spot(target, to)
                px, py = px + (qx - px) * p, py + (qy - py) * p
                here = target if p > 0 else home
            cue = cues[name]
            # A pod on a node that is down fades until it is moved.
            lost = during(t, down.get(here)) if not moving(name) else 0
            pen = Pen(img, self.scale, during(t, cue) * alpha * (1 - 0.55 * lost), rise(t, cue))
            if pen.alpha <= 0:
                continue
            since, state = state_at(status.get(name, []), t) or (start(cue), "running")
            pw = self.node_w - 32
            tone = {"failed": "red", "pending": "dim"}.get(state)
            edge = mix(c["border"], c[tone], 0.8) if tone else c["border"]
            fill = mix(c["bg"], c["red"], 0.08) if state == "failed" else c["bg"]
            pen.panel(px, py, pw, POD, fill, edge, radius=12, shadow=moving(name))
            badge(pen, px + 36, py + POD / 2, 16, state, t, since, c, healthy=True)
            pen.text(px + 66, py + POD / 2, name, 26, c["text"], "semibold")
            for i in range(pod.containers):
                pen.icon("container", px + pw - 32 - 34 * i, py + POD / 2, 28, c["dim"])
            pen.rect(px, py, pw, POD, c["blue"], 12, during(t, highlight.get(name)), line=4)
