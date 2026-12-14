"""What `frames argocd` renders: a new commit rolls out."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import App, Resource

OLD, NEW = "ReplicaSet/web-7d4", "ReplicaSet/web-9f2"
SHOP = App("shop", [
    Resource("Ingress", "shop"),
    Resource("Service", "web"),
    Resource("ConfigMap", "web-config"),
    Resource("Deployment", "web"),
    Resource("ReplicaSet", "web-7d4", parent="Deployment/web"),
    Resource("Pod", "web-7d4-x2k", parent=OLD),
    Resource("Pod", "web-7d4-p8s", parent=OLD),
    Resource("ReplicaSet", "web-9f2", parent="Deployment/web"),
    Resource("Pod", "web-9f2-c4d", parent=NEW),
    Resource("Pod", "web-9f2-m7q", parent=NEW),
], source="shop-config / apps / web", revision="a1b2c3d")
SECONDS = 11.0


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    SHOP.draw(img, t, revision=[(2.2, "e4f5a6b")],
              sync={"Deployment/web": [(2.2, "OutOfSync"), (4.8, "Synced")]},
              syncing=[(3.8, 5.0)],
              at={NEW: 5.0, "Pod/web-9f2-c4d": 5.4, "Pod/web-9f2-m7q": 7.0,
                  "Pod/web-7d4-x2k": (0.9, 6.8), "Pod/web-7d4-p8s": (1.0, 8.2)},
              health={"Deployment/web": [(4.9, "Progressing"), (8.4, "Healthy")],
                      NEW: [(5.0, "Progressing"), (8.2, "Healthy")],
                      "Pod/web-9f2-c4d": [(5.4, "Progressing"), (6.6, "Healthy")],
                      "Pod/web-9f2-m7q": [(7.0, "Progressing"), (8.1, "Healthy")]})
    return img


def stills():
    return {"preview": frame(6.1).convert("RGB"), "out-of-sync": frame(3.2).convert("RGB")}
