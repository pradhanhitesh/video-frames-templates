"""An Argo CD application: its resource tree with sync and health status.

    from video_frames.argocd import App, Resource

    SHOP = App("shop", [
        Resource("Service", "web"),
        Resource("Deployment", "web"),
        Resource("ReplicaSet", "web-7d4", parent="Deployment/web"),
        Resource("Pod", "web-7d4-x2k", parent="ReplicaSet/web-7d4"),
    ], revision="a1b2c3d")

    def scene(fr, t, S, T):
        SHOP.draw(fr.img, t, revision=[(0.2 * S, "e4f5a6b")],
                  sync={"Deployment/web": [(0.2 * S, "OutOfSync"), (0.6 * S, "Synced")]},
                  syncing=[(0.4 * S, 0.6 * S)],
                  health={"Pod/web-7d4-x2k": [(0.6 * S, "Progressing"), (0.8 * S, "Healthy")]})

Cues name a resource as "Kind/name". The status of the app follows from its
resources: OutOfSync if one of them is, and as healthy as the least healthy one.
As in Argo CD, only resources that are in Git have a sync status, so ReplicaSets
and Pods that a Deployment creates have none.
"""
from dataclasses import dataclass

from ..shared.draw import check_inside, text_width
from ..shared.layout import known
from ..shared.pen import Pen, length, partial
from ..shared.status import check, state_at
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, rise, start

# From best to worst: the app shows the worst one.
HEALTH = {"Healthy": ("green", "heart"), "Suspended": ("magenta", "pause"),
          "Progressing": ("blue", None), "Missing": ("yellow", "minus"),
          "Degraded": ("red", "heart-broken")}
SYNC = {"Synced": ("green", "check"), "OutOfSync": ("yellow", "up")}
KINDS = {"Deployment": "sync", "StatefulSet": "database", "DaemonSet": "server",
         "ReplicaSet": "queue", "Pod": "container", "Service": "cloud", "Ingress": "browser",
         "ConfigMap": "file", "Secret": "key", "Job": "gear", "CronJob": "calendar",
         "PersistentVolumeClaim": "bucket", "ServiceAccount": "user", "Rollout": "sync",
         "Workflow": "model", "Namespace": "hexagon"}

HEAD, SPACE = 124, 44       # header height, space below it
NODE_H, GAP = 88, 18
MIN_LINK = 70
STAGGER = 0.08


@dataclass
class Resource:
    kind: str
    name: str
    parent: str | None = None       # "Kind/name"; None hangs it under the app
    icon: str | None = None         # default: an icon for the kind

    @property
    def key(self):
        return f"{self.kind}/{self.name}"


def _health(pen, x, y, size, state, t, colors):
    color, icon = HEALTH[state]
    if icon:
        pen.icon(icon, x, y, size, colors[color])
    else:
        turn = t * 300 % 360
        pen.circle(x, y, size * 0.42, mix(colors["bg"], colors[color], 0.35), line=size * 0.12)
        pen.arc(x, y, size * 0.36, turn, turn + 100, size * 0.12, colors[color])


def _sync(pen, x, y, size, state, colors):
    color, icon = SYNC[state]
    pen.circle(x, y, size / 2, colors[color])
    pen.icon(icon, x, y, round(size * 0.66), colors["bg"])


class App:
    """
    source:   where the manifests live, shown under the name.
    revision: the commit at the start.
    """

    def __init__(self, name, resources, source="", revision="", box=(90, 60, 1740, 960),
                 theme="paper", size=(1920, 1080), scale=1):
        self.name, self.source, self.revision = name, source, revision
        self.box, self.scale, self.colors = box, scale, load(theme)
        check_inside(f"app {name!r}", box, size)
        self.resources = {r.key: r for r in resources}
        if len(self.resources) < len(resources):
            raise ValueError(f"app {name!r}: two resources share a kind and a name")
        children = {None: []}
        for r in resources:
            if r.parent is not None and r.parent not in self.resources:
                raise ValueError(f"{r.key}: there is no parent {r.parent!r}")
            children.setdefault(r.parent, []).append(r.key)

        # Leaves take one row each; a parent sits in the middle of its children.
        self.depth, rows, count = {}, {}, 0

        def place(key, depth):
            nonlocal count
            self.depth[key] = depth
            below = children.get(key, [])
            if not below:
                rows[key] = count
                count += 1
            else:
                for child in below:
                    place(child, depth + 1)
                rows[key] = (rows[below[0]] + rows[below[-1]]) / 2

        place(None, 0)
        if len(self.depth) <= len(self.resources):
            raise ValueError(f"app {name!r}: some resources are each other's parent")
        x, y, w, h = box
        self.node_w = round(max([text_width(name, 24, "semibold") + 90] + [
            max(text_width(r.name, 24, "semibold"), text_width(r.kind, 20) + 72) + 90
            for r in resources]))
        levels = max(self.depth.values()) + 1
        space = (w - levels * self.node_w) / max(1, levels - 1)
        if levels > 1 and space < MIN_LINK:
            raise ValueError(f"app {name!r}: {levels} levels of {self.node_w}px do not fit in "
                             f"{w}px. Use shorter names")
        space = min(space, 170)
        left = x + (w - levels * self.node_w - (levels - 1) * space) / 2
        top, room = y + HEAD + SPACE, h - HEAD - SPACE
        pitch = min(NODE_H + 34, (room - NODE_H) / max(1, count - 1))
        if pitch < NODE_H + GAP and count > 1:
            raise ValueError(f"app {name!r}: {count} rows do not fit in {h}px")
        top += (room - NODE_H - pitch * (count - 1)) / 2
        self.spots = {k: (left + self.depth[k] * (self.node_w + space), top + rows[k] * pitch)
                      for k in self.depth}
        self.space = space

    # -- state -------------------------------------------------------------

    def _state(self, key, moves, t, default):
        now = state_at(moves.get(key, []), t)
        return now[1] if now else default

    def draw(self, img, t, at=None, health=None, sync=None, revision=(), syncing=(),
             highlight=None, alpha=1.0):
        """Draw the app at time t onto an RGBA frame, in place.

        at:       {resource: cue}; a (start, end) pair removes it again.
        health:   {resource: [(time, state), ...]}: Healthy, Progressing, Degraded,
                  Suspended or Missing.
        sync:     {resource: [(time, state), ...]}: Synced or OutOfSync.
        revision: [(time, commit), ...]. syncing: [(start, end), ...] of sync operations.
        """
        c, names = self.colors, list(self.resources)
        at = known(at, names, "resource")
        health = check(health, names, "resource", HEALTH)
        sync = check(sync, [k for k in names if self.depth[k] == 1], "resource in Git", SYNC)
        highlight = known(highlight, names, "resource")
        cues = {k: at.get(k, 0.5 + STAGGER * i) for i, k in enumerate(names)}
        here = [k for k in names if cues[k] is not None and t >= start(cues[k])
                and not (isinstance(cues[k], tuple) and t > cues[k][1])]
        order = list(HEALTH)
        healths = {k: self._state(k, health, t, "Healthy") for k in names}
        syncs = {k: self._state(k, sync, t, "Synced") for k in names if self.depth[k] == 1}
        app_health = max((healths[k] for k in here), key=order.index, default="Healthy")
        app_sync = "OutOfSync" if any(syncs.get(k) == "OutOfSync" for k in here) else "Synced"

        pen = Pen(img, self.scale, during(t, 0.0) * alpha, rise(t, 0.0))
        if pen.alpha <= 0:
            return
        self._header(pen, t, app_health, app_sync, revision, syncing)

        grey = mix(c["dim"], c["bg"], 0.45)
        for key in names:
            shown = during(t, cues[key], 0.4)
            if shown <= 0:
                continue
            (px, py), (nx, ny) = self.spots[self.resources[key].parent], self.spots[key]
            x0, y0, y1 = px + self.node_w + 8, py + NODE_H / 2, ny + NODE_H / 2
            path = [(x0, y0), (x0 + self.space / 2 - 8, y0), (x0 + self.space / 2 - 8, y1),
                    (nx - 8, y1)]
            p = clamp((t - start(cues[key])) / max(0.3, length(path) / 900))
            line = Pen(img, self.scale, shown * alpha)
            line.line(partial(path, p), 3, grey)
            if p >= 1:
                line.arrow(nx - 6, y1, 1, 0, grey, 14)

        self._node(pen, None, self.name, "Application", "git", t, app_health, app_sync, 0)
        for key in names:
            r, cue = self.resources[key], cues[key]
            node = Pen(img, self.scale, during(t, cue, 0.4) * alpha, rise(t, cue, 0.4))
            if node.alpha > 0:
                self._node(node, key, r.name, r.kind, r.icon or KINDS.get(r.kind, "file"), t,
                           healths[key], syncs.get(key), during(t, highlight.get(key)))

    def _header(self, pen, t, health, sync, revision, syncing):
        c = self.colors
        x, y, w, _ = self.box
        pen.panel(x, y, w, HEAD, c["bg"], c["border"])
        pen.icon("git", x + 56, y + HEAD / 2, 48, c["blue"])
        pen.text(x + 100, y + (44 if self.source else HEAD / 2), self.name, 34, c["text"],
                 "semibold")
        pen.text(x + 100, y + 84, self.source, 22, c["dim"])
        commit = ([(-1e9, self.revision)] + sorted(m for m in revision if m[0] <= t))[-1]
        running = any(a <= t < b for a, b in syncing)
        ended = [b for a, b in syncing if t >= b]
        blocks = [("App health", health), ("Sync status", sync), ("Last sync", None)]
        bw = 260
        bx = x + w - bw * len(blocks) - 10
        for i, (label, value) in enumerate(blocks):
            left = bx + i * bw
            pen.rect(left - 26, y + 22, 2, HEAD - 44, mix(c["bg"], c["border"], 0.8))
            pen.text(left, y + 40, label, 20, c["dim"])
            if label == "App health":
                _health(pen, left + 14, y + 82, 30, value, t, c)
                color = HEALTH[value][0]
            elif label == "Sync status":
                _sync(pen, left + 14, y + 82, 28, value, c)
                color = SYNC[value][0]
            elif running:
                turn = t * 300 % 360
                pen.circle(left + 14, y + 82, 12.5, mix(c["bg"], c["blue"], 0.35), line=3.5)
                pen.arc(left + 14, y + 82, 10.8, turn, turn + 100, 3.5, c["blue"])
                value, color = "Syncing", "blue"
            else:
                _sync(pen, left + 14, y + 82, 28, "Synced", c)
                value, color = "Sync OK", "green"
                if ended:
                    glow = 1 - during(t, max(ended), 1.2)
                    pen.circle(left + 14, y + 82, 14 + 16 * (1 - glow), c["green"], glow, line=3)
            pen.text(left + 40, y + 82, value, 28, c[color], "semibold")
        if commit[1]:
            fresh = 1 - during(t, commit[0] + 1.2) if commit[0] > 0 else 0
            tw = text_width(commit[1], 22, "mono")
            rx = bx - 60 - tw
            pen.text(rx, y + 40, "Commit", 20, c["dim"])
            pen.rect(rx - 10, y + 64, tw + 20, 36, mix(c["bar"], c["blue"], 0.3 * fresh), 8)
            pen.text(rx, y + 82, commit[1], 22, c["text"], "mono")

    def _node(self, pen, key, name, kind, icon, t, health, sync, on):
        c = self.colors
        x, y = self.spots[key]
        w = self.node_w
        edge = c["border"]
        if sync == "OutOfSync" or health in ("Degraded", "Missing"):
            edge = c["red"] if health == "Degraded" else c["yellow"]
        pen.panel(x, y, w, NODE_H, c["bg"], edge, radius=12)
        pen.icon(icon, x + 38, y + NODE_H / 2, 38, c["blue"] if key is None else c["dim"])
        pen.text(x + 72, y + 30, name, 24, c["text"], "semibold")
        pen.text(x + 72, y + 61, kind, 20, c["dim"])
        _health(pen, x + w - 26, y + 61, 24, health, t, c)
        if sync:
            _sync(pen, x + w - 58, y + 61, 22, sync, c)
        pen.rect(x, y, w, NODE_H, c["blue"], 12, on, line=4)
