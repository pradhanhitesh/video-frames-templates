"""A neural network with signals moving forward and errors moving back.

    from video_frames.network import Network

    NET = Network([("Input", 784), ("Hidden", 128), ("Output", 3)],
                  outputs={"Cat": 0.91, "Dog": 0.07, "Bird": 0.02})

    def scene(fr, t, S, T):
        NET.draw(fr.img, t, forward=[0.2 * S, 0.7 * S], backward=[0.45 * S])

Large layers show a few nodes and their real size underneath. Activations are
illustrative: they come from a fixed random pattern, not from a model.
"""
import random

from ..shared.draw import check_inside, text_width
from ..shared.pen import Pen
from ..shared.themes import load, mix
from ..shared.timing import clamp, during, ease, rise, start

LABEL = 26
PASS = 1.8          # seconds for one trip through the network
TRAIL = 0.45        # length of the travelling signal, as part of a gap


class Network:
    """
    layers:   [(name, size), ...] from left to right.
    outputs:  names for the last layer, or {name: score} to show scores too.
    max_nodes: layers with more nodes than this are shortened.
    """

    def __init__(self, layers, outputs=(), max_nodes=7, box=(160, 130, 1600, 820),
                 theme="paper", size=(1920, 1080), scale=1):
        self.layers, self.scale, self.colors = list(layers), scale, load(theme)
        check_inside("network", box, size)
        if len(self.layers) < 2:
            raise ValueError("a network needs at least two layers")
        self.outputs = list(outputs.items()) if isinstance(outputs, dict) else [
            (name, None) for name in outputs]
        if self.outputs and len(self.outputs) != self.layers[-1][1]:
            raise ValueError(f"network: {len(self.outputs)} output names for "
                             f"{self.layers[-1][1]} output nodes")
        if self.outputs and len(self.outputs) > max_nodes:
            raise ValueError(f"network: only {max_nodes} outputs can be named")
        x, y, w, h = box
        side = max((text_width(n, LABEL, "semibold") + (80 if s is not None else 0)
                    for n, s in self.outputs), default=0)
        most = max(min(n, max_nodes) for _, n in self.layers)
        room = h - 100
        self.step = min(112, room / most)
        self.r = min(32, self.step * 0.34)
        if self.r < 10:
            raise ValueError(f"network: {most} nodes do not fit in {h}px. Lower max_nodes")
        first = x + 80
        gap = (w - 160 - side - (30 if side else 0)) / (len(self.layers) - 1)
        if gap < 4 * self.r:
            raise ValueError(f"network: {len(self.layers)} layers do not fit in {w}px")
        self.nodes, self.dots, cy = [], [], y + room / 2
        for i, (_, count) in enumerate(self.layers):
            lx = first + i * gap
            shown = min(count, max_nodes)
            spots = [(lx, cy + (k - (shown - 1) / 2) * self.step) for k in range(shown)]
            hidden = count > max_nodes
            # The node before the last makes way for three dots.
            self.dots.append(spots.pop(-2) if hidden else None)
            self.nodes.append(spots)
        self.label_y = y + h - 62
        rnd = random.Random(7)
        self.edges = [[(a, b, 0.25 + 0.75 * rnd.random()) for a in self.nodes[i]
                       for b in self.nodes[i + 1]] for i in range(len(self.layers) - 1)]

    def _level(self, run, layer, node):
        """How strongly a node lights up on one forward pass."""
        if layer == len(self.layers) - 1 and self.outputs and self.outputs[0][1] is not None:
            return self.outputs[node][1]
        return random.Random(f"{run}:{layer}:{node}").random()

    def draw(self, img, t, at=0.0, forward=(), backward=(), seconds=PASS, alpha=1.0):
        """Draw the network at time t onto an RGBA frame, in place.

        forward, backward: start times of the passes. seconds: length of each pass.
        """
        c, last = self.colors, len(self.layers) - 1
        if during(t, at) * alpha <= 0:
            return
        pens = [Pen(img, self.scale, during(t, at) * during(t, start(at) + 0.12 * i) * alpha,
                    rise(t, start(at) + 0.12 * i)) for i in range(last + 1)]
        faint = mix(c["dim"], c["bg"], 0.35)
        for i, edges in enumerate(self.edges):
            pens[i + 1].lines([(a, b) for a, b, _ in edges], 2, faint,
                              weights=[0.12 + 0.4 * w for *_, w in edges])

        # A wave position of 1.5 is halfway between the second and the third layer.
        for begins, color, back in ((forward, c["blue"], False), (backward, c["orange"], True)):
            for begin in begins:
                p = (t - begin) / seconds
                if not 0 <= p <= 1:
                    continue
                wave = p * (last + TRAIL)
                for i in range(last):
                    head = wave - (last - 1 - i if back else i)
                    lo, hi = clamp(head - TRAIL), clamp(head)
                    if hi <= lo:
                        continue
                    if back:
                        lo, hi = 1 - hi, 1 - lo
                    pieces = [((a[0] + (b[0] - a[0]) * lo, a[1] + (b[1] - a[1]) * lo),
                               (a[0] + (b[0] - a[0]) * hi, a[1] + (b[1] - a[1]) * hi))
                              for a, b, _ in self.edges[i]]
                    pens[i].lines(pieces, 3.5, color,
                                  weights=[0.25 + 0.75 * w for *_, w in self.edges[i]])

        for i, spots in enumerate(self.nodes):
            pen = pens[i]
            if pen.alpha <= 0:
                continue
            x = spots[0][0]
            # When each pass reaches this layer.
            ahead = [(b + seconds * i / (last + TRAIL), n) for n, b in enumerate(sorted(forward))]
            behind = [b + seconds * (last - i) / (last + TRAIL) for b in backward]
            for k, (nx, ny) in enumerate(spots):
                level = 0.0
                for when, run in ahead:
                    level += (self._level(run, i, k) - level) * ease((t - when) / 0.3)
                pen.circle(nx, ny, self.r, mix(c["bg"], c["blue"], 0.9 * level))
                pen.circle(nx, ny, self.r, mix(c["dim"], c["blue"], 0.5), line=3)
                flash = max((ease((t - b) / 0.2) * (1 - ease((t - b - 0.25) / 0.5))
                             for b in behind), default=0)
                pen.circle(nx, ny, self.r + 5, c["orange"], flash, line=6)
                if i == last and self.outputs:
                    name, score = self.outputs[k]
                    best = score is not None and score == max(s for _, s in self.outputs)
                    done = ease((t - ahead[0][0]) / 0.4) if ahead and score is not None else 0
                    pen.text(nx + self.r + 20, ny, name, LABEL, c["text"],
                             "semibold" if best and done >= 1 else "regular")
                    if score is not None:
                        pen.text(nx + self.r + 36 + max(text_width(n, LABEL, "semibold")
                                                        for n, _ in self.outputs),
                                 ny, f"{score:.0%}", LABEL, c["text"] if best else c["dim"],
                                 "semibold" if best else "regular", alpha=done)
            if self.dots[i]:
                for dy in (-14, 0, 14):
                    pen.circle(x, self.dots[i][1] + dy, 4, c["dim"])
            name, count = self.layers[i]
            pen.text(x, self.label_y, name, LABEL, c["text"], "semibold", "center")
            pen.text(x, self.label_y + 36, f"{count:,}", 24, c["dim"], align="center")
