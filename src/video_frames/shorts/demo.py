"""What `frames shorts` renders: puzzles in the 3D look, in the editor look, and in both."""
import math

import skia

from ..cuttingmat.engine import fill, rounded, seg, slide, stroke, text
from .blocks import LAYER, Blocks
from .code import editor, servers, terminal
from .look import AMBER, GREEN, HEAD, WHITE
from .stage import still

SECONDS = 12.0
QUEUES = [6, 2, 7, 5, 8, 3, 7, 4, 6, 5]
ASKED = {3: 5.3, 6: 5.9}            # server: when it is asked
SEND, WAITS = 7.3, 8.6
WAIT = [("Ask one", "18", "s", AMBER), ("Ask two", "3.4", "s", GREEN)]
SOURCE = "Average wait. Simulated: 10 servers, 95% busy, 1 s per request"


def india(c, x, y, w):
    """The flag of India, w wide, with its left end at x and its middle at y."""
    h = w * 2 / 3
    c.save()
    c.clipRRect(rounded(x, y - h / 2, w, h, w / 30), doAntiAlias=True)
    for i, k in enumerate(("#ff9933", "#ffffff", "#138808")):
        c.drawRect(skia.Rect(x, y - h / 2 + h * i / 3, x + w, y - h / 2 + h * (i + 1) / 3 + 1), fill(k))
    c.restore()
    cx, r, blue = x + w / 2, h * .145, "#000080"
    c.drawCircle(cx, y, r, stroke(blue, r * .13))
    for i in range(24):
        a = i * math.tau / 24
        c.drawLine(cx, y, cx + r * math.cos(a), y + r * math.sin(a), stroke(blue, r * .05))


def system_design(S):
    """Ten servers, one request: ask two and take the shorter queue."""
    S.tag("system design")
    S.title("10 servers.", "1 request.", "*Who gets it?*", gone=5)
    S.note("You can't see how busy a server is until you ask. How many do you ask?", 640, gone=5)
    S.title("Ask *two.*", at=5)
    S.note("Pick two at random. Send it to the shorter queue.", 375, at=5.2)
    S.stats(WAIT, 540, at=WAITS)
    S.small(SOURCE, 766, at=WAITS + .5)
    with Blocks.fit(S, 5, 2, 850) as b:
        b.floor(5, 2)
        for i, queue in enumerate(QUEUES):
            column, row, n = i % 5, i // 5, i + 1
            if n not in ASKED:
                b.block(column, row, label="?" if S.t < 5 else "", alpha=1 if S.t < 5 else .35)
                continue
            b.block(column, row, label="?", gone=ASKED[n])
            b.stack(column, row, queue, AMBER, at=ASKED[n] + .3,
                    lit=(GREEN, SEND - .4) if n == 6 else None)
        b.move([(2, 3, .2), (0, 1, 3 * LAYER)], SEND)
    S.timer(2, 3)


def coding(S):
    """A flag is two letters, in the editor and then as blocks."""
    S.tag("coding")
    S.title("I reversed", "India's flag.", "*Which country?*", gone=5)
    S.title("No picture.", "*Two letters.*", at=5)
    end = editor(S, 'flag = "@"\nprint(flag[::-1])', 660, "flag.py", pictures={"@": india},
                 lit=[(2, 5, 99)], at=0)
    if S.t < 5:
        india(S.c, 64, end + 190, 380)
        S.c.drawPath(_arrow(490, end + 190, 90), stroke(WHITE, 7))
        S.c.drawRRect(rounded(626, end + 64, 334, 252, 14), stroke(GREEN, 5, dash=(18, 14)))
        text(S.c, "?", 793, end + 250, 170, HEAD, GREEN, "center")
        return
    with Blocks(S, 190, end + 150, 130, .12) as b:
        b.block(0, 0, AMBER, side="I", at=5.3)
        b.block(1, 0, GREEN, side="N", at=5.5)
    S.c.drawPath(_arrow(470, end + 275, 80), stroke(WHITE, 7, S.shown(6.2)))
    with Blocks(S, 690, end + 150, 130, .12) as b:
        b.block(0, 0, GREEN, side="N", at=6.4)
        b.block(1, 0, AMBER, side="I", at=6.6)


def interview(S):
    """The middle of a linked list: two pointers, one twice as fast."""
    S.tag("interview question")
    S.title("Find the middle.", "One pass.", "*No counting.*", gone=5)
    S.title("Two pointers.", "*One is 2x faster.*", at=5)
    p = slide(seg(S.t, 5.8, 8.2))
    with Blocks.fit(S, 5, 1, 720, gap=.42) as b:
        for i in range(5):
            b.block(i, 0, lit=(GREEN, 8.2) if i == 2 else None, label=str(i + 1) if S.t > 5 else "?")
        b.pin(2 * p, 0, "slow", GREEN, at=5.3)
        b.pin(4 * p, 0, "fast", AMBER, at=5.3, high=1.9)
    S.note("When *fast* reaches the end, *slow* is in the middle.", 1310, at=8.2)


def editor_servers(S):
    """The same answer as system_design, flat."""
    S.tag("system design")
    S.title("Ask two.", "_Take the_", "_shorter queue._")
    end = servers(S, QUEUES, 680, {3: .4, 6: .9}, (6, 1.8))
    end = S.stats(WAIT, end + 30, at=2.4, h=180)
    S.small(SOURCE, end + 16, at=2.8)


def linux(S):
    """A command in the terminal and what it answers."""
    S.tag("linux")
    S.title("A container", "*without Docker.*")
    terminal(S, [("# unshare --pid --fork \\", 0), ("  --mount-proc --root=box sh", 0, WHITE),
                 ("# ps", .6), ("PID  COMMAND", 1), ("  1  sh", 1.1, GREEN), ("  2  ps", 1.2)],
             520, "plain Linux", at=0)


def _arrow(x, y, w):
    p = skia.Path()
    p.moveTo(x, y)
    p.lineTo(x + w, y)
    p.moveTo(x + w - 26, y - 24)
    p.lineTo(x + w, y)
    p.lineTo(x + w - 26, y + 24)
    return p


def stills():
    shots = {"preview": (system_design, 3), "answer": (system_design, 11), "coding": (coding, 3),
             "coding-answer": (coding, 8), "interview": (interview, 3),
             "interview-answer": (interview, 9.5), "servers": (editor_servers, 5), "terminal": (linux, 3)}
    return {name: still(scene, t).resize((540, 960)) for name, (scene, t) in shots.items()}


def frame(t):
    return still(system_design, t)
