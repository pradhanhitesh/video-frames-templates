"""A YouTube thumbnail: a few big words and one simple picture.

    from video_frames.thumbnail import Thumbnail

    Thumbnail("What *is* this?", art={"kind": "flow", "label": "ML"},
              badge="Episode 1").save("EP01_thumbnail.png")

Words between asterisks get the accent colour. The text is set as large as it fits. The
bottom right corner stays empty, because YouTube puts the video's length there.

To make many at once, list them in a JSON file and run `thumbnail episodes.json`:

    [{"name": "EP01", "text": "What *is* this?", "badge": "Episode 1",
      "art": {"kind": "flow", "label": "ML"}}]

The kinds of art and their options are in art.py.
"""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image

from ..shared.draw import text_width, wrap
from ..shared.pen import Pen
from ..shared.themes import BACKDROP, SLATE_BACKDROP, load, rgb
from .art import ART

LARGEST, SMALLEST = 270, 130        # text size; smaller is unreadable in a list of videos
LINE_HEIGHT = 1.08
MAX_BYTES = 2_000_000       # small enough for every way of uploading
PAGES = {"slate": SLATE_BACKDROP, "paper": BACKDROP}
# (text box, art box) as x, y, width, height
LAYOUTS = {"side": ((100, 90, 830, 900), (990, 150, 830, 740)),
           "top": ((100, 90, 1720, 480), (100, 610, 1720, 290))}


class Thumbnail:
    """
    text:   a few words; *asterisks* colour the ones between them.
    art:    {"kind": name, ...options}, see art.py. None: text only.
    badge:  small label in the top left corner, e.g. "Episode 1".
    layout: "side" puts the picture on the right, "top" puts it below the text.
            Default: "top" for the wide `prompt` art, else "side".
    """

    def __init__(self, text, art=None, badge="", accent="blue", theme="slate", layout=None):
        art = dict(art or {})
        self.kind, self.options = art.pop("kind", None), art
        if self.kind not in ART and (self.kind or art):
            raise ValueError(f"no art named {self.kind!r}. Available: {', '.join(ART)}")
        layout = layout or ("top" if self.kind == "prompt" else "side")
        if layout not in LAYOUTS:
            raise ValueError(f"layout must be one of {', '.join(LAYOUTS)}, not {layout!r}")
        self.colors = load(theme)
        self.accent = self.colors[accent]
        self.colors["page"] = rgb(PAGES[theme]) if theme in PAGES else self.colors["bar"]
        self.badge = badge
        (x, y, w, h), self.art_box = LAYOUTS[layout]
        if not self.kind:
            w, h = 1720, 860
        if text.count("*") % 2:
            raise ValueError(f"{text!r} has an asterisk without a partner")
        # Every word with its colour; an asterisk may sit next to punctuation.
        self.words, strong = [], False
        for word in text.split():
            pieces = []
            for i, piece in enumerate(word.split("*")):
                strong ^= i > 0
                if piece:
                    pieces.append((piece, strong))
            if pieces:
                self.words.append(pieces)
        if not self.words:
            raise ValueError("a thumbnail needs some text")
        if badge:
            y, h = y + 110, h - 110
        self.size, self.lines = self._fit(text.replace("*", ""), w, h)
        self.text_x = x
        self.text_y = y + (h - len(self.lines) * self.size * LINE_HEIGHT) / 2

    @staticmethod
    def _fit(text, w, h):
        """The largest size at which the text fits, and its lines."""
        for size in range(LARGEST, SMALLEST - 1, -4):
            try:
                lines = wrap(" ".join(text.split()), size, w, "display")
            except ValueError:
                continue        # a word is wider than the space
            if len(lines) * size * LINE_HEIGHT <= h:
                return size, lines
        raise ValueError(f"{text!r} is too long for a thumbnail. Use fewer or shorter words")

    def image(self, scale=2):
        """The thumbnail as an RGB image, 1920x1080 times scale."""
        img = Image.new("RGBA", (1920 * scale, 1080 * scale), self.colors["page"])
        pen = Pen(img, scale)
        if self.kind:
            ART[self.kind](pen, self.colors, self.accent, self.art_box, **self.options)
        if self.badge:
            w = text_width(self.badge, 50, "semibold") + 64
            pen.rect(self.text_x, 90, w, 88, self.colors["text"], 24)
            pen.text(self.text_x + w / 2, 134, self.badge, 50, self.colors["page"],
                     "semibold", "center")
        words = iter(self.words)
        for i, line in enumerate(self.lines):
            x = self.text_x
            y = self.text_y + (i + 0.5) * self.size * LINE_HEIGHT
            for _ in line.split():
                for piece, strong in next(words):
                    pen.text(x, y, piece, self.size,
                             self.accent if strong else self.colors["text"], "display")
                    x += text_width(piece, self.size, "display")
                x += text_width(" ", self.size, "display")
        return img.convert("RGB")

    def save(self, path, scale=2):
        """Write a PNG or JPG. scale=2 gives 3840x2160, the size YouTube recommends."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        img = self.image(scale)
        if path.suffix.lower() in (".jpg", ".jpeg"):
            for quality in range(95, 50, -5):
                img.save(path, quality=quality, subsampling=0)
                if path.stat().st_size <= MAX_BYTES:
                    break
        else:
            img.save(path, optimize=True)
        return path


def main():
    """The `thumbnail` command."""
    ap = argparse.ArgumentParser(
        prog="thumbnail", description="Make YouTube thumbnails from a JSON list. Each entry "
        "has a name, a text, and optionally art, badge, accent, theme and layout.")
    ap.add_argument("file", type=Path, help="JSON file with the list")
    ap.add_argument("--only", nargs="+", metavar="name", help="make only these")
    ap.add_argument("--out", type=Path, default=Path("thumbnails"),
                    help="output folder (default: ./thumbnails)")
    ap.add_argument("--jpg", action="store_true", help="JPG instead of PNG")
    args = ap.parse_args()
    try:
        entries = json.loads(args.file.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        sys.exit(f"can't read {args.file}: {e}")
    if not isinstance(entries, list) or not all(
            isinstance(e, dict) and "name" in e and "text" in e for e in entries):
        sys.exit(f"{args.file} must be a list of entries, each with a name and a text")
    names = [e["name"] for e in entries]
    missing = set(args.only or []) - set(names)
    if missing or len(set(names)) < len(names):
        sys.exit(f"no entry named {', '.join(sorted(missing))}" if missing
                 else "two entries have the same name")
    for entry in entries:
        entry = dict(entry)
        name = entry.pop("name")
        if args.only and name not in args.only:
            continue
        try:
            path = args.out / f"{name}.{'jpg' if args.jpg else 'png'}"
            print(Thumbnail(**entry).save(path))
        except (ValueError, TypeError, KeyError, OSError) as e:
            sys.exit(f"{name}: {e}")
