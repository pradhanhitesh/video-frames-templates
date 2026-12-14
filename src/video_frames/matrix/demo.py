"""What `frames matrix` renders. The scores are made up for the demo."""
from PIL import Image

from ..shared.themes import BACKDROP
from .template import Convolution, Matrix

KINDS = ["Cat", "Dog", "Bird"]
CONFUSION = Matrix([[88, 10, 2], [14, 81, 5], [3, 4, 93]], KINDS, KINDS,
                   title="Confusion matrix (sample data)", row_title="Actual",
                   col_title="Predicted")
FIELDS = ["Price", "Visits", "Returns", "Rating"]
CORRELATION = Matrix([[1, -0.62, 0.18, 0.31], [-0.62, 1, -0.12, 0.44],
                      [0.18, -0.12, 1, -0.71], [0.31, 0.44, -0.71, 1]], FIELDS, FIELDS,
                     title="Correlation (sample data)", fmt="{:.2f}", diverging=True)
# A vertical edge: dark on the left, bright on the right.
EDGE = Convolution([[0, 0, 0, 9, 9, 9]] * 6, [[-1, 0, 1]] * 3)
SECONDS = 15.0


def frame(t):
    img = Image.new("RGBA", (1920, 1080), BACKDROP)
    if t < 4.5:
        CONFUSION.draw(img, t, at=(0.1, 4.0), highlight={("Dog", "Cat"): 2.2})
    elif t < 8.5:
        CORRELATION.draw(img, t - 4.5, at=(0.1, 3.5), highlight={("Returns", "Rating"): 2.0})
    else:
        EDGE.draw(img, t - 8.5, at=0.1, slide=(1.0, 5.4))
    return img


def stills():
    return {"preview": frame(3.4).convert("RGB"), "correlation": frame(6.2).convert("RGB"),
            "convolution": frame(12.2).convert("RGB")}
