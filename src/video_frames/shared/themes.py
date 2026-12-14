"""Colour themes. Every theme defines the same names, so templates can swap them.

"paper" is the light theme. The dark ones use the hex values of
catppuccin/palette (Mocha) and folke/tokyonight.nvim (Night).
"""

BACKDROP = "#e8e6e1"    # neutral page colour behind a template in its demo

THEMES = {
    "paper": dict(
        bg="#ffffff", bar="#f4f2ee", border="#d3d0c9", text="#1f2329", dim="#5f646d",
        red="#c93a32", green="#2b8a4b", yellow="#a86a08", blue="#2a6bd0",
        magenta="#a23e9b", cyan="#0f7f8c", orange="#c9571c", cursor="#1f2329",
    ),
    "mocha": dict(
        bg="#1e1e2e", bar="#181825", border="#45475a", text="#cdd6f4", dim="#9399b2",
        red="#f38ba8", green="#a6e3a1", yellow="#f9e2af", blue="#89b4fa",
        magenta="#f5c2e7", cyan="#94e2d5", orange="#fab387", cursor="#f5e0dc",
    ),
    "tokyonight": dict(
        bg="#1a1b26", bar="#15161e", border="#414868", text="#c0caf5", dim="#a9b1d6",
        red="#f7768e", green="#9ece6a", yellow="#e0af68", blue="#7aa2f7",
        magenta="#bb9af7", cyan="#7dcfff", orange="#faba4a", cursor="#c0caf5",
    ),
}


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, p):
    """Colour p of the way from a to b, as RGB tuples."""
    return tuple(round(x + (y - x) * p) for x, y in zip(a, b))


def load(name):
    """A theme as {colour name: RGB tuple}."""
    return {k: rgb(v) for k, v in THEMES[name].items()}
