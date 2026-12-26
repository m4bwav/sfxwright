"""A listener that moves: a camera or head track, and sounds that stay where they are in the world. For `sfx.py scene`.

A track is one row per film frame: the listener's place (px py pz), its right-hand axis (rx ry rz) and its forward axis (fx fy fz),
in the units and axes of the program it came from. Right and forward are enough for stereo, and with them no quaternion order,
no up axis and no handedness has to be known. The sources use the same units and axes.

At a camera cut the place jumps within one frame. Between the last frame of a shot and the first of the next nothing is
interpolated: the old shot runs on to its last instant and the new one starts there.
"""
# harvestwright: sqv-listener-track https://github.com/Zambrini/squirrel-view-opus-5-6 tier A 2026-12-25
import bisect
import csv
import io
import json
import math
from pathlib import Path

COLS = ("px", "py", "pz", "rx", "ry", "rz", "fx", "fy", "fz")
KEYS = {"file", "fps", "frames", "metres_per_unit", "cuts", "behind_db"}
HEAD_M = 0.1      # inside this distance a direction means nothing, so the pan goes to the centre
CUT_M, CUT_MPS = 0.25, 10.0   # a jump is a cut only above both; a slower one makes no artefact worth the name
CUT_DEG, CUT_DPS = 20.0, 300.0


def number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e12  # NaN and infinity fail too


def once(pairs):
    """object_pairs_hook for json.loads: a key given twice is an error, where json would keep the last one without a word."""
    d = dict(pairs)
    if len(d) < len(pairs):
        names = [k for k, _ in pairs]
        raise ValueError("the key '%s' is there twice" % next(k for k in names if names.count(k) > 1))
    return d


def read_json(path, what):
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=once)
    except (OSError, ValueError, RecursionError) as e:
        raise ValueError("cannot read %s %s: %s" % (what, path, e))
    if not isinstance(d, dict):
        raise ValueError("%s %s must hold an object" % (what, path))
    return d


def _read_csv(path):
    try:
        rows = [r for r in csv.reader(io.StringIO(Path(path).read_text(encoding="utf-8-sig"))) if any(c.strip() for c in r)]
    except (OSError, ValueError, csv.Error) as e:
        raise ValueError("cannot read the listener track %s: %s" % (path, e))
    head = [c.strip().lower() for c in rows[0]] if rows else []
    if sorted(c for c in head if c != "frame") != sorted(COLS) or head.count("frame") > 1:
        raise ValueError("the listener CSV needs a header with %s, each once, and at most a frame column" % " ".join(COLS))
    out, last = [], None
    for n, r in enumerate(rows[1:], 2):
        try:
            d = {c: float(v) for c, v in zip(head, r)}
        except ValueError:
            raise ValueError("listener CSV, row %d: not a number" % n)
        if len(r) != len(head):
            raise ValueError("listener CSV, row %d: %d values for %d columns" % (n, len(r), len(head)))
        if "frame" in d:
            if last is not None and d["frame"] != last + 1:
                raise ValueError("listener CSV, row %d: frame %g after %g; export every frame once, in order" % (n, d["frame"], last))
            last = d["frame"]
        out.append([d[c] for c in COLS])
    return {"frames": out}


def from_camera(d):
    """polywright's camera.json (`pw.py camplan`, `crowd`, `duel`) as a track: Blender's camera matrices, 16 numbers row by row. In
    those the columns are right, up, backward and place. Anything else comes back as it is."""
    rows = d.get("matrix_world_rows")
    if rows is None:
        frames = d.get("frames")
        if not isinstance(frames, list) or not ("sensor_mm" in d or any(isinstance(f, dict) and "matrix_world" in f for f in frames)):
            return d
        rows = [f.get("matrix_world") if isinstance(f, dict) else None for f in frames]
        nums = [f["frame"] for f in frames if isinstance(f, dict) and number(f.get("frame"))]
        if any(b != a + 1 for a, b in zip(nums, nums[1:])):
            raise ValueError("listener: the camera file must have every frame, in order")
    elif "frames" in d:
        raise ValueError("listener: the camera file has both frames and matrix_world_rows")
    elif isinstance(rows, list) and rows and not isinstance(rows[0], list):
        rows = [rows]                              # a camera that stands still is written once
    for i, m in enumerate(rows if isinstance(rows, list) else [None]):
        if not isinstance(m, list) or len(m) != 16 or not all(number(v) for v in m):
            raise ValueError("listener frame %d: the camera matrix needs 16 numbers" % i)
        if max(abs(a - b) for a, b in zip(m[12:], (0, 0, 0, 1))) > 1e-4:
            raise ValueError("listener frame %d: the camera matrix must be written row by row, its last row 0, 0, 0, 1" % i)
    out = {k: v for k, v in d.items() if k not in ("matrix_world_rows", "size", "sensor_mm", "lens_mm")}
    out["frames"] = [[m[3], m[7], m[11], m[0], m[4], m[8], -m[2], -m[6], -m[10]] for m in rows]
    return out


def load(spec, root):
    """The plan's listener entry (a path, or an object with file or frames) -> Track."""
    spec = {"file": spec} if isinstance(spec, str) else spec
    if not isinstance(spec, dict):
        raise ValueError("listener must be the path of a track or an object")
    spec = dict(spec)
    if "file" in spec:
        name = spec.pop("file")
        if not isinstance(name, str) or not name:
            raise ValueError("listener: file must be a path")
        path = Path(root) / name
        for k, v in (_read_csv(path) if path.suffix.lower() == ".csv" else from_camera(read_json(path, "the listener track"))).items():
            if k in spec and spec[k] != v:
                raise ValueError("listener: the plan and the track file give different values for %s" % k)
            spec[k] = v
        if "file" in spec:
            raise ValueError("listener: a track file cannot name another file")
    if set(spec) - KEYS:
        raise ValueError("listener: unknown %s; have %s" % (", ".join(sorted(set(spec) - KEYS)), ", ".join(sorted(KEYS))))
    return Track(**spec)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _unit(v):
    k = math.sqrt(_dot(v, v))
    return [c / k for c in v] if k > 1e-9 else None


def _mix(a, b, f):
    return [u + (w - u) * f for u, w in zip(a, b)]


class Track:
    def __init__(self, fps=None, frames=None, metres_per_unit=1.0, cuts=None, behind_db=0.0):
        for name, v, lo, hi in (("fps", fps, 0.1, 1000), ("metres_per_unit", metres_per_unit, 1e-6, 1e6), ("behind_db", behind_db, 0, 24)):
            if not number(v) or not lo <= v <= hi:
                raise ValueError("listener: %s must be a number from %g to %g, got %s" % (name, lo, hi, json.dumps(v)))
        if not isinstance(frames, list) or not frames:
            raise ValueError("listener: no frames; give one row of %s per film frame" % " ".join(COLS))
        self.fps, self.scale, self.behind_db = float(fps), float(metres_per_unit), float(behind_db)
        self.pose = []
        for i, r in enumerate(frames):
            if not isinstance(r, list) or len(r) != 9 or not all(number(v) for v in r):
                raise ValueError("listener frame %d: needs the 9 numbers %s" % (i, " ".join(COLS)))
            right, fwd = _unit(r[3:6]), _unit(r[6:9])
            if not right or not fwd:
                raise ValueError("listener frame %d: the right or the forward axis is zero" % i)
            if abs(_dot(right, fwd)) > 0.05:
                raise ValueError("listener frame %d: right and forward are not at a right angle; check which columns were exported" % i)
            self.pose.append(([v * self.scale for v in r[:3]], right, fwd))
        self.n = len(self.pose)
        self.moved, self.turned = [0.0], [0.0]
        for (p, r, f), (p1, r1, f1) in zip(self.pose, self.pose[1:]):
            self.moved.append(math.dist(p, p1))
            up, up1 = ([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]] for a, b in ((r, f), (r1, f1)))
            self.turned.append(math.degrees(math.acos(max(-1.0, min(1.0, (_dot(r, r1) + _dot(f, f1) + _dot(up, up1) - 1) / 2)))))
        self.given = cuts is not None
        if self.given and not (isinstance(cuts, list) and all(isinstance(c, int) and not isinstance(c, bool) and 0 < c < self.n for c in cuts)
                               and len(set(cuts)) == len(cuts)):
            raise ValueError("listener: cuts is a list of rows, each once, from 1 to %d (row 0 is the first frame)" % (self.n - 1))
        self.cuts = sorted(cuts) if self.given else [k for k in range(1, self.n) if self._is_cut(k)]

    def _is_cut(self, k):
        """A jump that the frames beside it do not lead up to. A fast ride or a whip pan has neighbours that move as well."""
        near = [j for j in (k - 1, k + 1) if 0 < j < self.n]
        steps = [[b - a for a, b in zip(self.pose[j - 1][0], self.pose[j][0])] for j in near]
        own = [b - a for a, b in zip(self.pose[k - 1][0], self.pose[k][0])]
        want = [sum(c) / len(steps) for c in zip(*steps)] if steps else [0.0] * 3
        jump = math.dist(own, want)
        beside_a_cut = len(near) == 1 and self.moved[near[0]] >= self.moved[k]  # first or last row: the jump is the neighbour's
        if not beside_a_cut and jump > max(CUT_M, CUT_MPS / self.fps, 3 * (math.dist(*steps) if len(steps) == 2 else 0.0)):
            return True
        return self.turned[k] > max(CUT_DEG, CUT_DPS / self.fps, 4 * max((self.turned[j] for j in near), default=0.0))

    def shot(self, t):
        return bisect.bisect_right(self.cuts, self._row(t))

    def _row(self, t):
        return min(self.n - 1, max(0, math.floor(t * self.fps + 1e-6)))

    def at(self, t):
        """(place, right, forward) at t seconds. A row counts from its own time to the next row's; before a cut and after the last
        row the motion of the shot runs on for that one frame. The track holds still before 0 and after its end."""
        p = min(float(self.n), max(0.0, t * self.fps))
        k = self._row(t)
        f = min(1.0, max(0.0, p - k))
        j = bisect.bisect_right(self.cuts, k)
        first = self.cuts[j - 1] if j else 0
        if k + 1 < self.n and (k + 1) not in self.cuts:
            a, b = self.pose[k], self.pose[k + 1]
        elif k > first:
            a, b, f = self.pose[k - 1], self.pose[k], 1.0 + f
        else:
            return self.pose[k]
        return (_mix(a[0], b[0], f), _unit(_mix(a[1], b[1], f)) or b[1], _unit(_mix(a[2], b[2], f)) or b[2])

    def hear(self, place, t):
        """(side, distance m, gain) of a world point: side is -1 hard left to 1 hard right, gain is the drop behind the head."""
        pos, right, fwd = self.at(t)
        rel = [v * self.scale - q for v, q in zip(place, pos)]
        d = math.sqrt(_dot(rel, rel))
        near = max(d, HEAD_M)
        side, front = max(-1.0, min(1.0, _dot(rel, right) / near)), _dot(rel, fwd) / near
        return side, d, 10 ** (-self.behind_db * (1 - max(-1.0, min(1.0, front))) / 40)

    def bearing(self, place, t):
        """Azimuth in degrees, left positive as in the keys, and distance: for the report."""
        pos, right, fwd = self.at(t)
        rel = [v * self.scale - q for v, q in zip(place, pos)]
        x, y = _dot(rel, right), _dot(rel, fwd)
        return (round(math.degrees(math.atan2(-x, y)), 1) + 0.0 if math.hypot(x, y) > 1e-9 else 0.0), round(math.sqrt(_dot(rel, rel)), 2)

    def report(self, duration):
        """What was read, and what the reader should look at twice."""
        warn, secs = [], self.n / self.fps
        if duration > secs + 0.5 / self.fps:
            warn.append("the listener track ends at %.3g s and the scene at %.3g s; the last pose is held" % (secs, duration))
        kept = [m for k, m in enumerate(self.moved) if k and k not in self.cuts]
        return {"rows": self.n, "fps": self.fps, "seconds": round(secs, 3), "cuts_from": "plan" if self.given else "track",
                "cuts": [{"row": k, "t": round(k / self.fps, 3), "moved_m": round(self.moved[k], 2), "turned_deg": round(self.turned[k], 1)} for k in self.cuts],
                "top_speed_mps": round(max(kept, default=0.0) * self.fps, 2)}, warn


class Path3:
    """A source's place in the world: one point, or [t, x, y, z] keys in scene seconds, straight between them."""

    def __init__(self, name, pos=None, path=None):
        if pos is not None:
            path = [[0.0] + list(pos)] if isinstance(pos, list) else None
        if not isinstance(path, list) or not path or not all(isinstance(k, list) and len(k) == 4 and all(number(v) for v in k) for k in path):
            raise ValueError("%s: pos is [x, y, z] and path is a list of [t, x, y, z], all numbers" % name)
        self.t = [k[0] for k in path]
        if any(b <= a for a, b in zip(self.t, self.t[1:])):
            raise ValueError("%s: the times of path must rise, each once" % name)
        self.p = [k[1:] for k in path]

    def at(self, t):
        j = bisect.bisect_right(self.t, t)
        if j == 0 or j == len(self.t):
            return self.p[max(0, j - 1)]
        return _mix(self.p[j - 1], self.p[j], (t - self.t[j - 1]) / (self.t[j] - self.t[j - 1]))
