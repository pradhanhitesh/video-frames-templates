"""What `frames table` renders: a small table being cleaned."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import Table

RAW = Table(
    ["order_id", "customer", "country", "amount"],
    [[1001, "Ana Silva", "PT", 49.9],
     [1002, "Bo Larsen", "denmark", 120.0],
     [1002, "Bo Larsen", "denmark", 120.0],
     [1003, "Chen Wei", "SG", None],
     [1004, "Dina Haddad", "JO", 75.5],
     [1005, "Emeka Obi", "NG", 18.25]],
    title="raw_orders", box=(260, 270, 1400),
    changes={(2, "country"): "DK", (4, "amount"): 0.0})
SECONDS = 10.0


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    RAW.draw(img, t, at=0.2, flag={3: 1.8, (2, "country"): (3.8, 5.0), (4, "amount"): (5.6, 6.8)},
             remove={3: 2.9}, change={(2, "country"): 4.8, (4, "amount"): 6.6},
             highlight={"amount": 8.4})
    return img


def stills():
    return {"preview": frame(5.9).convert("RGB")}
