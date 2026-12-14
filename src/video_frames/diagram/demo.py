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
# Argo Events: what happens outside starts a workflow.
EVENTS = Diagram(
    nodes=[
        Node("push", "Git push", "webhook", icon="git", pos=(0, 0)),
        Node("upload", "New file", "bucket", icon="bucket", pos=(0, 1)),
        Node("cron", "Every night", "calendar", icon="calendar", pos=(0, 2)),
        Node("source", "EventSource", "listens", icon="bolt", pos=(1, 1)),
        Node("bus", "EventBus", "delivers", icon="queue", pos=(2, 1)),
        Node("sensor", "Sensor", "decides", icon="gear", pos=(3, 1)),
        Node("run", "Workflow", "starts", icon="model", pos=(3, 2), accent="green"),
    ],
    links=[Link("push", "source"), Link("upload", "source"), Link("cron", "source"),
           Link("source", "bus"), Link("bus", "sensor"), Link("sensor", "run")],
    box=(100, 210, 1720, 660),
)


def _chain(begin, *names):
    """Send times for one event that passes through several links."""
    sends = {}
    for a, b in zip(names, names[1:]):
        sends[f"{a}>{b}"] = begin
        begin += EVENTS.travel(f"{a}>{b}") + 0.15
    return sends, begin


TRIPS = [_chain(when, who, "source", "bus", "sensor", "run")
         for when, who in ((2.6, "upload"), (4.0, "push"), (5.4, "cron"))]
SEND = {}
for trip, _ in TRIPS:
    for link, when in trip.items():
        SEND.setdefault(link, []).append(when)
RUNS = [(arrive, arrive + 0.8) for _, arrive in TRIPS]
AT = {"ingress": 0.9, "registry": 1.1, "hub": 3.6}
FIRST = 7.5
SECOND = 11.5
SECONDS = FIRST + SECOND + 10.0


def frame(t):
    img = Image.new("RGBA", SIZE, BACKDROP)
    if t >= FIRST + SECOND:
        EVENTS.draw(img, t - FIRST - SECOND, send=SEND, highlight={"run": RUNS})
        return img
    if t >= FIRST:
        t -= FIRST
        FLOW.draw(img, t, status=STATUS, alpha=1 - during(t, SECOND - 0.5))
        return img
    MAP.draw(img, t, alpha=1 - during(t, 7.0), at=AT, highlight={"registry": (3.0, 6.8)},
             dim={"hub": 5.6, "worker-3>hub": 5.6})
    return img


def stills():
    return {"preview": frame(5.4).convert("RGB"),
            "workflow": frame(FIRST + 5.0).convert("RGB"),
            "events": frame(FIRST + SECOND + SEND["source>bus"][1] + 0.2).convert("RGB")}
