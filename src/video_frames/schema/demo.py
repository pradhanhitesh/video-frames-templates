"""What `frames schema` renders."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import Entity, Relation, Schema

DB = Schema(
    [Entity("users", ["id int pk", "email text", "password_hash text"], pos=(0, 0)),
     Entity("sessions", ["id uuid pk", "user_id int fk", "expires_at timestamp"], pos=(0, 1)),
     Entity("orders", ["id int pk", "user_id int fk", "created_at timestamp"], pos=(1, 0)),
     Entity("order_items", ["order_id int fk", "product_id int fk", "quantity int"], pos=(1, 1)),
     Entity("products", ["id int pk", "name text", "price numeric"], pos=(2, 1))],
    [Relation("sessions.user_id", "users.id"), Relation("orders.user_id", "users.id"),
     Relation("order_items.order_id", "orders.id"),
     Relation("order_items.product_id", "products.id")],
)
JOIN = "orders.user_id>users.id"
SECONDS = 7.0


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    on = (4.0, 6.4)
    DB.draw(img, t, highlight={JOIN: on, "orders.user_id": on, "users.id": on})
    return img


def stills():
    return {"preview": frame(5.5).convert("RGB")}
