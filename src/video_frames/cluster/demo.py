"""What `frames cluster` renders: a crash, then a node that goes away."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import Cluster, Pod, Worker

K8S = Cluster("production", [
    Worker("worker-1", [Pod("api-1"), Pod("web-1", containers=2), Pod("etl-1")]),
    Worker("worker-2", [Pod("api-2"), Pod("web-2", containers=2)]),
    Worker("worker-3", [Pod("api-3"), Pod("cache-1")]),
], box=(120, 260, 1680, 560))
SECONDS = 11.5


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    K8S.draw(img, t, at={"etl-1": 1.8},
             status={"etl-1": [(1.8, "pending"), (2.6, "running")],
                     "api-2": [(3.6, "failed"), (4.8, "running")]},
             down={"worker-1": 5.8},
             move={"api-1": (7.0, "worker-2"), "web-1": (8.0, "worker-3"),
                   "etl-1": (9.0, "worker-3")})
    return img


def stills():
    return {"preview": frame(4.2).convert("RGB"), "node-down": frame(8.45).convert("RGB")}
