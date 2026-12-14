"""What `frames title` renders."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import Title

SIZE = (1920, 1080)
TITLE = Title("One server, seven VMs,\none Kubernetes cluster",
              "Building a home lab from a single machine")
SECONDS = 4.5


def frame(t):
    img = Image.new("RGBA", SIZE, BACKDROP)
    TITLE.draw(img, t, at=(0.3, 3.8))
    return img


def stills():
    return {"preview": frame(2.5).convert("RGB")}
