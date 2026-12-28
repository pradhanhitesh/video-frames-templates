"""What `frames nested` renders."""
from PIL import Image

from ..shared.themes import SLATE_BACKDROP
from .template import Layer, Nested

STACK = Nested([
    Layer("AI", "The umbrella term"),
    Layer("Machine learning", "Learns from data"),
    Layer("Deep learning", "Stacks neural layers"),
    Layer("LLMs", "Large text transformers"),
    Layer("Agents", "LLMs in a loop, with tools"),
], theme="slate")
SECONDS = 12.0


def frame(t):
    img = Image.new("RGBA", (1920, 1080), SLATE_BACKDROP)
    STACK.draw(img, t,
               at={"AI": 0.3, "Machine learning": 1.0, "Deep learning": 1.7, "LLMs": 2.4,
                   "Agents": 3.1},
               highlight={"Agents": (4.6, 7.4), "Machine learning": 9.4},
               zoom=[(4.4, "Agents"), (7.2, None)])
    return img


def stills():
    return {"preview": frame(4.2).convert("RGB"), "zoomed": frame(6.2).convert("RGB"),
            "zooming": frame(7.9).convert("RGB"), "highlight": frame(11).convert("RGB")}
