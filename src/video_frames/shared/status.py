"""States such as running or failed, drawn as a round badge."""
from .layout import known
from .themes import mix
from .timing import during

# state: (colour name, icon); running has a turning arc instead of an icon
STATES = {"pending": ("dim", "clock"), "running": ("blue", None),
          "succeeded": ("green", "check"), "failed": ("red", "cross"),
          "skipped": ("dim", "minus"), "omitted": ("dim", "minus")}


def check(changes, names, what, states=STATES):
    """Validate {name: [(time, state), ...]} and sort each list by time."""
    changes = known(changes, names, what)
    for name, moves in changes.items():
        for _, state in moves:
            if state not in states:
                raise ValueError(f"{name!r}: unknown state {state!r}. "
                                 f"Available: {', '.join(states)}")
    return {name: sorted(moves) for name, moves in changes.items()}


def state_at(moves, t):
    """The (time, state) in effect at time t, or None before the first one."""
    past = [m for m in moves if m[0] <= t]
    return past[-1] if past else None


def badge(pen, x, y, r, state, t, since, colors, healthy=False):
    """Draw a state. healthy shows running as a green check, as for a pod."""
    color, icon = STATES["succeeded" if healthy and state == "running" else state]
    color, p = colors[color], during(t, since, 0.3)
    quiet = color == colors["dim"]
    pen.circle(x, y, r, mix(colors["bg"], color, 0.0 if quiet or not icon else 1.0), p)
    pen.circle(x, y, r, mix(colors["bg"], color, 0.35) if not icon else color, p, line=r * 0.17)
    if icon:
        pen.icon(icon, x, y, round(r * (1.25 if quiet else 1.2)),
                 color if quiet else colors["bg"], p)
    else:
        turn = t * 300 % 360
        pen.arc(x, y, r * 0.915, turn, turn + 100, r * 0.17, color, p)
