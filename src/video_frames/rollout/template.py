"""An Argo Rollouts release: traffic moves to the new version step by step.

    from video_frames.rollout import Analysis, Pause, Rollout, Weight

    WEB = Rollout("web", "1.4", "1.5", steps=[
        Weight(20), Pause("5m"), Analysis("Success rate", [99.2, 99.4], limit=95, unit="%"),
        Weight(50), Pause("10m"),
    ])

    def scene(fr, t, S, T):
        WEB.draw(fr.img, t, start=[S * f for f in (0.1, 0.2, 0.3, 0.6, 0.7)], end=0.85 * S)

After the last step the new version takes all traffic. If an Analysis measures a
value past its limit, the rollout aborts by itself: all traffic goes back to the
old version and the rollout is Degraded.

strategy="blue-green" starts the new version next to the old one without traffic
and switches everything at once at the end. It takes Pause and Analysis steps.
"""
from dataclasses import dataclass

from ..shared.draw import check_inside, text_width
from ..shared.pen import Pen, partial
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, ease, rise
from ..shared.timing import start as first
from ..steps import Step, Steps

LANE, GAP, CHECKS, STEPS = 232, 26, 92, 196     # heights
SHIFT = 0.7                 # seconds for traffic to move to a new weight
KEEP_OLD = 1.2              # seconds the old pods stay after a blue-green switch
EVERY, SPEED = 0.075, 440   # seconds between requests, pixels per second


@dataclass
class Weight:
    """Send this percentage of traffic to the new version."""
    percent: int


@dataclass
class Pause:
    """duration is only text; leave it out for a manual approval."""
    duration: str = ""


@dataclass
class Analysis:
    """limit is the lowest good value, or the highest one with below=True."""
    metric: str
    values: list
    limit: float
    unit: str = ""
    below: bool = False

    def good(self, value):
        return value <= self.limit if self.below else value >= self.limit


class Rollout:
    """old, new: versions. replicas: pods at full size, up to 10."""

    def __init__(self, name, old, new, steps, replicas=10, strategy="canary",
                 box=(120, 60, 1680, 960), theme="paper", size=(1920, 1080), scale=1):
        if strategy not in ("canary", "blue-green"):
            raise ValueError(f"strategy must be 'canary' or 'blue-green', not {strategy!r}")
        if not 1 <= replicas <= 10:
            raise ValueError(f"rollout {name!r}: use 1 to 10 replicas, got {replicas}")
        self.name, self.old, self.new, self.steps = name, old, new, list(steps)
        self.replicas, self.blue_green = replicas, strategy == "blue-green"
        if self.blue_green and any(isinstance(s, Weight) for s in self.steps):
            raise ValueError("a blue-green rollout has no Weight steps, it switches at the end")
        self.box, self.scale, self.colors = box, scale, load(theme)
        check_inside(f"rollout {name!r}", box, size)
        x, y, w, h = box
        self.checks = [s for s in self.steps if isinstance(s, Analysis)]
        need = 2 * LANE + GAP + (CHECKS + GAP if self.checks else 0) + GAP + STEPS
        if need > h or w < 1300:
            raise ValueError(f"rollout {name!r} needs 1300 x {need}px, the box has {w} x {h}px")
        self.top = y + (h - need) / 2
        self.lane_x = x + 600
        self.lanes = [self.top, self.top + LANE + GAP]
        self.hub = (x + 190, self.top + LANE + GAP / 2 + 34)
        self.checks_y = self.top + 2 * (LANE + GAP)
        self.steps_y = self.checks_y + (CHECKS + GAP if self.checks else 0)
        for s in self.checks:
            wide = text_width(f"{s.metric}  {self._rule(s)}", 26, "semibold") + 140 * len(s.values)
            if wide > w - 120:
                raise ValueError(f"analysis {s.metric!r}: {len(s.values)} values do not fit")
        self.strip = Steps([self._step(s) for s in self.steps],
                           box=(x + 20, round(self.steps_y + 34), w - 40), theme=theme,
                           size=size, scale=scale)

    @staticmethod
    def _rule(s):
        return f"{'at most' if s.below else 'at least'} {s.limit:g}{s.unit}"

    @staticmethod
    def _step(s):
        if isinstance(s, Weight):
            return Step(f"Weight {s.percent}%", icon="up")
        if isinstance(s, Pause):
            return Step(f"Pause {s.duration}" if s.duration else "Approve", icon="pause")
        return Step("Analysis", icon="chart")

    def _plan(self, start, end):
        """Weight changes as [(time, percent)], and the time of an abort or None."""
        stops = [*start, end]
        weights = [(-1e9, 0)]
        for i, s in enumerate(self.steps):
            if isinstance(s, Weight):
                weights.append((start[i], s.percent))
            elif isinstance(s, Analysis):
                for when, value in self._measured(i, stops):
                    if not s.good(value):
                        return [*weights, (when, 0)], when
        return [*weights, (end, 100)], None

    def _measured(self, i, stops):
        """When each value of an analysis comes in."""
        s, (a, b) = self.steps[i], (stops[i], stops[i + 1])
        return [(a + (b - a) * (k + 1) / (len(s.values) + 0.6), v)
                for k, v in enumerate(s.values)]

    @staticmethod
    def _follow(points, t, seconds):
        """Move from value to value at the given times."""
        value = points[0][1]
        for when, target in points[1:]:
            value += (target - value) * ease((t - when) / seconds)
        return value

    def draw(self, img, t, start, end, at=0.0, alpha=1.0):
        """Draw the rollout at time t onto an RGBA frame, in place.

        start: one time per step. end: when the last step is done.
        """
        if len(start) != len(self.steps):
            raise ValueError(f"start needs {len(self.steps)} times, one per step, got {len(start)}")
        pen = Pen(img, self.scale, during(t, at) * alpha, rise(t, at))
        if pen.alpha <= 0:
            return
        c, (x, y, w, _) = self.colors, self.box
        weights, abort = self._plan(start, end)
        share = self._follow(weights, t, SHIFT)
        tone = (c["blue"], c["orange"])

        # Pods follow the weight, rounded to whole pods with halves rounded up.
        n = self.replicas
        if self.blue_green:
            begin = first(at) + 0.8
            new = [(0, 0), (begin, n)] + ([(abort, 0)] if abort else [])
            old = [(0, n)] + ([] if abort else [(end + KEEP_OLD, 0)])
        else:
            new = [(when, int(n * p / 100 + 0.5)) for when, p in weights]
            old = [(when, n - k) for when, k in new]
        pods = [self._follow(points, t, SHIFT) for points in (old, new)]

        # Name and state
        if abort is not None and t >= abort:
            state, color = "Degraded", c["red"]
        elif t >= end:
            state, color = "Healthy", c["green"]
        else:
            active = max((i for i, s in enumerate(start) if s <= t), default=None)
            waits = active is not None and isinstance(self.steps[active], Pause)
            state, color = ("Paused", c["magenta"]) if waits else ("Progressing", c["blue"])
            if t < start[0] and not self.blue_green:
                state, color = "Healthy", c["green"]
        pen.text(x, self.top + 30, self.name, 48, c["text"], "display")
        pen.circle(x + 11, self.top + 88, 9, color)
        pen.text(x + 34, self.top + 88, state, 30, color, "semibold")

        self._traffic(pen, t, weights, share, tone, first(at))
        names = ("Active", "Preview") if self.blue_green else ("Stable", "Canary")
        if t >= end and abort is None:
            names = ("Previous", "Active" if self.blue_green else "Stable")
        for i, (version, percent) in enumerate(((self.old, 100 - share), (self.new, share))):
            self._lane(pen, self.lanes[i], names[i], version, percent, pods[i], tone[i],
                       i == 1 and abort is not None and t >= abort)

        stops = [*start, end]
        if self.checks:
            self._analysis(pen, t, stops, abort)
        pen.panel(x, self.steps_y, w, STEPS, c["bg"], c["border"])
        self.strip.draw(img, t, at=at, start=list(start), end=end, fail=abort, alpha=alpha)

    def _traffic(self, pen, t, weights, share, tone, begin):
        c, (hx, hy) = self.colors, self.hub
        paths = []
        for top in self.lanes:
            ly = top + LANE / 2
            paths.append([(hx + 84, hy), (hx + 230, hy), (hx + 230, ly), (self.lane_x - 14, ly)])
        for path, part, color in zip(paths, (100 - share, share), tone):
            pen.line(path, 3, mix(c["dim"], c["bg"], 0.5))
            if part > 0.5:
                pen.line(path, 3 + 15 * part / 100, color, 0.22)
        pen.panel(hx - 76, hy - 66, 152, 132, c["bg"], c["border"])
        pen.icon("user", hx, hy - 14, 60, c["text"])
        pen.text(hx, hy + 40, "Users", 24, c["dim"], "semibold", "center")
        # Each request picks its side from the weight at the moment it leaves. The
        # golden ratio spreads the picks evenly, so a 20% share looks like 20%.
        spans = [sum(abs(b[0] - a[0]) + abs(b[1] - a[1]) for a, b in zip(p, p[1:])) for p in paths]
        longest = max(spans) / SPEED
        for i in range(max(0, int((t - longest - begin) / EVERY)), int((t - begin) / EVERY) + 1):
            left = begin + i * EVERY
            side = 1 if (i * 0.6180339887) % 1 < self._follow(weights, left, SHIFT) / 100 else 0
            p = (t - left) * SPEED / spans[side]
            if 0 <= p <= 1:
                pen.circle(*partial(paths[side], p)[-1], 7, tone[side])

    def _lane(self, pen, y, name, version, percent, pods, color, aborted):
        c = self.colors
        x, w = self.lane_x, self.box[0] + self.box[2] - self.lane_x
        pen.panel(x, y, w, LANE, c["bg"], c["red"] if aborted else c["border"])
        pen.rect(x + 28, y + 34, 10, 52, color, 5)
        pen.text(x + 56, y + 44, name, 30, c["text"], "semibold")
        pen.text(x + 56, y + 80, f"version {version}", 24, c["dim"])
        pen.text(x + w - 32, y + 60, f"{round(percent)}%", 56, c["text"], "semibold", "right")
        size = min(84, (w - 56) / self.replicas)
        for i in range(self.replicas):
            cx, cy = x + 28 + size * (i + 0.5), y + 160
            pen.rect(cx - size / 2 + 6, cy - 34, size - 12, 68, mix(c["bg"], c["border"], 0.45),
                     10, line=2)
            on = clamp(pods - i)
            if on > 0:
                pen.rect(cx - size / 2 + 6, cy - 34, size - 12, 68, mix(c["bg"], color, 0.16), 10,
                         on)
                pen.icon("container", cx, cy, 40, color, on)

    def _analysis(self, pen, t, stops, abort):
        c, (x, _, w, _) = self.colors, self.box
        y = self.checks_y
        # The analysis that runs now, else the latest one, else the first.
        places = [i for i, s in enumerate(self.steps) if isinstance(s, Analysis)]
        shown = max((i for i in places if stops[i] <= t), default=places[0])
        s = self.steps[shown]
        pen.panel(x, y, w, CHECKS, c["bg"], c["border"])
        waiting = t < stops[shown]
        pen.icon("chart", x + 50, y + CHECKS / 2, 38, c["dim"] if waiting else c["blue"])
        pen.text(x + 88, y + CHECKS / 2, s.metric, 26, c["text"], "semibold")
        tx = x + 88 + text_width(s.metric, 26, "semibold") + 18
        pen.text(tx, y + CHECKS / 2, self._rule(s), 24, c["dim"])
        right = x + w - 28
        for k, (when, value) in enumerate(self._measured(shown, stops)):
            if abort is not None and when > abort + 1e-9:
                break
            p = during(t, when, 0.3)
            left = right - 140 * (len(s.values) - k)
            tone = c["green"] if s.good(value) else c["red"]
            pen.rect(left + 8, y + 22, 128, CHECKS - 44, mix(c["bg"], c["border"], 0.5), 24,
                     1 - p, line=2)
            pen.rect(left + 8, y + 22, 128, CHECKS - 44, mix(c["bg"], tone, 0.14), 24, p)
            pen.icon("check" if s.good(value) else "cross", left + 32, y + CHECKS / 2, 24, tone, p)
            pen.text(left + 50, y + CHECKS / 2, f"{value:g}{s.unit}", 24, c["text"], "semibold",
                     alpha=p)
