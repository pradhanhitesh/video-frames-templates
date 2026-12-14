"""What `frames sequence` renders: signing in with a session cookie."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import Actor, Message, Note, Sequence

LOGIN = Sequence(
    [Actor("app", "Browser", icon="browser"), Actor("api", "API", icon="server"),
     Actor("store", "Sessions", icon="key"), Actor("db", "Users", icon="database")],
    [Message("app", "api", "POST /login"),
     Message("api", "db", "Find user by email"),
     Message("db", "api", "User + password hash", reply=True),
     Note("api", "Verify password"),
     Message("api", "store", "Create session"),
     Message("api", "app", "200 OK + cookie", reply=True, color="green"),
     Message("app", "api", "GET /orders + cookie"),
     Message("api", "store", "Is it still valid?")],
)
SECONDS = 11.0


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    LOGIN.draw(img, t, at=0.2, pace=1.1)
    return img


def stills():
    return {"preview": frame(8.5).convert("RGB")}
