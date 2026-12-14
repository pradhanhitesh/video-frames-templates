"""The GitOps loop: Argo CD compares Git with the cluster and syncs the difference.

    from video_frames.gitops import GitOps

    LOOP = GitOps({"image": "web:1.4", "replicas": 3})

    def scene(fr, t, S, T):
        LOOP.draw(fr.img, t,
                  commits=[(0.2 * S, "Release 1.5", {"image": "web:1.5"})],
                  drift=[(0.6 * S, "kubectl scale", {"replicas": 1})])

Commits change Git, drift changes the cluster behind Git's back. Argo CD then
shows OutOfSync and syncs by itself (auto-sync with self-heal). Pass sync=[times]
to start each sync yourself, or sync=[] for an app that stays out of sync.
"""
from hashlib import sha1

from ..shared.draw import check_inside, text_width
from ..shared.layout import known
from ..shared.pen import Pen
from ..shared.themes import load, mix
from ..shared.timing import during, ease, rise

DETECT = 0.9        # seconds until Argo CD notices a change
WAIT = 1.1          # from noticing to an automatic sync
APPLY = 1.1         # from the start of a sync to the change in the cluster
SYNC = 1.4          # length of a sync
KEEP = 1.6          # seconds a changed value stays bright
SIDE_HEAD, ROW, LOG = 104, 62, 46
SHOWN = 3           # entries kept in each log
R = 88


class GitOps:
    """
    state: {setting: value}, the same in Git and in the cluster at the start.
    git, cluster: names shown on the two panels.
    """

    def __init__(self, state, git="shop-config", cluster="production",
                 box=(120, 170, 1680, 740), theme="paper", size=(1920, 1080), scale=1):
        self.state, self.git, self.cluster = dict(state), git, cluster
        self.box, self.scale, self.colors = box, scale, load(theme)
        check_inside("gitops", box, size)
        self.side = 540
        self.need = SIDE_HEAD + ROW * len(self.state) + 64 + LOG * SHOWN + 16
        if self.need > box[3] or box[2] < 2 * self.side + 420:
            raise ValueError(f"gitops needs {2 * self.side + 420} x {self.need}px, "
                             f"the box has {box[2]} x {box[3]}px")

    def _events(self, commits, drift, sync):
        """Everything that happens, in order: (time, kind, text, changes)."""
        events = []
        for kind, items in (("commit", commits), ("drift", drift)):
            for when, text, changes in items:
                known(changes, self.state, "setting")
                for value in changes.values():
                    if text_width(str(value), 26, "mono") > self.side / 2 - 20:
                        raise ValueError(f"gitops: {value!r} is too long to show")
                if text_width(text, 22) > self.side - 170:
                    raise ValueError(f"gitops: {text!r} is too long for the log")
                events.append((when, kind, text, changes))
        if sync is None:
            sync = [e[0] + DETECT + WAIT for e in events]
        events += [(when, "sync", "", {}) for when in sync]
        return sorted(events, key=lambda e: e[0])

    def _at(self, events, t):
        """Git and cluster at time t, with the time each setting last changed."""
        git, live = dict(self.state), dict(self.state)
        git_since, live_since, pending = {}, {}, []
        steps = []
        for when, kind, _, changes in events:
            if kind == "sync":
                steps += [(when, "read", None), (when + APPLY, "apply", None)]
            else:
                steps.append((when, kind, changes))
        for when, kind, changes in sorted(steps, key=lambda s: s[0]):
            if when > t:
                break
            if kind == "commit":
                git.update(changes)
                git_since.update({k: when for k in changes})
            elif kind == "drift":
                live.update(changes)
                live_since.update({k: when for k in changes})
            elif kind == "read":
                pending.append(dict(git))
            else:
                target = pending.pop(0)
                live_since.update({k: when for k in target if live[k] != target[k]})
                live.update(target)
        return git, live, git_since, live_since

    def status(self, t, commits=(), drift=(), sync=None):
        """Synced, OutOfSync or Syncing at time t."""
        return self._status(self._events(commits, drift, sync), t)

    def _status(self, events, t):
        if any(k == "sync" and w <= t < w + SYNC for w, k, *_ in events):
            return "Syncing"
        # Argo CD sees the world as it was a moment ago, unless it just synced.
        synced = max((w + SYNC for w, k, *_ in events if k == "sync" and w + SYNC <= t),
                     default=-1e9)
        git, live, *_ = self._at(events, max(t - DETECT, min(synced, t)))
        return "Synced" if git == live else "OutOfSync"

    def draw(self, img, t, at=0.0, commits=(), drift=(), sync=None, alpha=1.0):
        """Draw the loop at time t onto an RGBA frame, in place.

        commits, drift: [(time, text, {setting: new value}), ...].
        sync: start times of the syncs; None lets Argo CD sync after each change.
        """
        pen = Pen(img, self.scale, during(t, at) * alpha, rise(t, at))
        events = self._events(commits, drift, sync)
        if pen.alpha <= 0:
            return
        c, (x, y, w, h) = self.colors, self.box
        git, live, git_since, live_since = self._at(events, t)
        status = self._status(events, t)
        y += (h - self.need) / 2
        right = x + w - self.side
        self._side(pen, x, y, "git", "Git", self.git, "What should run", git, git_since, t,
                   None, [(e[0], e[2], sha1(e[2].encode()).hexdigest()[:7])
                          for e in events if e[1] == "commit"], "Commits")
        known_diff = {k for k in git if git[k] != live[k]} if status != "Synced" else set()
        self._side(pen, right, y, "hexagon", "Cluster", self.cluster, "What is running", live,
                   live_since, t, known_diff,
                   [(e[0], e[2], None) for e in events if e[1] == "drift"], "Manual changes")

        cx, cy = x + w / 2, y + SIDE_HEAD + ROW * len(self.state) / 2 + 20
        tone = {"Synced": c["green"], "OutOfSync": c["yellow"], "Syncing": c["blue"]}[status]
        grey = mix(c["dim"], c["bg"], 0.35)
        lanes = ((x + self.side + 12, cx - R - 22), (cx + R + 22, right - 12))
        for a, b in lanes:
            pen.line([(a, cy), (b - 18, cy)], 5, grey, dash=(1, 13))
            pen.arrow(b, cy, 1, 0, grey, 18)
        for when, kind, *_ in events:
            # Git to Argo CD after a commit; Argo CD to the cluster during a sync.
            lane, begin, span = ((lanes[0], when, DETECT) if kind == "commit"
                                 else (lanes[1], when + 0.2, APPLY - 0.2))
            p = (t - begin) / span
            if kind != "drift" and 0 <= p <= 1:
                ex = lane[0] + (lane[1] - lane[0]) * p
                pen.circle(ex, cy, 19, c["blue"], 0.22)
                pen.circle(ex, cy, 11, c["blue"])

        pen.text(cx, cy - R - 44, "Argo CD", 32, c["text"], "semibold", "center")
        pen.circle(cx, cy, R, c["bg"])
        if status == "Syncing":
            pen.circle(cx, cy, R, mix(c["bg"], tone, 0.25), line=9)
            turn = t * 260 % 360
            for half in (0, 180):
                pen.arc(cx, cy, R - 4.5, turn + half, turn + half + 110, 9, tone)
            pen.icon("sync", cx, cy, 84, tone)
        else:
            pen.circle(cx, cy, R, tone, line=9)
            pen.icon("check" if status == "Synced" else "up", cx, cy, 88, tone)
        pen.text(cx, cy + R + 46, status, 32, tone, "semibold", "center")

    def _side(self, pen, x, y, icon, title, name, role, state, since, t, differs, log, log_title):
        c, w = self.colors, self.side
        pen.panel(x, y, w, self.need, c["bg"], c["border"])
        pen.icon(icon, x + 52, y + 50, 48, c["blue"])
        pen.text(x + 92, y + 36, title, 30, c["text"], "semibold")
        pen.text(x + 92, y + 70, role, 22, c["dim"])
        pen.text(x + w - 28, y + 36, name, 22, c["dim"], "mono", "right")
        for i, (key, value) in enumerate(state.items()):
            ry = y + SIDE_HEAD + ROW * i
            back = c["bg"]
            changed = since.get(key)
            if changed is not None:
                fresh = during(t, changed, 0.2) * (1 - during(t, changed + KEEP))
                back = mix(back, c["blue" if differs is None else "green"], 0.16 * fresh)
            if differs and key in differs:
                back = mix(c["bg"], c["yellow"], 0.2)
            pen.rect(x + 2, ry, w - 4, ROW, back)
            pen.rect(x + 2, ry, w - 4, 1.5, mix(c["bg"], c["border"], 0.7))
            pen.text(x + 28, ry + ROW / 2, key, 26, c["dim"], "mono")
            pen.text(x + w - 28, ry + ROW / 2, str(value), 26, c["text"], "mono-bold", "right",
                     ease((t - changed) / 0.3) if changed is not None else 1.0)
        ly = y + SIDE_HEAD + ROW * len(state)
        pen.rect(x + 2, ly, w - 4, 1.5, mix(c["bg"], c["border"], 0.7))
        pen.text(x + 28, ly + 36, log_title, 22, c["dim"], "semibold")
        past = [entry for entry in log if entry[0] <= t][-SHOWN:]
        if not past:
            pen.text(x + 28, ly + 64 + LOG / 2, "None yet", 22, mix(c["dim"], c["bg"], 0.3))
        for i, (when, text, tag) in enumerate(reversed(past)):
            row = pen.faded(during(t, when, 0.3))
            ey = ly + 64 + LOG * (i + 0.5)
            if tag:
                row.text(x + 28, ey, tag, 22, c["blue"], "mono")
                row.text(x + 138, ey, text, 22, c["text"])
            else:
                row.circle(x + 35, ey, 6, c["yellow"])
                row.text(x + 54, ey, text, 22, c["text"])
