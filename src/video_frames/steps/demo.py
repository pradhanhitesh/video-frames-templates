"""What `frames steps` renders."""
from PIL import Image

from ..shared.themes import BACKDROP
from ..title import Title
from .template import Step, Steps

HEADING = Title("A nightly ETL run", box=(120, 250, 1680, 110), title_size=64, line=False)
ETL = Steps([
    Step("Extract", "Read new orders", icon="cloud"),
    Step("Validate", "Check every row", icon="file"),
    Step("Transform", "Clean and join", icon="gear"),
    Step("Load", "Fill the warehouse", icon="database"),
    Step("Train", "Refresh the model", icon="model"),
], box=(120, 480, 1680))
SECONDS = 10.0


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    HEADING.draw(img, t, at=0.2)
    ETL.draw(img, t, at=0.5, start=[1.6, 3.0, 4.4, 5.8, 7.2], end=8.6)
    return img


def stills():
    return {"preview": frame(5.3).convert("RGB")}
