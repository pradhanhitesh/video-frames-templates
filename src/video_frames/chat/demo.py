"""What `frames chat` renders."""
from PIL import Image

from ..shared.themes import SLATE_BACKDROP
from .template import Ask, Chat, Prompt, Reply

CHAT = Chat([
    Ask("Summarize the attached sales report in two sentences."),
    Reply("Sales grew in all four regions, led by online orders. Returns fell, so "
          "profit rose faster than revenue."),
    Ask("What should I check first?"),
    Reply("Check the March figures. Two stores reported late."),
], theme="slate")
STRIP = Prompt("The bank of the river was", box=(360, 490, 1200), font_size=40,
               theme="slate")
SECONDS = 15.0


def _page():
    return Image.new("RGBA", (1920, 1080), SLATE_BACKDROP)


def frame(t):
    img = _page()
    CHAT.draw(img, t, at=0.2)
    return img


def stills():
    strip = _page()
    STRIP.draw(strip, 2.1)
    (_, sent, _), (_, streaming, end), *_ = CHAT.schedule()
    return {"preview": frame(SECONDS - 0.5).convert("RGB"),
            "typing": frame(sent - 1.2).convert("RGB"),
            "streaming": frame((streaming + end) / 2).convert("RGB"),
            "prompt": strip.convert("RGB")}
