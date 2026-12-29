"""Every piece of the envelope look, its chapter card, title, outro and thumbnail."""
from .bookends import Chapter, Outro, Thumbnail, Title
from .pieces import (BLUE, GREEN, GREY, INK, PINK, RED, WHITE, YELLOW, box, bubble, can, card,
                     clock, cross, envelope, label, letter, lock, mobile, person, sign, slim, stamp, tag,
                     telephone, text)
from .stage import still

SECONDS = 9


def clip(S):
    """One ring says something, and nobody pays."""
    with S.shot(0, 5) as on:
        if on:
            S.ground()
            S.put(person(YELLOW, "cap"), 260, 570, .3, scale=1.2, bob=True)
            S.put(mobile([("missed call", 26, RED)] if S.t > 1.6 else [], lit=1.2 < S.t < 2.1),
                  800, 460, .6, scale=1.35, ring=1.2)
            S.put(person(BLUE, "bun", "glad"), 1340, 570, .9, scale=1.2, bob=True)
            S.rings(800, 175, 1.2, 1.2)
            S.arrow((400, 430), (620, 430), 1.1, free=True)
            S.put(bubble("“She is home.”"), 1300, 330, 2.6)
            S.text("one ring", 800, 100, 60, RED, 1.9)
    with S.shot(5) as on:
        if on:
            S.diagram(800, 480, 760, 430, at=5, inside=6, outside=6.8, says="INSIDE: the message")
            S.label("OUTSIDE: who, where, when", 800, 200, 7.2, size=50)
            S.put(tag("you pay"), 1390, 480, 6.3)
            S.text("free", 210, 480, 72, RED, 7.4)
            S.arrow((290, 480), (380, 480), 7.5, free=True)


def _people(S):
    S.ground(500)
    looks = [(BLUE, "short", "calm"), (YELLOW, "cap", "glad"), (GREEN, "bun", "calm"),
             (INK, "short", "worried"), (PINK, "bun", "glad")]
    for i, (coat, hair, mood) in enumerate(looks):
        S.put(person(coat, hair, mood), 170 + 210 * i, 310)
    S.put(can("milk"), 1240, 385, scale=.95)
    S.put(can("empty", False), 1450, 385, scale=.95)
    S.put(telephone(), 170, 660, scale=.9)
    S.rings(170, 555, 0, .6, INK, hold=0)
    S.put(mobile([("1 missed call", 22, RED), ("Mum", 40, INK), ("18:02", 28, INK)]), 440, 690,
          scale=.95)
    S.put(clock(5, 28), 720, 690)
    S.put(bubble("“Will you accept\nthe call?”", tail=-60), 1080, 640)
    S.put(lock(), 1440, 680)


def _letters(S):
    S.put(envelope(), 230, 180)
    S.put(envelope(mark=True), 610, 180)
    S.put(sign(), 860, 180)
    S.put(stamp(), 1020, 180)
    S.put(letter(190, 260), 1240, 200, rot=-4)
    S.put(letter(190, 260, 4), 1470, 200, rot=3)
    for i in range(5):
        S.put(slim(), 190 + 10 * (i % 2), 820 - 41 * i)
    for i, paper in enumerate((BLUE, YELLOW, WHITE)):
        S.put(slim(310, 64, paper), 500, 800 - 68 * i)
    S.put(card("1", "Richer\nperson pays", YELLOW, None, 300, 330), 850, 650, rot=-2)
    S.put(tag("SOLD, 2015"), 1230, 560)
    S.put(box("cricket"), 1130, 740)
    S.put(box("advert", paper=GREY), 1360, 740)
    S.put(cross(), 1520, 740)
    S.put(label("missed call"), 1230, 850)
    S.put(text("hand lettering", 40), 500, 540)


CHAPTER = Chapter("Wire, 1956", "the name you ask for", "the conversation")
TITLE = Title("The call you were not supposed to answer", "What in the history is this?",
              "your channel")
OUTRO = Outro("One ring says it all.", "What did a missed call mean in your family?",
              channel="your channel")


def _art(S):
    S.put(mobile([("1 missed call", 22, RED), ("Mum", 44, INK)]), 1240, 520, -9, scale=1.7, rot=6)
    S.rings(1290, 130, [], 1.4, hold=-9)


THUMBNAIL = Thumbnail([("Don’t", INK), ("pick up", RED)], _art, "What in the history is this?")


def stills():
    shots = {"preview": (clip, 4), "envelope": (clip, 8.8), "people": (_people, 9),
             "letters": (_letters, 9), "chapter": (CHAPTER, 1.5), "title": (TITLE, 4.4),
             "outro": (OUTRO, 6), "thumbnail": (THUMBNAIL, 9)}
    return {name: still(scene, t).resize((1280, 720)).quantize(128)
            for name, (scene, t) in shots.items()}


def frame(t):
    return still(clip, t)
