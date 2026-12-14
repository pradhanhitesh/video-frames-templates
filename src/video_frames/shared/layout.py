"""Placing boxes and checking cue names. Boxes are (x, y, w, h)."""


def overlap(p, q, margin=0):
    return (p[0] < q[0] + q[2] + margin and q[0] < p[0] + p[2] + margin
            and p[1] < q[1] + q[3] + margin and q[1] < p[1] + p[3] + margin)


def spread(index, last, start, length, item):
    """Left edge of an item when items 0..last fill a length from edge to edge."""
    return start + (length - item) / 2 if not last else start + index * (length - item) / last


def known(cues, names, what):
    """The cues as a dict. Raises if one of them names something that isn't there."""
    cues, names = dict(cues or {}), list(names)
    unknown = [k for k in cues if k not in names]
    if unknown:
        raise ValueError(f"no {what} named {', '.join(map(str, unknown))}. "
                         f"Available: {', '.join(map(str, names))}")
    return cues
