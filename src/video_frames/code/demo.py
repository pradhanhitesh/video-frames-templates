"""What `frames code` renders."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import Code

API = Code('''
from fastapi import Depends, FastAPI
from sqlalchemy.orm import Session

app = FastAPI()

@app.get("/orders")
def list_orders(db: Session = Depends(get_db)):
    # One row per order, newest first
    query = db.query(Order).order_by(Order.created_at.desc())
    return query.all()
''', title="api/orders.py", changes={10: "    return query.limit(50).all()"})
END = 0.6 + API.seconds(60)
SECONDS = END + 7


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    API.draw(img, t, at=0.1, typing=0.6, cps=60,
             highlight={(8, 10): (END + 0.6, END + 6)}, change={10: END + 2})
    return img


def stills():
    return {"preview": frame(END + 4).convert("RGB")}
