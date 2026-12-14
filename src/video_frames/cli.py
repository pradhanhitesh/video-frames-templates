"""The `frames` command: render template demos into assets/<template>/.

A template is any folder in this package that contains a demo.py with
    stills()          {file name without extension: Pillow image}
    frame(t), SECONDS the demo clip, unless the template doesn't move
"""
import argparse
from importlib import import_module
from pathlib import Path

from .shared.video import encode

PACKAGE = Path(__file__).parent


def templates():
    return sorted(p.parent.name for p in PACKAGE.glob("*/demo.py"))


def main():
    names = templates()
    ap = argparse.ArgumentParser(
        prog="frames", description="Render template stills and demo clips.")
    ap.add_argument("template", nargs="*", metavar="template",
                    help=f"one or more of: {', '.join(names)} (default: all)")
    ap.add_argument("--video", action="store_true", help="also render demo.mp4")
    ap.add_argument("--workers", type=int, metavar="N",
                    help="processes that draw video frames (default: one per core, up to 4)")
    ap.add_argument("--out", type=Path, default=Path("assets"),
                    help="output folder (default: ./assets)")
    args = ap.parse_args()
    if args.workers is not None and args.workers < 1:
        ap.error("--workers must be at least 1")
    unknown = set(args.template) - set(names)
    if unknown:
        ap.error(f"unknown template: {', '.join(sorted(unknown))}. "
                 f"Available: {', '.join(names)}")

    for name in args.template or names:
        demo = import_module(f".{name}.demo", __package__)
        out = args.out / name
        out.mkdir(parents=True, exist_ok=True)
        for still, img in demo.stills().items():
            img.save(out / f"{still}.png")
            print(out / f"{still}.png")
        if args.video and hasattr(demo, "frame"):
            encode(out / "demo.mp4", demo.frame, demo.SECONDS, workers=args.workers)
            print(out / "demo.mp4")
