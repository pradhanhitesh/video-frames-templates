"""What `frames thumbnail` renders."""
from PIL import Image

from .template import Thumbnail

CAT = ["030000000030",
       "084000000480",
       "087400004780",
       "088866668880",
       "088888888880",
       "088188881880",
       "088088880880",
       "088888888880",
       "588883388885",
       "088838838880",
       "008888888800",
       "000488884000"]
EAR = [(0, 9), (0, 10), (1, 8), (1, 9), (1, 10), (2, 8), (2, 9), (2, 10)]

THUMBNAILS = {
    "preview": Thumbnail("What *is* this?", {"kind": "flow", "label": "ML"}, "Episode 1"),
    "pixels": Thumbnail("This is a *cat?*", {"kind": "pixels", "rows": CAT, "highlight": EAR},
                        "Episode 2", accent="green"),
    "prompt": Thumbnail("It only *guesses?*", {"kind": "prompt", "text": "on the muddy"},
                        "Episode 3", accent="yellow"),
    "room": Thumbnail("Let it *out*", {"kind": "room", "label": "LLM"}, "Episode 4",
                      accent="orange"),
    "loop": Thumbnail("Who *stops* it?",
                      {"kind": "loop", "labels": ["Plan", "Act", "Observe", "Decide"],
                       "gate": 0}, "Episode 5", accent="magenta"),
}


def small(images):
    """All of them as small as YouTube shows them: in a grid of videos, and beside one."""
    sheet = Image.new("RGB", (1920, 400), "white")
    for i, img in enumerate(images):
        sheet.paste(img.resize((360, 202), Image.LANCZOS), (20 + i * 380, 20))
        sheet.paste(img.resize((168, 94), Image.LANCZOS), (20 + i * 380, 262))
    return sheet


def stills():
    images = {name: thumb.image(scale=1) for name, thumb in THUMBNAILS.items()}
    return {**images, "small": small(images.values())}
