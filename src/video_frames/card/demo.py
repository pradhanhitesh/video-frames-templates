"""What `frames card` renders."""
from PIL import Image

from ..shared.themes import BACKDROP
from ..title import Title
from .template import card_row

SIZE = (1920, 1080)
HEADING = Title("Three habits that shorten outages", box=(120, 270, 1680, 120),
                title_size=64, line=False)
CARDS = card_row([
    dict(title="Roll out in stages", icon="server",
         body="Ship to one region first. Widen once it stays healthy."),
    dict(title="Rehearse the restore", icon="check", accent="green",
         body="A backup only counts once you have restored from it."),
    dict(title="Keep a way in", icon="lock", accent="orange",
         body="Access tools must not depend on the system that is down."),
], box=(120, 470, 1680))
# Each card takes its turn in the light while the others step back.
TURNS = [(2.4, 3.8), (3.8, 5.2), (5.2, 6.6)]
SECONDS = 8.0


def frame(t):
    img = Image.new("RGBA", SIZE, BACKDROP)
    HEADING.draw(img, t, at=0.3)
    for i, card in enumerate(CARDS):
        others = [turn for j, turn in enumerate(TURNS) if j != i]
        card.draw(img, t, at=0.8 + i * 0.2, highlight=TURNS[i], dim=others)
    return img


def stills():
    return {"preview": frame(4.8).convert("RGB")}
