"""What `frames chart` renders. All numbers are made up for the demo."""
import random

from PIL import Image

from ..shared.themes import BACKDROP
from .template import BarChart, LineChart, Meter, ScatterChart

LATENCY = BarChart(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
                   [180, 210, 195, 240, 420, 310, 190], title="API response time, p95 (sample data)",
                   unit=" ms", limit=(300, "Alert"))
LOSS = LineChart(range(1, 13), {
    "Training": [2.30, 1.62, 1.21, 0.95, 0.77, 0.64, 0.54, 0.46, 0.40, 0.35, 0.31, 0.28],
    "Validation": [2.34, 1.71, 1.36, 1.14, 1.00, 0.92, 0.88, 0.87, 0.89, 0.93, 0.98, 1.04],
}, title="Loss per epoch (sample data)", x_title="Epoch", marker=(8, "Early stop"))


def _blob(cx, cy, n, seed):
    rnd = random.Random(seed)
    return [(round(rnd.gauss(cx, 0.8), 2), round(rnd.gauss(cy, 0.7), 2)) for _ in range(n)]


GROUPS = ScatterChart({"New": _blob(2.6, 3.0, 24, 1), "Regular": _blob(5.2, 6.6, 24, 2),
                       "At risk": _blob(8.0, 3.2, 24, 3)},
                      title="Customer segments (sample data)",
                      x_title="Orders per month", y_title="Visits per week")
DISK = Meter("Disk on worker-2", 100, " GB", limit=80)

SCENES = [(LATENCY, 5.0), (LOSS, 5.5), (GROUPS, 5.0), (DISK, 4.5)]
SECONDS = sum(s for _, s in SCENES)


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    for chart, seconds in SCENES:
        if t < seconds or chart is DISK:
            cue = (0.1, seconds - 0.5)
            if chart is GROUPS:
                chart.draw(img, t, at=cue, reveal=2.2)
            elif chart is DISK:
                chart.draw(img, t, [(0.4, 42), (1.6, 91), (3.0, 55)], at=cue)
            else:
                chart.draw(img, t, at=cue)
            return img
        t -= seconds
    return img


def stills():
    return {"preview": frame(9.5).convert("RGB"), "bars": frame(4.0).convert("RGB"),
            "scatter": frame(14.5).convert("RGB"), "meter": frame(17.8).convert("RGB")}
