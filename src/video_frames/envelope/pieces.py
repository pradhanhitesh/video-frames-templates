"""What the envelope look is drawn with: people, telephones, letters, words.

Each function returns a Piece, which is drawn around its own origin. Red has one meaning in
this look: it is the part of a message that travels for free. Do not use it for anything else.
"""
import math
from dataclasses import dataclass
from typing import Callable

from .ink import (BLUE, GREEN, GREY, INK, PAGE, PINK, RED, SKIN, WHITE, YELLOW,  # noqa: F401
                  broken, circle, fitted, rect, shape, wide, words)


@dataclass
class Piece:
    """draw(canvas) paints it around 0, 0. size: width and height, for writing it in."""
    draw: Callable
    size: tuple = (0, 0)


# -- words -----------------------------------------------------------------

def text(s, size=44, ink=INK, room=1500):
    """Hand lettering around 0, 0. Breaks into lines that are at most `room` wide."""
    rows, step = broken(s, size, room), size * 1.22
    fitted(max(rows, key=len), size, room)

    def draw(c):
        for i, row in enumerate(rows):
            words(c, row, 0, size * .34 + (i - (len(rows) - 1) / 2) * step, size, ink)
    return Piece(draw, (max(wide(r, size) for r in rows) + 12, len(rows) * step + 12))


def label(s, paper=RED, ink=WHITE, size=44):
    """A word on a strip of colour."""
    w, h = wide(s, size) + size, size * 1.45

    def draw(c):
        rect(c, -w / 2, -h / 2, w, h, paper, 6, None)
        words(c, s, 0, size * .34, size, ink)
    return Piece(draw, (w, h))


def bubble(s, size=44, w=None, tail=0, side=1):
    """Speech. The tail hangs below, at `tail` from the middle."""
    rows = s.split("\n")
    w = w or max(wide(r, size) for r in rows) + size * 1.4
    h = len(rows) * size * 1.25 + size * 1.1

    def draw(c):
        rect(c, -w / 2, -h / 2, w, h, WHITE, 24)
        y = h / 2 - 4
        shape(c, f"M{tail - 20} {y} L{tail + 4 * side} {y + 46} L{tail + 26} {y}", WHITE)
        for i, row in enumerate(rows):
            words(c, row, 0, size * .34 + (i - (len(rows) - 1) / 2) * size * 1.25, size)
    return Piece(draw, (w, h + 90))


# -- people ----------------------------------------------------------------

def person(coat=BLUE, hair="short", mood="calm", look=0):
    """Head and shoulders, the origin at the neck.

    hair: "short", "bun" or "cap". mood: "calm", "glad" or "worried". look: -1 left, 1 right.
    """
    tops = {"short": "M-48 -34 Q-44 -80 0 -78 Q44 -80 48 -34 Q20 -56 -48 -34 Z",
            "bun": "M-48 -35 Q-45 -85 0 -80 Q45 -85 48 -35 Q0 -62 -48 -35 Z",
            "cap": "M-52 -42 Q-40 -88 0 -86 Q40 -88 50 -42 L82 -38 Z"}
    mouths = {"calm": "M-13 -4 Q0 6 13 -4", "glad": "M-18 -8 Q0 16 18 -8",
              "worried": "M-14 4 Q0 -10 14 4"}

    def draw(c):
        shape(c, "M-75 190 Q-80 40 0 30 Q80 40 75 190 Z", coat)
        circle(c, 0, -28, 48, SKIN)
        if hair == "bun":
            circle(c, 0, -92, 18, INK, None)
        shape(c, tops[hair], INK)
        for x in (-16, 16):
            circle(c, x + 7 * look, -24, 5, INK, None)
        shape(c, mouths[mood], None, w=5)
        if mood == "worried":
            shape(c, "M-26 -44 L-8 -38 M26 -44 L8 -38", None, w=5)
    return Piece(draw, (160, 310))


# -- telephones --------------------------------------------------------------

def mobile(lines=(), lit=False):
    """A phone with keys. lines: [(text, size, colour), ...] on its screen, three at most."""
    def draw(c):
        rect(c, -95, -190, 190, 380, WHITE, 26)
        rect(c, -75, -160, 150, 150, YELLOW if lit else PAGE, 8)
        for row in range(3):
            for col in range(3):
                rect(c, -70 + col * 50, 20 + row * 50, 38, 34, GREY, 8, INK, 4)
        y = -85 - 21 * (len(lines) - 1)
        for s, size, ink in lines:
            words(c, s, 0, y + size * .34, fitted(s, size, 142, 16), ink)
            y += 42
    return Piece(draw, (200, 390))


def telephone():
    """An old desk telephone."""
    def draw(c):
        shape(c, "M-110 70 Q-100 -30 -50 -40 L50 -40 Q100 -30 110 70 Z", INK)
        circle(c, 0, 18, 36, WHITE, INK, 5)
        circle(c, 0, 18, 11, INK, None)
        shape(c, "M-125 -50 Q-125 -95 -80 -90 Q0 -110 80 -90 Q125 -95 125 -50 L80 -50 "
                 "Q75 -70 0 -70 Q-75 -70 -80 -50 Z", INK)
    return Piece(draw, (250, 180))


# -- letters -----------------------------------------------------------------

def envelope(w=330, h=205, mark=False):
    """A sealed letter. mark: the secret sign on the cover, in red."""
    def draw(c):
        rect(c, -w / 2, -h / 2, w, h, WHITE, 6)
        shape(c, f"M{-w / 2} {-h / 2} L0 {h * .05} L{w / 2} {-h / 2}", None)
        if mark:
            sign().draw(c)
    return Piece(draw, (w, h))


def sign(r=17):
    """The secret mark: a red dot in a ring."""
    def draw(c):
        circle(c, 0, 0, r, RED, None)
        circle(c, 0, 0, r * 2.1, None, RED, 7)
    return Piece(draw, (r * 5, r * 5))


def letter(w=400, h=460, rows=0):
    """An open sheet with two folds. rows: lines of writing; 0 is a blank sheet."""
    def draw(c):
        rect(c, -w / 2, -h / 2, w, h, WHITE, 4)
        for f in (-h / 6, h / 6):
            shape(c, f"M{-w / 2} {f} H{w / 2}", None, GREY, 3)
        for i in range(rows):
            end = w * (.38 if i % 3 < 2 else .1)
            shape(c, f"M{-w * .38} {-h * .36 + i * 44} H{end}", None, GREY)
    return Piece(draw, (w, h))


def stamp(value="1 penny"):
    def draw(c):
        rect(c, -75, -90, 150, 180, INK, 2)
        circle(c, 0, -14, 42, GREY)
        words(c, value, 0, 72, 32, WHITE)
    return Piece(draw, (150, 180))


def slim(w=220, h=36, paper=WHITE):
    """One letter of a pile, seen from the side."""
    def draw(c):
        rect(c, -w / 2, -h / 2, w, h, paper, 6)
        shape(c, f"M{-w / 2} {-h / 2} L0 {h * .05} L{w / 2} {-h / 2}", None)
    return Piece(draw, (w, h))


# -- other things --------------------------------------------------------------

def can(word="milk", full=True):
    """A milk can."""
    def draw(c):
        shape(c, "M-50 -60 L50 -60 L50 -30 Q75 -10 75 30 L75 120 L-75 120 L-75 30 "
                 "Q-75 -10 -50 -30 Z", GREY)
        if full:
            shape(c, "M-75 5 L75 5 L75 120 L-75 120 Z", WHITE)
        shape(c, "M-50 -60 Q0 -110 50 -60", None)
        words(c, word, 0, 78, 36)
    return Piece(draw, (160, 230))


def clock(hour, minute, r=140):
    """A wall clock. The minute hand is red."""
    a, b = (hour % 12 + minute / 60) * math.tau / 12, minute * math.tau / 60

    def draw(c):
        circle(c, 0, 0, r, WHITE, INK, 9)
        for k in range(12):
            s, q = r * math.sin(k * math.tau / 12), -r * math.cos(k * math.tau / 12)
            near, thick = (.88, 4) if k % 3 else (.82, 8)
            shape(c, f"M{near * s:.2f} {near * q:.2f} L{.92 * s:.2f} {.92 * q:.2f}", None, w=thick)
        shape(c, f"M0 0 L{r * .53 * math.sin(a):.2f} {-r * .53 * math.cos(a):.2f}", None, w=14)
        shape(c, f"M0 0 L{r * .83 * math.sin(b):.2f} {-r * .83 * math.cos(b):.2f}", None, RED, 9)
    return Piece(draw, (2 * r, 2 * r))


def card(number, words_, paper=WHITE, art=None, w=340, h=390):
    """A rule: a number, a small picture and one or two lines. art: Piece."""
    rows = words_.split("\n")

    def draw(c):
        rect(c, -w / 2, -h / 2, w, h, paper, 10)
        words(c, number, -w / 2 + 48, -h / 2 + 70, 60)
        if art:
            art.draw(c)
        for i, row in enumerate(rows):
            words(c, row, 0, h / 2 - 70 + (i - (len(rows) - 2)) * 45 - 45 + 22 * (len(rows) < 2),
                  fitted(row, 40, w - 30))
    return Piece(draw, (w, h))


def tag(s, size=42, paper=YELLOW):
    """A price tag, its hole on the left."""
    w, h = wide(s, size) + 100, 150

    def draw(c):
        shape(c, f"M{-w / 2} -25 L{-w / 2 + 45} {-h / 2} L{w / 2} {-h / 2} L{w / 2} {h / 2} "
                 f"L{-w / 2 + 45} {h / 2} L{-w / 2} 25 Z", paper)
        circle(c, -w / 2 + 28, 0, 8, WHITE, INK, 4)
        words(c, s, 22, size * .34, size)
    return Piece(draw, (w, h))


def box(s, w=195, h=110, paper=WHITE, size=40, ink=INK):
    """A plain box with a word."""
    size = fitted(s, size, w - 24)

    def draw(c):
        rect(c, -w / 2, -h / 2, w, h, paper, 12)
        words(c, s, 0, size * .34, size, ink)
    return Piece(draw, (w, h))


def cross(s=1.0):
    return Piece(lambda c: shape(c, f"M{-40 * s} {-40 * s} L{40 * s} {40 * s} M{40 * s} {-40 * s} "
                                    f"L{-40 * s} {40 * s}", None, INK, 16), (100 * s, 100 * s))


def lock(paper=YELLOW):
    def draw(c):
        shape(c, "M-40 -45 V-80 Q0 -130 40 -80 V-45", None, w=12)
        rect(c, -65, -45, 130, 105, paper, 10)
        circle(c, 0, 0, 11, INK, None)
        shape(c, "M0 0 V26", None, w=9)
    return Piece(draw, (140, 190))


def drawing(draw, w=0, h=0):
    """Anything else: draw(canvas) paints around 0, 0, with the helpers from ink.py."""
    return Piece(draw, (w, h))
