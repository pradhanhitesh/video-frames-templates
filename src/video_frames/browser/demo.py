"""What `frames browser` renders: a sign-in and the page behind it."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import Browser, Button, Field, Heading, Items, Page, Stats, Text

SHOP = Browser({
    "login": Page("https://shop.example/login", [
        Heading("Sign in"),
        Text("Use your work account."),
        Field("Email", "ana@shop.example"),
        Field("Password", "correct-horse", secret=True),
        Button("Continue"),
    ]),
    "orders": Page("https://shop.example/orders", [
        Heading("Orders"),
        Stats([("Today", "128"), ("Waiting", "14"), ("Returned", "3")]),
        Items([("#1005  Emeka Obi", "18.25"), ("#1004  Dina Haddad", "75.50"),
               ("#1003  Chen Wei", "32.00"), ("#1001  Ana Silva", "49.90")]),
    ], card=False),
})
SECONDS = 9.0


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    SHOP.draw(img, t, at=0.2, typing={"Email": 1.0, "Password": 2.6},
              click={"Continue": 4.5, "#1004  Dina Haddad": 7.6}, show={"orders": 5.2})
    return img


def stills():
    return {"preview": frame(3.2).convert("RGB"), "dashboard": frame(7.3).convert("RGB")}
