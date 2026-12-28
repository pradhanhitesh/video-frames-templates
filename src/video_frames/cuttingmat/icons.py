"""Icons cut from one colour, drawn in a 100x100 square around 0,0: icon(canvas, colour)."""
import skia

from .engine import circle, fill, poly, rounded, stroke

PAPER = "#f8f6f1"


def chart(c, k):
    for i, h in enumerate((34, 56, 82)):
        c.drawRect(skia.Rect(-40 + i * 30, 44 - h, -20 + i * 30, 44), fill(k))


def data(c, k):
    for y in (-34, -4, 26):
        c.drawOval(skia.Rect(-38, y - 14, 38, y + 14), fill(k))
        c.drawRect(skia.Rect(-38, y, 38, y + 12), fill(k))
        c.drawOval(skia.Rect(-38, y - 2, 38, y + 26), fill(k))
        c.drawArc(skia.Rect(-38, y - 14, 38, y + 14), 0, 180, False, stroke(PAPER, 4, .9))


def net(c, k):
    corners = [(-34, -28), (-34, 28), (34, -28), (34, 28)]
    for x, y in corners:
        c.drawLine(0, 0, x, y, stroke(k, 8))
    for x, y in [*corners, (0, 0)]:
        c.drawCircle(x, y, 15, fill(k))


def search(c, k):
    c.drawCircle(-8, -8, 27, stroke(k, 13))
    c.drawLine(14, 14, 38, 38, stroke(k, 16))


def computer(c, k):
    c.drawRect(skia.Rect(-44, -38, 44, 22), fill(k))
    c.drawRect(skia.Rect(-35, -30, 35, 13), fill("#cfe8f4"))
    c.drawRect(skia.Rect(-10, 22, 10, 36), fill(k))
    c.drawRect(skia.Rect(-28, 34, 28, 43), fill(k))


def check(c, k):
    c.drawPath(poly([(-34, 2), (-10, 28), (36, -28)], False), stroke(k, 18))


def cross(c, k):
    c.drawLine(-28, -28, 28, 28, stroke(k, 18))
    c.drawLine(28, -28, -28, 28, stroke(k, 18))


def loop(c, k):
    c.drawArc(skia.Rect(-32, -32, 32, 32), -60, 285, False, stroke(k, 12))
    c.drawPath(poly([(16, -52), (16, -8), (-20, -30)]), fill(k))


def sheet(c, k):
    c.drawRect(skia.Rect(-38, -38, 38, 38), stroke(k, 7))
    for v in (-13, 13):
        c.drawLine(-38, v, 38, v, stroke(k, 5))
        c.drawLine(v, -38, v, 38, stroke(k, 5))


def wave(c, k):
    for i, h in enumerate((16, 38, 60, 30, 76, 44, 22)):
        c.drawLine(-42 + i * 14, -h / 2, -42 + i * 14, h / 2, stroke(k, 8))


def film(c, k):
    c.drawRect(skia.Rect(-44, -34, 44, 34), fill(k))
    for x in (-36, -16, 4, 24):
        for y in (-29, 19):
            c.drawRect(skia.Rect(x, y, x + 12, y + 10), fill(PAPER))
    c.drawPath(poly([(-10, -12), (14, 0), (-10, 12)]), fill(PAPER))


def photo(c, k):
    c.drawRect(skia.Rect(-44, -34, 44, 34), fill(k))
    c.drawCircle(-20, -12, 9, fill(PAPER))
    c.drawPath(poly([(-36, 26), (-10, -2), (4, 12), (18, -8), (38, 26)]), fill(PAPER))


def gear(c, k):
    for i in range(8):
        c.save()
        c.rotate(i * 45)
        c.drawRect(skia.Rect(-9, -44, 9, -20), fill(k))
        c.restore()
    c.drawCircle(0, 0, 24, stroke(k, 16))


def tag(c, k):
    c.drawPath(poly([(-44, 0), (-18, -28), (44, -28), (44, 28), (-18, 28)]), fill(k))
    c.drawCircle(-18, 0, 7, fill(PAPER))


def page(c, k):
    c.drawPath(poly([(-32, -44), (14, -44), (32, -24), (32, 44), (-32, 44)]), fill(k))
    for y in (-12, 6, 24):
        c.drawLine(-16, y, 16, y, stroke(PAPER, 6))


def book(c, k):
    for s in (-1, 1):
        c.drawPath(poly([(0, -26), (s * 44, -36), (s * 44, 28), (0, 38)]), fill(k))
        for y in (-12, 4, 20):
            c.drawLine(s * 11, y - 1, s * 34, y - 6, stroke(PAPER, 5))
    c.drawLine(0, -26, 0, 38, stroke(PAPER, 4))


def note(c, k):
    c.drawRect(skia.Rect(-32, -42, 36, 42), fill(k))
    for y in (-28, -10, 8, 26):
        c.drawCircle(-32, y, 7, fill(PAPER))
        c.drawLine(-10, y, 24, y, stroke(PAPER, 5))


def phone(c, k):
    c.save()
    c.rotate(-40)
    c.drawArc(skia.Rect(-38, -26, 38, 58), 180, 180, False, stroke(k, 17))
    for x in (-38, 38):
        c.drawRRect(rounded(x - 16, 8, 32, 26, 7), fill(k))
    c.restore()


def lock(c, k):
    c.drawArc(skia.Rect(-22, -44, 22, 12), 180, 180, False, stroke(k, 11))
    c.drawRect(skia.Rect(-34, -10, 34, 42), fill(k))
    c.drawCircle(0, 14, 8, fill(PAPER))


def person(c, k):
    c.drawCircle(0, -22, 20, fill(k))
    c.drawPath(poly([(-38, 44), (-30, 10), (30, 10), (38, 44)]), fill(k))


def mail(c, k):
    c.drawRect(skia.Rect(-46, -32, 46, 32), fill(k))
    c.drawPath(poly([(-42, -28), (0, 8), (42, -28)], False), stroke(PAPER, 7))


def clock(c, k):
    c.drawCircle(0, 0, 38, stroke(k, 11))
    c.drawPath(poly([(0, -22), (0, 2), (18, 12)], False), stroke(k, 9))


def coin(c, k):
    c.drawCircle(0, 0, 42, fill(k))
    c.drawCircle(0, 0, 30, stroke(PAPER, 5))
    c.drawRect(skia.Rect(-5, -16, 5, 16), fill(PAPER))


def question(c, k):
    c.drawArc(skia.Rect(-22, -44, 22, 0), 180, 250, False, stroke(k, 14))
    c.drawLine(2, 0, 0, 14, stroke(k, 14))
    c.drawCircle(0, 36, 9, fill(k))


def cloud(c, k):
    for x, y, r in ((-22, -6, 20), (4, -18, 26), (28, -4, 17)):
        c.drawCircle(x, y, r, fill(k))
    c.drawRect(skia.Rect(-24, -8, 30, 14), fill(k))
    for x in (-18, 4, 26):
        c.drawLine(x, 26, x - 7, 42, stroke(k, 7))


def scan(c, k):
    c.drawPath(poly(circle(40, 8)), fill(k))
    for x, y, w, h in ((-7, -26, 14, 52), (-26, -7, 52, 14)):
        c.drawRect(skia.Rect.MakeXYWH(x, y, w, h), fill(PAPER))


def bubble(c, k):
    c.drawRRect(rounded(-44, -36, 88, 58, 14), fill(k))
    c.drawPath(poly([(-24, 16), (-24, 44), (4, 18)]), fill(k))
    for x in (-20, 0, 20):
        c.drawCircle(x, -7, 6, fill(PAPER))


ICONS = {f.__name__: f for f in (
    bubble, book, chart, check, clock, cloud, coin, computer, cross, data, film, gear, lock, loop,
    mail, net, note, page, person, phone, photo, question, scan, search, sheet, tag, wave)}
