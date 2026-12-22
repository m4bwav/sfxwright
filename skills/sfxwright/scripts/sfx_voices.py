"""Voice budget: replay a game's play calls against a voice pool and report which sounds get lost.

harvestwright: lost-chocolate-lab http://blog.lostchocolatelab.com/ tier - 2026-12-22

The caller gives the sound list, a log of play calls (CSV: t,id and an optional dur) and the size of the pool. Each
sound may hold `max_instances` voices of its own; past that its own oldest (or newest) voice goes. When the whole pool
is full, the lowest priority goes first. Priorities run 0 to 100 and higher wins.
"""
import csv
import math

WORDS = {"high": 80.0, "medium": 50.0, "low": 20.0}
UNSET = 50.0
FOREVER = float("inf")


class VoiceError(ValueError):
    pass


def number(value, what):
    """A finite number, or an error that names the place. True and False are not numbers here."""
    try:
        if isinstance(value, bool):
            raise ValueError
        x = float(value)
        if not math.isfinite(x):
            raise ValueError
    except (TypeError, ValueError):
        raise VoiceError("%s must be a number, got %r" % (what, value)) from None
    return x


def priority_of(s):
    """(priority, was it set). Words high, medium and low, or a number from 0 to 100."""
    v = s.get("priority")
    if v is None or v == "":
        return UNSET, False
    if isinstance(v, str) and v.strip().lower() in WORDS:
        return WORDS[v.strip().lower()], True
    try:
        p = number(v, "priority")
    except VoiceError:
        p = -1.0
    if not 0 <= p <= 100:
        raise VoiceError("%s: priority must be high, medium, low or 0 to 100, got %r" % (s.get("id"), v))
    return p, True


def cap_of(s):
    """The sound's own voice limit: the smaller of max_instances and playback.max_voices, or None."""
    caps, pb = [], s.get("playback") or {}
    if not isinstance(pb, dict):
        raise VoiceError("%s: playback must be an object, got %r" % (s.get("id"), pb))
    for name, v in (("max_instances", s.get("max_instances")), ("max_voices", pb.get("max_voices"))):
        if v is None:
            continue
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            raise VoiceError("%s: %s must be a whole number of 1 or more, got %r" % (s.get("id"), name, v))
        caps.append(v)
    return min(caps) if caps else None


def read_log(path):
    """[(t, id, dur or None)] in time order; calls at one time keep the order of the file."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    except UnicodeDecodeError:
        raise VoiceError("the log is not UTF-8 text; save it again as UTF-8") from None
    head = [c.strip().lower() for c in rows[0]] if rows else []
    if "t" not in head or "id" not in head or set(head) - {"t", "id", "dur"} or len(set(head)) != len(head):
        raise VoiceError("the log needs a first line with the columns t,id or t,id,dur; got %s" % (",".join(head) or "an empty file"))
    out = []
    for n, r in enumerate(rows[1:], 1):
        if len(r) > len(head):
            raise VoiceError("call %d has more cells than the first line" % n)
        cell = dict(zip(head, (c.strip() for c in r)))
        t = number(cell.get("t"), "call %d: t" % n)
        if t < 0:
            raise VoiceError("call %d: t must be 0 or more, got %s" % (n, cell["t"]))
        if not cell.get("id"):
            raise VoiceError("call %d has no id" % n)
        dur = number(cell["dur"], "call %d: dur" % n) if cell.get("dur") else None
        if dur is not None and dur <= 0:
            raise VoiceError("call %d: dur must be above 0, got %s" % (n, cell["dur"]))
        out.append((t, cell["id"], dur))
    if not out:
        raise VoiceError("the log has no play calls")
    return sorted(out, key=lambda c: c[0])


def prepare(sounds, log):
    """Calls as (start, end, id) in whole microseconds, so back-to-back sounds do not overlap by a rounding error."""
    calls, held = [], set()
    for t, sid, dur in log:
        s = sounds[sid]
        if dur is None and s.get("kind") in ("loop", "ambience"):
            held.add(sid)
        elif dur is None:
            dur = number(s.get("length_s"), "%s: length_s" % sid)
            if dur <= 0:
                raise VoiceError("%s: length_s must be above 0, got %r" % (sid, s.get("length_s")))
        start = round(t * 1e6)
        calls.append((start, FOREVER if dur is None else start + max(1, round(dur * 1e6)), sid))
    return calls, sorted(held)


def replay(calls, prio, caps, pool=None, steal="oldest", protect=None):
    """Play the calls. pool None is a pool with no limit. Returns the peaks and what happened to each call."""
    active, fate, peak, peak_protected = [], [], 0, 0
    for n, (start, end, sid) in enumerate(calls):
        active = [v for v in active if v[1] > start]
        fate.append(["full", None])

        def drop(victim, why):
            active.remove(victim)
            fate[victim[0]] = ["cut", why, (start - calls[victim[0]][0]) / 1e6]

        own = [v for v in active if v[2] == sid]
        if caps.get(sid) and len(own) >= caps[sid]:
            if steal == "newest":
                fate[n] = ["refused", "own limit"]
                continue
            drop(own[0], "own limit")
        if pool is not None and len(active) >= pool:
            low = min(prio[v[2]] for v in active)
            weakest = [v for v in active if prio[v[2]] == low]
            if low > prio[sid] or (low == prio[sid] and steal == "newest"):
                fate[n] = ["refused", "pool"]
                continue
            drop(weakest[0 if steal == "oldest" else -1], "pool")
        active.append((n, end, sid))
        peak = max(peak, len(active))
        if protect is not None:
            peak_protected = max(peak_protected, sum(prio[v[2]] >= protect for v in active))
    return peak, peak_protected, fate


def report(sound_list, log, pool, steal="oldest", protect=80.0):
    if isinstance(pool, bool) or not isinstance(pool, int) or pool < 1:
        raise VoiceError("--pool must be 1 or more, got %r" % (pool,))
    protect = number(protect, "--protect")
    if not 0 <= protect <= 100:
        raise VoiceError("--protect must be 0 to 100, got %g" % protect)
    sounds = {}
    for s in sound_list:
        if s.get("id") in sounds:
            raise VoiceError("%s: duplicate id" % s.get("id"))
        sounds[s.get("id")] = s
    unknown = sorted({sid for _, sid, _ in log} - set(sounds))
    if unknown:
        raise VoiceError("not in the list: %s (the log's id is the sound's id, not its event)" % ", ".join(unknown[:10]))
    used = sorted({sid for _, sid, _ in log})
    ranks = {sid: priority_of(sounds[sid]) for sid in used}
    prio, caps = {k: v[0] for k, v in ranks.items()}, {k: cap_of(sounds[k]) for k in used}
    calls, held = prepare(sounds, log)
    need, need_protected, _ = replay(calls, prio, caps, None, steal, protect)
    peak, _, fate = replay(calls, prio, caps, pool, steal)
    rows, flags = [], []
    for sid in used:
        mine = [f for f, c in zip(fate, calls) if c[2] == sid]
        lost = [f for f in mine if f[0] != "full"]
        by_pool = sum(f[1] == "pool" for f in lost)
        cut = [f[2] for f in lost if f[0] == "cut"]
        row = {"id": sid, "priority": prio[sid], "calls": len(mine), "full": len(mine) - len(lost), "cut": len(cut),
               "refused": len(lost) - len(cut), "lost_to_pool": by_pool, "lost_to_own_limit": len(lost) - by_pool}
        if cut:
            row["shortest_heard_s"] = round(min(cut), 3)
        rows.append(row)
        if by_pool and prio[sid] >= protect:
            flags.append("PROTECTED_LOST: %s (priority %g) lost %d of %d calls to the pool" % (sid, prio[sid], by_pool, len(mine)))
    unset = [sid for sid in used if not ranks[sid][1]]
    if unset:
        flags.append("NO_PRIORITY: counted as %g: %s" % (UNSET, ", ".join(unset)))
    if held:
        flags.append("HELD: loops with no dur in the log play to its end: " + ", ".join(held))
    if log[-1][0] > 3600:
        flags.append("LONG_LOG: the last call is at %g s; if the game writes milliseconds, divide by 1000, or nothing overlaps" % log[-1][0])
    rows.sort(key=lambda r: (-r["lost_to_pool"], -r["priority"], r["id"]))
    return {"ok": True, "pool": pool, "steal": steal, "calls": len(calls), "peak_voices": peak, "pool_to_lose_nothing": need,
            "pool_to_keep_protected": need_protected or None, "protect": protect, "sounds": rows, "flags": flags,
            "note": "a model of the pool, not the engine: no distance culling, no virtual voices, no limit per game object"}
