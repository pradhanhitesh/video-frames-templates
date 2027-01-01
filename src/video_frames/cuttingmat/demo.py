"""What `frames cuttingmat` renders."""
from functools import partial

from .bookends import Intro, Outro
from .icons import ICONS
from .layouts import (arcs, bars, chat, code, curve, desk, flow, gate, hatch, network, ring,
                      strip, table)
from .pieces import (GOLD, GREY, INK, KRAFT, LEAF, LILAC, NAVY, PINK, PROPS, RED, SKY, WHITE, badge,
                     card, cat_photo, dot, headline, house, label, pixels, poster, prop, receipt, sheet,
                     slip, tag, tree, vellum)
from .stage import still
from .thumbnail import Thumbnail

SECONDS = 12.0
PARTS = ["Machine learning", "Deep learning", "LLMs", "RAG & tools", "AI agents"]
SOLD = [(60, 155), (90, 230), (110, 270), (140, 355)]
WALLS = [(PINK, NAVY), (SKY, RED), (WHITE, NAVY), (LILAC, RED)]


def _x(m2):
    return 430 + (m2 - 40) * 10


def _y(price):
    return 820 - (price - 100) * 2.1667


def clip(S):
    """What will this house sell for? The answer comes from a string past houses already sold."""
    S.put(house(), 560, 800, -3, 0.2, 3.4, 2.3)
    S.put(tree(), 900, 800, 0, 0.5, 3.4, 1.7)
    S.put(headline("WHAT WILL IT SELL FOR?", 80, RED, WHITE), 1330, 320, -2, 0.9, 3.4)
    S.put(tag("?", 92, WHITE, RED), 1330, 540, 6, 1.4, 3.4, wiggle=2.0)
    S.put(label("Size in square metres", 38), 960, 985, -.6, 3.6)
    S.put(label("Price in thousands", 38), 250, 90, -1.5, 3.7)
    for i, ((m2, price), (wall, roof)) in enumerate(zip(SOLD, WALLS)):
        at = 4.0 + .45 * i
        S.put(house(wall, roof, 20 + 9 * i), _x(m2), _y(price) + 52, (-4, 3, -2, 4)[i], at, scale=.62)
        S.put(tag(str(price), 34), _x(m2) + 125, _y(price) + 66, (6, -5, 6, -4)[i], at + .2)
        S.put(label(str(m2), 34, pad=14), _x(m2), 905, (-3, 2, -2, 3)[i], at)
    S.string([(_x(46), _y(115)), (_x(158), _y(395))], 6.2, seconds=1.0, w=9)
    S.put(label("120", 38, GOLD, pad=14), _x(120), 905, 2, 7.6)
    S.put(house(), _x(120), _y(300) + 52, 0, 7.8, scale=.72)
    S.string([(_x(120) - 90, _y(300)), (420, _y(300))], 8.6, seconds=.6, w=6, paper=GOLD)
    S.put(tag("about 300", 60, GOLD), 250, _y(300), -4, 9.2, wiggle=10.0)
    S.put(headline("THE STRING IS THE MODEL", 56, RED, WHITE), 1400, 760, -3, 9.9)


frame = partial(still, clip)


def _pieces(S):
    S.put(headline("PIECES OF PAPER", 64), 420, 90, -1.5)
    S.put(card("A card", "with a line and an icon", SKY, "data"), 300, 250, -1)
    S.put(card("What we ask about", "", WHITE, "tag"), 800, 250, 1, gold=0)
    S.put(tag("170,000", 52, WHITE, RED, "size + garden"), 1240, 240, 5)
    S.put(badge("check", "#3f9a55"), 1470, 240, -6)
    S.put(badge("cross"), 1610, 240, 6)
    S.put(label("a label", 42, INK, WHITE), 1770, 240, 3)
    S.put(card("No longer the point", "", WHITE, None), 300, 465, 1)
    S.put(vellum(480, 210), 300, 465, -1, alpha=.62)
    S.put(poster("A poster", "with a big icon", PINK, "book", 330, 380), 700, 570, -2)
    S.put(sheet(420, 300, NAVY, "A sheet", "for more", WHITE), 1100, 560, 1)
    S.put(label("lies on top", 40), 1100, 600, -3)
    S.put(cat_photo(), 1530, 480, 3)
    S.put(cat_photo(32), 1730, 660, -4)
    S.string([(120, 660), (440, 640)], arrow=True)
    for i, k in enumerate((WHITE, GOLD, RED, SKY, PINK, LEAF, LILAC, KRAFT, GREY, NAVY)):
        S.put(slip(80, 80, k, None, i), 120 + i * 95, 860, (-4, 3, -2)[i % 3])
        S.put(dot(k, 22), 120 + i * 95, 960)
    S.put(house(), 1210, 930, -2, scale=.85)
    S.put(tree(), 1360, 930, 0, scale=.9)
    S.put(pixels(((0, 9, 0, 9), (0, 9, 9, 9), (0, 2, 9, 2), (0, 9, 9, 9)), 52), 1560, 900, 2)


def _grid(S, names, piece, columns, step, top, scale):
    for i, name in enumerate(names):
        x, y = 130 + i % columns * step + step / 2 - 100, top + i // columns * step
        S.put(piece(name), x, y, 0, scale=scale)
        S.put(label(name.strip("_"), 28, INK, WHITE, 14), x, y + step * .39, 0)


def _props(S):
    _grid(S, sorted(set(PROPS) - set(JOURNEY)), prop, 8, 232, 125, .62)


JOURNEY = ("parcel", "parcel_open", "data_centre", "data_centre_open", "rack", "chip", "drawer",
           "birthday_card", "key", "dice", "television", "drop", "shoe_shop")


def _journey(S):
    """Small things for a message on its way: parcel, building, machine."""
    for i, name in enumerate(JOURNEY):
        row = i // 5
        x, y = 250 + i % 5 * 355 + (178 if row == 2 else 0), 190 + row * 330
        S.put(prop(name), x, y, 0, scale=.62 if "centre" in name or name == "rack" else .85)
        S.put(label(name, 30, INK, WHITE, 14), x, y + 150, 0)


def _hatch(S):
    """The counter, shut and open, and a bill."""
    hatch(S, 420, 540, 0)
    hatch(S, 1090, 540, 0, opened=1, sign_at=0, gold=2)
    S.put(receipt(380, 520, "The bill"), 1690, 540, 2)
    S.put(label("in: 0.2 cents", 38, SKY), 1690, 510, 1)
    S.put(label("out: 0.2 cents", 38, PINK), 1690, 610, 2.5)


def _icons(S):
    _grid(S, sorted(ICONS), lambda n: slip(120, 120, WHITE, _icon(n), len(n)), 9, 205, 130, 1)


_ICON_ART = {n: (lambda c, f=f: f(c, NAVY)) for n, f in ICONS.items()}


def _icon(name):
    return _ICON_ART[name]


def _chat(S):
    chat(S, [("you", "What is my name?", 0, "now"), ("ai", "Your name is Mira.", 1, "type"),
             ("you", "And how old am I?", 3, "now"), ("ai", "", 4, "wait")], 620, 480, 1000, 760)
    code(S, [("round 1  forecast(Friday)", 0, None), ("  80% chance of rain", 1, "#a33d22"),
             ("round 2  find_room(12)", 2, None)], 1500, 420, 720, 400, "agent log", size=34,
         numbers=False, rot=1, lit=[(1, 1, 2, 9)])
    strip(S, "Do I need an umbrella today?", 1500, 790, 720, size=40)


def _flows(S):
    flow(S, [("Data", "Houses and prices", SKY, "data"),
             ("Model", "Finds the pattern", WHITE, "chart"),
             ("Prediction", "About 300 thousand", WHITE, "tag")], 170, [0, .5, 1], gold={2: 2})
    ring(S, [("Plan", "What next?", WHITE, None), ("Act", "Use a tool", SKY, None),
             ("Observe", "Read the result", PINK, None), ("Decide", "Done, or again?", WHITE, None)],
         [0, .3, .6, .9], back=1.4, laps=[4.2], x=600, y=650, dx=290, dy=170, w=390, h=150)
    S.put(card("Email", "", WHITE, "mail", 280, 140), 1240, 620, -1)
    gate(S, 1600, 640, 0)
    S.put(prop("robot"), 1230, 860, 2, scale=.9)


def _network(S):
    network(S, [("Pixels", 7), ("Edges", 7), ("Shapes", 6), ("Parts", 5), ("Answer", 3)], 0,
            x=800, w=1240, answers=["Cat", "Dog", "Car"],
            scores={"Cat": ("94%", 3), "Dog": ("5%", 3), "Car": ("1%", 3)}, passes=[2.0])


def _attention(S):
    arcs(S, ["We", "sat", "by", "the", "river,", "on", "the", "muddy", "bank."], 8,
         {0: .02, 1: .06, 2: .03, 3: .01, 4: .48, 5: .04, 6: .01, 7: .35}, 0)
    S.put(headline("WHICH WORDS EXPLAIN BANK?", 64), 960, 120, -1)


def _tables(S):
    table(S, ("Measure", "Before", "After"), [("Task success", "78%", "91%"),
          ("Rules followed", "100%", "94%")], 0, x=560, y=130, widths=(420, 230, 230),
          marks={(1, 2): (RED, 0)})
    bars(S, [("Training photos", 98, SKY), ("New photos", 71, PINK)], 0, x=1450, h=480, base=880,
         w=210, gap=190)
    curve(S, [2.4, 1.9, 1.5, 1.15, .9, .7, .56, .46, .39, .34], 0, x=580, y=720, w=820, h=330,
          seconds=2, up="Loss")


def _desk(S):
    desk(S, [("Instructions", .05, WHITE, 0, None), ("Earlier messages", .72, PINK, 0, None),
             ("Retrieved passages", .16, SKY, 0, None), ("Your question", .07, GOLD, 0, None)], 1.16,
         title="The desk", sub="everything the model can see")


INTRO = Intro("Machine learning", ("I am a beginner,", "and what is this?"), "Episode 1",
              "Learning from examples", "chart", PARTS, 0, "your channel")
OUTRO = Outro("Next: deep learning", "What if your data is a photo of a cat?", parts=PARTS,
              current=1, channel="your channel")


def _thumbnail_art(S):
    S.put(house(), 1420, 880, 3, scale=3.1)
    S.put(tag("?", 190, WHITE, RED), 1560, 330, 8)


def stills():
    shots = {"preview": (clip, 11.8), "pieces": (_pieces, 9), "icons": (_icons, 9),
             "props": (_props, 9), "journey": (_journey, 9), "hatch": (_hatch, 9), "chat": (_chat, 5),
             "flows": (_flows, 5), "network": (_network, 4.5),
             "attention": (_attention, 9), "tables": (_tables, 9), "desk": (_desk, 9),
             "question": (INTRO, 1.8), "intro": (INTRO, 4.4), "outro": (OUTRO, 6)}
    made = {name: still(scene, t) for name, (scene, t) in shots.items()}
    thumb = Thumbnail([("What is", WHITE), ("this?", RED)], _thumbnail_art, "Episode 1")
    made["thumbnail"] = thumb.image(1)
    # Paper grain makes PNG files large: 1280 pixels wide and 128 colours are enough to look at.
    return {name: image.resize((1280, 720)).quantize(128) for name, image in made.items()}
