"""Progress helpers for animation.

A cue says when something happens, in seconds:
    None       never
    2.0        from 2.0 s on
    (2.0, 5.0) from 2.0 s until 5.0 s
    [(2, 3), (5, 6)] several times; for highlight and dim
"""

FADE = 0.5      # seconds
RISE = 26       # pixels an element slides up while it fades in


def clamp(x):
    return max(0.0, min(1.0, x))


def ease(x):
    """Ease-out cubic: arrives quickly, settles softly."""
    return 1 - (1 - clamp(x)) ** 3


def start(cue):
    return cue[0] if isinstance(cue, tuple) else cue


def during(t, cue, fade=FADE):
    """How far a cue is in effect at time t, from 0 to 1."""
    if cue is None:
        return 0.0
    if isinstance(cue, list):
        return max((during(t, c, fade) for c in cue), default=0.0)
    p = ease((t - start(cue)) / fade)
    if isinstance(cue, tuple):
        p = min(p, 1 - ease((t - cue[1]) / fade))
    return p


def rise(t, cue, fade=FADE):
    """Vertical offset of an element that slides into place as it appears."""
    return 0.0 if cue is None else RISE * (1 - ease((t - start(cue)) / fade))
