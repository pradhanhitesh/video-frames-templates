"""What `frames gitops` renders: a release, then a manual change that is undone."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import GitOps

LOOP = GitOps({"image": "web:1.4", "replicas": 3, "memory": "512Mi"})
COMMITS = [(1.5, "Release 1.5", {"image": "web:1.5"})]
DRIFT = [(6.8, "kubectl scale --replicas=1", {"replicas": 1})]
SECONDS = 12.0


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    LOOP.draw(img, t, at=0.1, commits=COMMITS, drift=DRIFT)
    return img


def stills():
    return {"preview": frame(3.0).convert("RGB"), "syncing": frame(4.2).convert("RGB"),
            "drift": frame(8.3).convert("RGB")}
