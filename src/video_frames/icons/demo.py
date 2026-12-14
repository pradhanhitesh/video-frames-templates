"""What `frames icons` renders: one sheet, and each icon on its own."""
from PIL import Image

from ..shared.draw import tinted
from ..shared.icons import ICONS, icon
from ..shared.pen import Pen
from ..shared.themes import BACKDROP, load


def stills():
    c = load("paper")
    sheet = Image.new("RGBA", (1920, 1080), BACKDROP)
    pen = Pen(sheet)
    for i, name in enumerate(ICONS):
        x, y = 155 + i % 8 * 230, 190 + i // 8 * 240
        pen.icon(name, x, y - 24, 96, c["text"])
        pen.text(x, y + 68, name, 26, c["dim"], align="center")
    return {"preview": sheet.convert("RGB"),
            **{name: tinted(icon(name, 256), c["text"]) for name in ICONS}}
