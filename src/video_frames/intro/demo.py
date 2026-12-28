"""What `frames intro` renders."""
from PIL import Image

from ..shared.themes import SLATE_BACKDROP
from .template import Intro

INTRO = Intro("Machine learning", series="I am a beginner,\nand what is this?",
              label="Episode 1", icon="chart", subtitle="Learning from examples",
              parts=["Machine learning", "Deep learning", "LLMs", "RAG & tools", "AI agents"],
              theme="slate")
SECONDS = 5.0


def frame(t):
    img = Image.new("RGBA", (1920, 1080), SLATE_BACKDROP)
    INTRO.draw(img, t, at=(0.2, 4.5), reveal=2.0)
    return img


def stills():
    return {"preview": frame(4.2).convert("RGB"), "drawing": frame(0.55).convert("RGB"),
            "question": frame(1.9).convert("RGB")}
