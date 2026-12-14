"""What `frames network` renders: predict, learn from the error, predict again."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import Network

NET = Network([("Input", 784), ("Hidden", 128), ("Hidden", 64), ("Output", 3)],
              outputs={"Cat": 0.91, "Dog": 0.07, "Bird": 0.02})
SECONDS = 9.0


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    NET.draw(img, t, at=0.2, forward=[1.4, 6.0], backward=[3.8])
    return img


def stills():
    return {"preview": frame(2.4).convert("RGB"), "backward": frame(4.7).convert("RGB")}
