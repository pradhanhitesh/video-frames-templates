"""What `frames outro` renders."""
from PIL import Image

from ..shared.themes import SLATE_BACKDROP
from .template import Outro

PARTS = ["Machine learning", "Deep learning", "LLMs", "RAG & tools", "AI agents"]
NEXT = Outro("Next: deep learning", "What if the data is a photo of a cat?",
             videos=["Next episode", "Whole playlist"], parts=PARTS, current="Deep learning",
             accent="green", theme="slate")
LAST = Outro("That is the whole stack", "Five boxes, from data to agents",
             videos=["Start again from episode 1"], parts=PARTS,
             accent="magenta", theme="slate")
SECONDS = 10.0


def frame(t, outro=NEXT):
    img = Image.new("RGBA", (1920, 1080), SLATE_BACKDROP)
    outro.draw(img, t, at=(0.2, 9.4), slots=0.9)
    return img


def stills():
    return {"preview": frame(5).convert("RGB"), "last": frame(5, LAST).convert("RGB")}
