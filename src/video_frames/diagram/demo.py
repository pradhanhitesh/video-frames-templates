"""What `frames diagram` renders."""
from PIL import Image

from ..shared.themes import BACKDROP
from ..shared.timing import during
from .template import Diagram, Link, Node

SIZE = (1920, 1080)
MAP = Diagram(
    nodes=[
        Node("worker-1", "worker-1", "10.20.0.11", icon="server", pos=(0, 0)),
        Node("worker-2", "worker-2", "10.20.0.12", icon="server", pos=(0, 1)),
        Node("worker-3", "worker-3", "10.20.0.13", icon="server", pos=(0, 2)),
        Node("ingress", "Ingress", "10.20.0.50", icon="hexagon", pos=(1, 1)),
        Node("registry", "Registry", "registry.internal", icon="lock", pos=(2, 1),
             accent="green"),
        Node("hub", "Public registry", "docker.io", icon="server", pos=(2, 2), accent="red"),
    ],
    links=[
        Link("worker-1", "ingress"),
        Link("worker-2", "ingress"),
        Link("worker-3", "ingress"),
        Link("ingress", "registry", "TLS", icon="lock", color="green"),
        Link("worker-3", "hub", "Blocked", icon="cross", color="red"),
    ],
)
# A workflow with a parallel stage, one failure and a retry.
FLOW = Diagram(
    nodes=[
        Node("extract", "Extract", "orders API", icon="cloud", pos=(0, 1)),
        Node("clean", "Clean", "fix types", icon="gear", pos=(1, 0)),
        Node("validate", "Validate", "check rows", icon="file", pos=(1, 2)),
        Node("join", "Join", "one table", icon="database", pos=(2, 1)),
        Node("train", "Train", "on 1 GPU", icon="gpu", pos=(3, 1)),
    ],
    links=[Link("extract", "clean"), Link("extract", "validate"), Link("clean", "join"),
           Link("validate", "join"), Link("join", "train")],
    box=(120, 200, 1680, 680),
)


def _run(*moves):
    return [(0.4, "pending"), *moves]


STATUS = {
    "extract": _run((1.8, "running"), (3.0, "succeeded")),
    "clean": _run((3.2, "running"), (4.8, "succeeded")),
    "validate": _run((3.2, "running"), (4.4, "failed"), (5.6, "running"), (6.8, "succeeded")),
    "join": _run((7.0, "running"), (8.0, "succeeded")),
    "train": _run((8.2, "running"), (9.8, "succeeded")),
}
AT = {"ingress": 0.9, "registry": 1.1, "hub": 3.6}
FIRST = 7.5
SECONDS = FIRST + 11.5


def frame(t):
    img = Image.new("RGBA", SIZE, BACKDROP)
    if t >= FIRST:
        FLOW.draw(img, t - FIRST, status=STATUS)
        return img
    MAP.draw(img, t, alpha=1 - during(t, 7.0), at=AT, highlight={"registry": (3.0, 6.8)},
             dim={"hub": 5.6, "worker-3>hub": 5.6})
    return img


def stills():
    return {"preview": frame(5.4).convert("RGB"),
            "workflow": frame(FIRST + 5.0).convert("RGB")}
