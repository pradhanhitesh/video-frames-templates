"""What `frames terminal` renders."""
from PIL import Image

from ..shared.themes import BACKDROP
from ..shared.timing import ease
from .template import Cmd, Out, Terminal


def node(name, role, ready=True):
    state = ("Ready     ", "green") if ready else ("NotReady  ", "red")
    return Out(f"{name:<12}", state, (f"{role:<16}", "dim"), "v1.34.2")


SCRIPT = [
    Cmd("kubectl get nodes", at=0.7),
    Out((f"{'NAME':<12}{'STATUS':<10}{'ROLES':<16}VERSION", "dim")),
    node("control-1", "control-plane"),
    node("worker-1", "worker"),
    node("worker-2", "worker"),
    node("worker-3", "worker", ready=False),
    Cmd("ssh worker-3 \"sudo systemctl restart kubelet\""),
    Cmd("kubectl wait --for=condition=Ready node/worker-3"),
    Out("node/worker-3 condition met"),
    Cmd("curl -I https://registry.internal/v2/"),
    Out(("HTTP/2 200", "green")),
    Out(("content-type: ", "dim"), "application/json"),
    Cmd(""),
]
TERM = Terminal(title="ops@control-1: ~", status=("cluster", "4 nodes"))
END = TERM.duration(SCRIPT)
SECONDS = END + 2.5


def frame(t):
    img = Image.new("RGBA", TERM.size, BACKDROP)
    TERM.draw(img, t, SCRIPT, alpha=ease(t / 0.6))
    return img


def stills():
    return {
        "preview": frame(END).convert("RGB"),
        "frame-1080p": Terminal().chrome(),
        "frame-4k": Terminal(scale=2).chrome(),
    }
