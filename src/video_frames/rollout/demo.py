"""What `frames rollout` renders: a good canary, a bad one, and a blue-green switch."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import Analysis, Pause, Rollout, Weight


def canary(values):
    return [Weight(20), Pause("5m"), Analysis("Success rate", values, limit=95, unit="%"),
            Weight(50), Pause("10m")]


GOOD = Rollout("web", "1.4", "1.5", canary([99.2, 99.4, 99.1]))
BAD = Rollout("web", "1.5", "1.6", canary([98.7, 91.3, 90.8]))
SWITCH = Rollout("web", "1.6", "1.7", [Analysis("Smoke tests", [100, 100], limit=100, unit="%"),
                                       Pause()], replicas=6, strategy="blue-green")
SCENES = [(GOOD, [1.2, 2.4, 3.6, 6.0, 7.2], 8.4, 10.8), (BAD, [1.2, 2.4, 3.6, 6.0, 7.2], 8.4, 8.6),
          (SWITCH, [2.0, 4.0], 5.4, 8.6)]
SECONDS = sum(s[-1] for s in SCENES)


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    for rollout, start, end, seconds in SCENES:
        if t < seconds or rollout is SWITCH:
            rollout.draw(img, t, start, end, at=(0.1, seconds - 0.5))
            return img
        t -= seconds
    return img


def stills():
    return {"preview": frame(5.4).convert("RGB"), "aborted": frame(10.8 + 6.6).convert("RGB"),
            "blue-green": frame(19.4 + 4.6).convert("RGB")}
