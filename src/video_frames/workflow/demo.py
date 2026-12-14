"""What `frames workflow` renders: a training run that succeeds, and one that fails."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import Task, Workflow


def tasks(**check):
    return [
        Task("extract", seconds=1.4, icon="cloud"),
        Task("validate", after=["extract"], seconds=1.4, icon="file", **check),
        Task("features", after=["validate"], seconds=1.4, icon="gear"),
        Task("train", after=["features"], seconds=2.0, icon="gpu", items=["small", "large"]),
        Task("evaluate", after=["train"], seconds=1.2, icon="chart"),
    ]


GOOD = Workflow("train-forecast-x7k2p", tasks(fails=1))
BAD = Workflow("train-forecast-m4d9q", tasks(ok=False))
FIRST = 1.2 + GOOD.seconds + 1.8
SECONDS = FIRST + 1.2 + BAD.seconds + 2.5


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    if t < FIRST:
        GOOD.draw(img, t, at=(0.1, FIRST - 0.5))
    else:
        BAD.draw(img, t - FIRST, at=0.1)
    return img


def stills():
    return {"preview": frame(7.6).convert("RGB"), "failed": frame(SECONDS - 0.5).convert("RGB")}
