#!/usr/bin/env python3
"""sfxwright CLI: plan, make, edit, check, finish and document sound effects.

Standard-library Python 3.9+. ffmpeg is needed only for non-WAV input, stretch, convolve and lossy delivery. ComfyUI is
needed only for `gen`; without it, `gen --workflow-out` writes the workflow to hand over, and `synth` still works.

  doctor        what is installed and reachable, and which routes that allows
  init          start a project's sounds.json
  add           add a sound to the list
  validate      check the list against the format
  status        one line per sound
  plan          variation matrix: axes to file counts, with cheaper shapes side by side
  synth         render a procedural recipe
  melody        a tune of 3, 4, 6, 8 or 12 notes the player performs, and the tuned effect it sets off; --check finds tunes that clash
  patch         render, validate, check or randomize a synth patch (JSON); starters copies examples
  fit           fit a synth patch to a recorded sound, so it can be varied and rendered again
  daw           find Audacity, LMMS or Ardour; export takes as their project files; embed bext provenance
  gen           render through a reachable ComfyUI, from words or (--from) from a sound
  library       record the source and licence of a found or recorded file
  register      attach files and their provenance to a sound in the list
  check         per-file readings and flags
  set           one variation set: duplicates, outliers, level
  tone          the steadiest quiet stretch of a recording, and a fill made from it
  pop           add a 2-pop at head and tail (one frame of 1 kHz, 2 s clear of the programme), or verify one
  timing        a sequence: are the hits too evenly spaced or too alike
  compare       a reference against its re-encoded or re-synthesized copy: band error over time, envelope, spectrum
  find          search a library by sound: files, or takes inside long files, ranked by likeness to a query
  onsets        onset times; --truth scores recall per SNR band
  mixtest       a mix with known placements to try onsets on: mix.wav and truth.json
  degrade       plant a known fault, to test the checks
  edit          trim, fade, gain, pitch, stretch, reverse, convolve, dc, tidy, softclip, highpass, lowpass, bell
  layer         stack parts with offsets, aligned on their peaks
  vary          a variation set from one or more sources
  sequence      place single hits into a walk or run with uneven timing
  loop          make a seamless loop and score the seam
  place         lay sounds on a timeline by their sync points and report frame errors
  scene         move sources through a room by a plan, or hear them from a camera track: pan, distance, reverb send (stereo)
  avsync        sound against picture: audio onsets vs video motion, lag and match rate (needs ffmpeg)
  record-sheet  a recording plan for the sounds someone will record
  finish        level and format per destination
  name          build or test a file name
  level         level a set to one loudness: partial pull to a target, peak-safe, per-file offsets
  sheet         waveform PNG for looking
  review        one clip to listen to, with times
  doc           cue sheet, implementation sheet or credits, from the list
  ship          can this project ship these sounds?
  budget        disk and memory estimate per category
  voices        replay a game's log of play calls against a voice pool: which sounds it drops, how many voices are enough
"""
import argparse
import csv
import datetime
import fnmatch
import hashlib
import io
import itertools
import json
import math
import os
import random
import re
import struct
import sys
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sfx_audio as A  # noqa: E402
import sfx_synth as S  # noqa: E402
import sfx_patch as PT  # noqa: E402
import sfx_daw as DAW  # noqa: E402
import sfx_fit as FIT  # noqa: E402
import sfx_voices as VO  # noqa: E402
import sfx_melody as ME  # noqa: E402
import sfx_listener as LI  # noqa: E402

VERSION = "0.37.0"
SCHEMA = 1
KINDS = ("one-shot", "loop", "ambience", "sequence", "stinger", "ui")
STATUSES = ("planned", "rendered", "picked", "finished", "rejected")
SIDE = ".sfx.json"

# What a source lets a project do. commercial: True, False or None for "read the terms first". edit: derivatives allowed.
LICENCES = {
    "own": dict(commercial=True, edit=True, resale=True, note=""),
    "procedural": dict(commercial=True, edit=True, resale=True, note=""),
    "cc0": dict(commercial=True, edit=True, resale=True, note=""),
    "cc-by": dict(commercial=True, edit=True, resale=True, attribution=True, note="credit the author"),
    "cc-by-sa": dict(commercial=True, edit=True, resale=True, attribution=True, note="credit the author; derivatives share alike"),
    "cc-sampling+": dict(commercial=None, edit=True, attribution=True, note="retired licence; read the deed for this file"),
    "cc-by-nc": dict(commercial=False, edit=True, attribution=True, note="no commercial use"),
    "cc-by-nc-sa": dict(commercial=False, edit=True, attribution=True, note="no commercial use"),
    "cc-by-nd": dict(commercial=True, edit=False, attribution=True, note="no derivatives: use unaltered"),
    "cc-by-nc-nd": dict(commercial=False, edit=False, attribution=True, note="no commercial use, no derivatives"),
    "mit": dict(commercial=True, edit=True, resale=True, note=""),
    "apache-2.0": dict(commercial=True, edit=True, resale=True, note=""),
    "stability-community": dict(commercial=True, edit=True, resale=None, note="register with Stability for business use; ends above USD 1M yearly revenue with affiliates"),
    "elevenlabs-paid": dict(commercial=True, edit=True, resale=None, note="paid plan; read the terms before selling sounds as a pack"),
    "elevenlabs-free": dict(commercial=False, edit=True, note="the use policy bars commercial use on a free plan"),
    "ltx-2-community": dict(commercial=True, edit=True, resale=None, note="LTX-2.x is free below USD 10M yearly revenue; from there on a paid licence is needed"),
    "hunyuan-community": dict(commercial=True, edit=True, resale=None, note="not valid in the EU, the UK or South Korea; output may not improve other AI models"),
    "mirelo-paid": dict(commercial=True, edit=True, resale=None, note="paid plan; the file carries an inaudible AI watermark; output may not train AI models"),
    "mirelo-free": dict(commercial=False, edit=True, note="the terms allow only non-commercial use on the free plan"),
    "sonniss-gdc": dict(commercial=True, edit=True, resale=False, no_ai_training=True, note="no redistribution as sound effects; no AI training"),
    "commercial-library": dict(commercial=None, edit=True, resale=False, no_ai_training=True, note="read this pack's EULA; many bar AI training"),
    "research-only": dict(commercial=False, edit=True, note="weights are non-commercial"),
    "unknown": dict(commercial=None, edit=None, note="no known licence"),
}
MODELS = {  # checkpoint name fragment: (family, licence, steps, cfg, sampler, scheduler)
    "stable_audio_3_medium_base": ("sa3", "stability-community", 50, 7.0, "lcm", "simple"),
    "stable_audio_3_small_sfx_base": ("sa3", "stability-community", 50, 7.0, "lcm", "simple"),
    "stable_audio_3_medium": ("sa3", "stability-community", 8, 1.0, "lcm", "simple"),
    "stable_audio_3_small_sfx": ("sa3", "stability-community", 8, 1.0, "lcm", "simple"),
    "stable_audio_open": ("sao", "stability-community", 50, 4.98, "dpmpp_3m_sde_gpu", "exponential"),
}
DESTS = {  # peak ceiling dBFS, sample rate, format; file-level peak references, not delivery specs
    "game-sfx": (-3.0, 48000, "wav"), "game-foley": (-12.0, 48000, "wav"), "game-ambience": (-14.0, 48000, "ogg"),
    "unity": (-3.0, 48000, "wav"), "roblox": (-3.0, 48000, "ogg"), "film": (-1.0, 48000, "wav"),
    "web": (-3.0, 44100, "ogg"), "library": (-1.0, 96000, "wav"),
}


class Fail(Exception):
    pass


def out(obj, as_json=True):
    print(json.dumps(obj, ensure_ascii=True) if as_json else obj)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def today():
    return datetime.date.today().isoformat()


def side_path(path):
    return Path(str(path) + SIDE)


def read_side(path):
    p = side_path(path)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def write_side(path, source, processing=None, parents=None):
    rec = {"file": Path(path).name, "sha256": sha(path), "source": source, "processing": processing or [], "parents": parents or []}
    side_path(path).write_text(json.dumps(rec, indent=1), encoding="utf-8")
    return rec


def derive(out_path, in_paths, step):
    """Sidecar for an edit: carries every parent's source forward and appends the step, so provenance survives edits."""
    sides = [read_side(p) or {"source": {"type": "unknown", "licence": "unknown"}, "processing": [], "file": Path(p).name} for p in in_paths]
    sources = []
    for s in sides:
        items = s["source"] if isinstance(s["source"], list) else [s["source"]]
        for it in items:
            if it not in sources:
                sources.append(it)
    proc = [x for s in sides for x in s.get("processing", [])] + [step]
    return write_side(out_path, sources[0] if len(sources) == 1 else sources, proc, [s.get("file") for s in sides])


def sources_of(side):
    if not side:
        return [{"type": "unknown", "licence": "unknown"}]
    s = side.get("source")
    return s if isinstance(s, list) else [s]


def guard_edit(paths, override=False):
    for p in paths:
        for src in sources_of(read_side(p)):
            lic = LICENCES.get(src.get("licence", "unknown"), LICENCES["unknown"])
            if lic.get("edit") is False and not override:
                raise Fail("%s: licence %s forbids derivatives; use it unaltered or pass --override-licence with a reason" % (p, src.get("licence")))


# ---- the sound list ----

def load_list(path):
    p = Path(path)
    if not p.is_file():
        raise Fail("no sound list at %s; run: sfx.py init %s" % (path, path))
    d = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(d, dict):
        raise Fail("%s is not a sound list: it holds a JSON %s, not an object" % (path, type(d).__name__))
    if d.get("schema") != SCHEMA:
        raise Fail("%s has schema %s; this script reads %s" % (path, d.get("schema"), SCHEMA))
    return d


def save_list(path, d):
    Path(path).write_text(json.dumps(d, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def find_sound(d, sid):
    for s in d["sounds"]:
        if s["id"] == sid:
            return s
    raise Fail("no sound %s in the list" % sid)


def validate(d):
    errs = []
    if d.get("use") not in ("game", "film", "video", "app", "library", "other"):
        errs.append("use must be game, film, video, app, library or other")
    if not isinstance(d.get("commercial"), bool):
        errs.append("commercial must be true or false: it decides which sources are allowed")
    seen = set()
    for s in d.get("sounds", []):
        sid = s.get("id", "?")
        if sid in seen:
            errs.append("%s: duplicate id" % sid)
        seen.add(sid)
        for k in ("id", "event", "kind", "variations", "length_s", "format", "route", "status"):
            if s.get(k) in (None, ""):
                errs.append("%s: missing %s" % (sid, k))
        if s.get("kind") not in KINDS:
            errs.append("%s: kind must be one of %s" % (sid, ", ".join(KINDS)))
        if s.get("status") not in STATUSES:
            errs.append("%s: status must be one of %s" % (sid, ", ".join(STATUSES)))
        if s.get("status") in ("picked", "finished") and not s.get("takes"):
            errs.append("%s: %s but no takes registered" % (sid, s.get("status")))
        for t in s.get("takes", []):
            if not t.get("source"):
                errs.append("%s: take %s has no source" % (sid, t.get("file")))
    return errs


def cmd_init(a):
    p = Path(a.list)
    if p.exists() and not a.force:
        raise Fail("%s exists; pass --force to replace it" % p)
    p.parent.mkdir(parents=True, exist_ok=True)
    save_list(p, {"schema": SCHEMA, "project": a.project, "use": a.use, "commercial": a.commercial == "yes", "frame_rate": a.frame_rate,
                  "style": a.style or "", "created": today(), "sounds": []})
    return {"ok": True, "list": str(p)}


def cmd_add(a):
    d = load_list(a.list)
    if any(s["id"] == a.id for s in d["sounds"]):
        raise Fail("%s is already in the list" % a.id)
    s = {"id": a.id, "event": a.event, "kind": a.kind, "category": a.category or "", "brief": a.brief or "", "layers": [{"role": r} for r in (a.layers or "").split(",") if r],
         "variations": a.variations, "length_s": a.length, "loudness": a.loudness or "", "format": a.format, "route": a.route, "status": "planned", "takes": []}
    for k, v in (("sync_point_s", a.sync_point), ("at_s", a.at), ("trigger", a.trigger), ("priority", a.priority), ("max_instances", a.max_instances), ("spatial", a.spatial), ("sync_class", a.sync_class), ("role", a.role), ("gain_db", a.gain)):
        if v is not None:
            s[k] = v
    r = {}
    for k, v in (("pitch", a.pitch_range), ("volume_db", a.volume_range_db)):
        if v is not None:
            r[k] = v
    if a.no_repeat:
        r["no_repeat"] = True
    if r:
        s["randomize"] = r
    pb = {}
    for k, v in (("distance", a.dist), ("max_voices", a.max_voices), ("interval_s", a.interval), ("attack_s", a.attack), ("release_s", a.release)):
        if v is not None:
            pb[k] = v
    if a.mute_paused:
        pb["mute_paused"] = True
    if pb:
        s["playback"] = pb
    d["sounds"].append(s)
    save_list(a.list, d)
    return {"ok": True, "id": a.id, "count": len(d["sounds"])}


def _span(text):
    """'0.9-1.1' or '-2-0' -> (lo, hi); None when unparseable."""
    m = re.match(r"^ *(-?[0-9.]+) *- *(-?[0-9.]+) *$", str(text))
    try:
        return (float(m.group(1)), float(m.group(2))) if m else None
    except ValueError:
        return None


def playback_warnings(d):
    """Runtime playback contract checks: warnings, never errors."""
    out = []
    for s in d.get("sounds", []):
        sid, r, pb = s.get("id"), s.get("randomize", {}), s.get("playback", {})
        if (s.get("variations") or 1) > 1 and not r.get("no_repeat"):
            out.append("NO_REPEAT_RULE: %s has %s variations and no --no-repeat" % (sid, s.get("variations")))
        if s.get("spatial") == "3D" and "distance" not in pb:
            out.append("NO_DISTANCE: %s is 3D with no --dist min-max" % sid)
        if s.get("kind") in ("loop", "ambience") and "max_voices" not in pb and s.get("max_instances") is None:
            out.append("NO_VOICE_CAP: %s is a %s with no --max-voices" % (sid, s.get("kind")))
        for name, v in (("pitch", r.get("pitch")), ("volume", r.get("volume_db")), ("dist", pb.get("distance")), ("interval", pb.get("interval_s"))):
            if v is None:
                continue
            sp = _span(v)
            if sp is None or sp[0] > sp[1]:
                out.append("RANGE_ORDER: %s --%s %s is not low-high" % (sid, name, v))
    return out


def cmd_validate(a):
    d = load_list(a.list)
    errs = validate(d)
    root = Path(a.list).resolve().parent
    changed = []
    for s in d["sounds"]:
        for t in s.get("takes", []):
            f = root / t["file"]
            if not f.exists():
                errs.append("%s: file missing: %s" % (s["id"], t["file"]))
            elif t.get("sha256") and sha(f) != t["sha256"]:
                changed.append(t["file"])
    if changed:
        errs.append("changed since registered, register again: " + ", ".join(changed))
    return {"ok": not errs, "errors": errs, "warnings": playback_warnings(d), "sounds": len(d["sounds"])}


def cmd_status(a):
    d = load_list(a.list)
    rows = ["%-22s %-9s %-9s %2d/%-2d %s" % (s["id"], s["kind"], s["status"], len(s.get("takes", [])), s["variations"], s["route"]) for s in d["sounds"]]
    print("\n".join(rows) or "no sounds yet")
    return None


def cmd_plan(a):
    """Variation matrix: full product, shared layers, and parameters, side by side (after Fuesslin's matrix logic)."""
    axes = {}
    for item in a.axis:
        name, _, n = item.partition("=")
        if not n.isdigit() or int(n) < 1:
            raise Fail("--axis wants name=count, got %s" % item)
        axes[name] = int(n)
    v = a.variations
    product = 1
    for n in axes.values():
        product *= n
    biggest = max(axes, key=axes.get) if axes else None
    shared = sum(axes.values()) * v if axes else v
    param = (axes[biggest] * v) if biggest else v
    res = {"ok": True, "axes": axes, "variations_each": v,
           "full_product_files": product * v,
           "shared_layers_files": shared, "shared_layers_means": "one layer set per axis value, combined at play time",
           "parameter_files": param, "parameter_means": "record only %s; drive the other axes with pitch, filter or volume" % biggest}
    if a.budget and product * v > a.budget:
        res["over_budget"] = "full product is %d files, budget %d: use shared layers or parameters" % (product * v, a.budget)
    res["ask"] = ["Would a player notice if this axis were removed?", "Is it heard often enough to pay for itself?", "Can a parameter do it instead of a file?"]
    return res


# ---- routes ----

def http_json(url, data=None, timeout=20):
    req = urllib.request.Request(url, data=None if data is None else json.dumps(data).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def comfy_hosts(explicit=None):
    if explicit:
        return [explicit.rstrip("/")]
    env = os.environ.get("SFX_COMFY_URLS") or os.environ.get("COMFYUI_URL")
    if env:
        return [h.strip().rstrip("/") for h in env.split(",") if h.strip()]
    return ["http://127.0.0.1:8188", "http://127.0.0.1:8199"]


def combo(info, node, field):
    """ComfyUI combos come in two shapes: [[values], {...}] and ["COMBO", {"options": [...]}]."""
    try:
        spec = info[node]["input"]["required"][field]
    except (KeyError, TypeError):
        return []
    if spec and isinstance(spec[0], list):
        return spec[0]
    if len(spec) > 1 and isinstance(spec[1], dict):
        return spec[1].get("options", [])
    return []


def audio_routes(info):
    routes = []
    clips = combo(info, "CLIPLoader", "clip_name")
    for ck in combo(info, "CheckpointLoaderSimple", "ckpt_name"):
        low = ck.replace("-", "_").lower()
        for frag in MODELS:  # longest fragments come first in MODELS, so _base wins
            if frag in low:
                fam = MODELS[frag][0]
                want = "t5gemma" if fam == "sa3" else "t5"
                te = next((c for c in clips if want in c.lower().replace("-", "_")), None)
                routes.append({"ckpt": ck, "model": frag, "family": fam, "text_encoder": te, "licence": MODELS[frag][1], "ready": bool(te)})
                break
    partner = [n for n in ("ElevenLabsTextToSoundEffects", "MireloTextToSFX", "MireloVideoToSFX", "PikaSFXNode") if n in info]
    return routes, partner


def probe_host(h, timeout=30):  # a busy host answered too slowly for 6 s and a render was lost
    try:
        info = http_json(h + "/object_info", timeout=timeout)
        q = http_json(h + "/queue", timeout=timeout)
    except (urllib.error.URLError, OSError, ValueError):
        return None
    routes, partner = audio_routes(info)
    return {"host": h, "busy": len(q.get("queue_running", [])) + len(q.get("queue_pending", [])), "routes": routes, "partner_nodes": partner,
            "save_advanced": "SaveAudioAdvanced" in info, "info": info}


def find_mw():
    env = os.environ.get("SFX_MW")
    if env and Path(env).is_file():
        return Path(env)
    here = Path(__file__).resolve()
    for up in here.parents:
        c = up / "musicwright" / "skills" / "musicwright" / "scripts" / "mw.py"
        if c.is_file():
            return c
    cache = Path.home() / ".claude" / "plugins" / "cache"
    if cache.is_dir():
        for c in sorted(cache.glob("*/musicwright/*/skills/musicwright/scripts/mw.py")):
            return c
    return None


def cmd_doctor(a):
    hosts = []
    for h in comfy_hosts(a.host):
        p = probe_host(h)
        if p:
            p.pop("info")
            hosts.append(p)
    mw = find_mw()
    usable = ["synth (procedural, always)"]
    if hosts and any(r["ready"] for p in hosts for r in p["routes"]):
        usable.append("gen (ComfyUI)")
    else:
        usable.append("gen --workflow-out (hand over a workflow; no reachable audio model)")
    return {"ok": True, "version": VERSION, "python": sys.version.split()[0], "ffmpeg": bool(A.ffmpeg()), "musicwright_mw": bool(mw), "comfyui": hosts, "routes": usable,
            "elevenlabs_key": bool(os.environ.get("ELEVENLABS_API_KEY")), "note": "paid APIs and installs need the user's yes"}


# harvestwright: stable-audio-uses-14 https://artintech.substack.com/p/14-unconventional-uses-of-stable blog - 2026-12-23
# Audio to audio: a take, a drawn sketch or a mouth sound is noised part of the way and denoised again, so its timing
# and pitch curve steer the new sound. The noise level goes to the sampler as sigmas. KSampler's `denoise` will not do:
# ComfyUI cuts it from a schedule of int(steps / denoise) steps, so with 8 steps 0.89 and up is pure noise, the source
# is ignored without a word, and 0.5 means a noise level of 0.67.
SA3_SHIFT = 2.0  # ComfyUI's timestep shift for Stable Audio 3
SA3_FRAME = 4096  # samples at 44.1 kHz in one latent frame; the encoder cuts what is over whole frames off, half at each end


def noise_levels(change, steps):
    """The noise level at each step, from `change` (0 to 1) down to 0, spaced as the model's own schedule."""
    t = change / (SA3_SHIFT - (SA3_SHIFT - 1) * change)
    ts = [t * (steps - i) / steps for i in range(steps + 1)]
    return [SA3_SHIFT * v / (1 + (SA3_SHIFT - 1) * v) for v in ts]


def prepare_source(path, seconds=None):
    """The file as the model's encoder wants it: stereo, whole frames, at least 1 s, loud enough to be followed."""
    au = A.read_audio(path)
    want = (au.seconds or 1.0) if seconds is None else seconds
    if not 0 < want <= 380:
        raise Fail("Stable Audio 3 makes up to 380 s, not %g: cut the source or pass --seconds" % want)
    frame = SA3_FRAME * au.sr / 44100.0
    n = int(math.ceil(math.ceil(round(max(1.0, want) * au.sr / frame, 6)) * frame))
    used = int(math.ceil(want * au.sr))  # not to the end of the last frame, where the next sound may start
    sent = [c[:used] for c in (au.channels * 2)[:2]]  # mono fails in the encoder
    peak = max((abs(v) for c in sent for v in c), default=0.0)
    if not math.isfinite(peak) or peak < 1e-4:
        raise Fail("%s is silent%s: there is nothing to follow" % (path, "" if seconds is None else " in the part that is used"))
    lift = max(0.0, -6.0 - A.db(peak))  # a quiet source is lost in the noise
    k = A.undb(lift)
    ch = [[v * k for v in c] + [0.0] * (n - len(c)) for c in sent]
    return A.Audio(au.sr, ch), round(lift, 2)


def follow_source(wf, upload, change, batch):
    """Turn a text-to-audio graph into one that starts from the uploaded sound."""
    k = wf["6"]["inputs"]
    wf["5"] = {"class_type": "RepeatLatentBatch", "inputs": {"samples": ["10", 0], "amount": batch}}
    wf["6"] = {"class_type": "SamplerCustom", "inputs": {"model": k["model"], "add_noise": True, "noise_seed": k["seed"], "cfg": k["cfg"], "positive": k["positive"],
                                                         "negative": k["negative"], "sampler": ["11", 0], "sigmas": ["12", 0], "latent_image": ["5", 0]}}
    wf["9"] = {"class_type": "LoadAudio", "inputs": {"audio": upload}}
    wf["10"] = {"class_type": "VAEEncodeAudio", "inputs": {"audio": ["9", 0], "vae": ["1", 2]}}
    wf["11"] = {"class_type": "KSamplerSelect", "inputs": {"sampler_name": k["sampler_name"]}}
    wf["12"] = {"class_type": "ManualSigmas", "inputs": {"sigmas": ", ".join("%.5f" % v for v in noise_levels(change, k["steps"]))}}
    return wf


def build_prompt(route, prompt, seconds, batch, seed, prefix, save_advanced=True):
    frag = route["model"]
    _, _, steps, cfg, sampler, sched = MODELS[frag]
    text = prompt
    if route["family"] == "sa3" and text.strip():
        if not text.lower().startswith("tracktype"):
            text = "TrackType: SFX, " + text
        if "length:" not in text.lower():
            text = "%s. Length: %g seconds" % (text.rstrip(". "), seconds)
    save = {"class_type": "SaveAudioAdvanced", "inputs": {"audio": ["7", 0], "filename_prefix": prefix, "format": "flac"}} if save_advanced else {"class_type": "SaveAudio", "inputs": {"audio": ["7", 0], "filename_prefix": prefix}}
    return {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": route["ckpt"]}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": route["text_encoder"], "type": "stable_audio", "device": "default"}},
        "3": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": text}},
        "4": {"class_type": "CLIPTextEncode", "inputs": {"clip": ["2", 0], "text": ""}},
        "5": {"class_type": "EmptyLatentAudio", "inputs": {"seconds": max(1.0, float(seconds)), "batch_size": batch}},
        "6": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["3", 0], "negative": ["4", 0], "latent_image": ["5", 0], "seed": seed, "steps": steps, "cfg": cfg, "sampler_name": sampler, "scheduler": sched, "denoise": 1}},
        "7": {"class_type": "VAEDecodeAudio", "inputs": {"samples": ["6", 0], "vae": ["1", 2]}},
        "8": save,
    }, text


def gen_source(a):
    """For `gen --from`: (the prepared audio, its gain in dB, its sidecar, the prompt), after the licence checks."""
    a.change = 0.5 if a.change is None else a.change
    if not 0 < a.change < 1:  # also refuses NaN
        raise Fail("--change goes from 0 (the source as it is) to 1 (nothing left of it), both ends excluded: try 0.5")
    guard_edit([a.source], a.override_licence)
    side = read_side(a.source) or {}
    for src in sources_of(side):
        if LICENCES.get(src.get("licence"), {}).get("no_ai_training") and not a.override_licence:
            raise Fail("%s: licence %s restricts use with AI; read its terms, then start from another sound or pass --override-licence" % (a.source, src["licence"]))
    prompt = a.prompt
    if prompt is None:
        prompt = next((src["prompt"] for src in sources_of(side) if src.get("prompt")), None)
        prompt = prompt and re.sub(r"\.? *Length: [\d.]+ seconds$", "", prompt)  # build_prompt writes the new length
    if prompt is None:
        raise Fail("%s has no prompt on record: say what the new sound should be" % a.source)
    return prepare_source(a.source, a.seconds) + (side, prompt)


def cmd_gen(a):
    import comfy_queue as cq
    import tempfile
    audio, prompt, seconds = None, a.prompt, 3.0 if a.seconds is None else a.seconds
    if a.source:
        audio, lift, side, prompt = gen_source(a)
        seconds = round(audio.seconds, 1)
        with tempfile.TemporaryDirectory(prefix="sfx_") as d:
            A.write_wav(Path(d) / "source.wav", audio)
            wav = (Path(d) / "source.wav").read_bytes()
    elif prompt is None or a.change is not None:
        raise Fail("say what to make, or start from a sound with --from" if prompt is None else "--change needs --from FILE")
    hosts = [p for p in (probe_host(h) for h in comfy_hosts(a.host)) if p]
    candidates = [(p, r) for p in hosts for r in p["routes"] if r["ready"] and (not a.model or a.model in r["ckpt"]) and (not audio or r["family"] == "sa3")]
    if not candidates:
        res = {"ok": False, "error": "no reachable ComfyUI with %s" % ("Stable Audio 3, which --from needs" if audio else "an audio model"),
               "fallback": "use `sfx.py synth` or a CC0 library, or run the workflow on any ComfyUI", "workflow": a.workflow_out}
        if a.workflow_out:
            route = {"ckpt": "stable_audio_3_small_sfx.safetensors", "model": "stable_audio_3_small_sfx", "family": "sa3", "text_encoder": "t5gemma_b_b_ul2.safetensors"}
            wf, _ = build_prompt(route, prompt, seconds, a.takes, a.seed, "audio/sfx")
            if audio:
                beside = Path(a.workflow_out).with_suffix(".source.wav")
                beside.write_bytes(wav)
                follow_source(wf, beside.name, a.change, a.takes)
                res["source"] = "put %s into ComfyUI's input folder first" % beside
            Path(a.workflow_out).write_text(json.dumps(wf, indent=1), encoding="utf-8")
        return res
    candidates.sort(key=lambda c: (c[0]["busy"], "medium" not in c[1]["model"] or "base" in c[1]["model"]))
    host, route = candidates[0]
    tag = hashlib.sha1(("%s%s%s" % (prompt, a.seed, time.time())).encode()).hexdigest()[:8]
    wf, text = build_prompt(route, prompt, seconds, a.takes, a.seed, "audio/sfxwright_%s" % tag, host["save_advanced"])
    settings = {k: wf["6"]["inputs"][k] for k in ("steps", "cfg", "sampler_name", "scheduler")}
    try:
        if audio:
            follow_source(wf, cq.upload(host["host"], "sfxwright_%s.wav" % tag, wav), a.change, a.takes)
        entry = cq.run(host["host"], wf, a.timeout, "sfxwright")
        sounds = [(f, cq.fetch(host["host"], f)) for f in cq.files(entry)]
    except cq.QueueError as e:
        raise Fail(str(e))
    outdir = Path(a.out)
    outdir.mkdir(parents=True, exist_ok=True)
    files = []
    for f, data in sounds:
        dest = outdir / ("%s_%02d%s" % (a.name, len(files) + 1, Path(f["filename"]).suffix))
        dest.write_bytes(data)
        rec = {"type": "generated", "model": route["ckpt"], "licence": route["licence"], "prompt": text, "seed": a.seed, "batch_index": len(files),
               "settings": settings, "seconds": seconds, "date": today(), "ai_generated": True}
        if audio:  # the new sound rests on the old one: its sources and edits stay on record
            step = {"op": "gen", "from": Path(a.source).name, "change": a.change, "source_gain_db": lift, "date": today()}
            write_side(dest, [rec] + [x for x in sources_of(side) if x != rec], side.get("processing", []) + [step], [Path(a.source).name])
        else:
            write_side(dest, rec)
        files.append(str(dest))
    res = {"ok": True, "model": route["ckpt"], "licence": route["licence"], "files": files, "seed": a.seed}
    notes = ["the model's minimum is 1 s; trim with `edit --op tidy`"] if (a.seconds or seconds) < 1 else []
    if audio:
        res.update({"from": a.source, "change": a.change, "prompt": text, "source_gain_db": lift})
        if a.change > 0.8:
            notes.append("above 0.8 little of the source is left")
        if any(x.get("licence", "unknown") == "unknown" for x in sources_of(side)):
            notes.append("%s has no known licence, and the takes inherit that: record it with `library` first" % a.source)
    if notes:
        res["note"] = "; ".join(notes)
    return res


def write_mp4(wav, mp4, title):
    """Waveform-playhead MP4 (H.264+AAC) via the vendored avclip.py: a 16-bit copy of the take, wave view."""
    import tempfile
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import avclip
    au = A.read_audio(wav)
    with tempfile.TemporaryDirectory() as td:
        tmp = os.path.join(td, "take16.wav")
        A.write_wav(tmp, A.Audio(au.sr, [au.channels[0]]), bits=16)
        try:
            avclip.render(tmp, str(mp4), events=None, view="wave", title=title)
        except (RuntimeError, OSError, ValueError, subprocess_error()) as e:
            raise Fail("--mp4: %s" % e)
    return str(mp4)


def subprocess_error():
    import subprocess
    return subprocess.SubprocessError


def synth_twice(recipe, sr, seed, rng_kind, params):
    """Render the same take twice; the sample hashes must match (determinism check, as procwright's --twice)."""
    h = []
    for _ in range(2):
        x = S.render(recipe, sr=sr, seed=seed, rng_kind=rng_kind, **params)
        h.append(hashlib.sha256(struct.pack("<%dd" % len(x), *x)).hexdigest()[:16])
    return {"ok": h[0] == h[1], "twice": {"identical": h[0] == h[1], "hashes": h}}


def synth_range(recipe, sr, n, rng_kind, params):
    """Expressive range over seeds 1..n: spread of length, centroid and flatness, distinct takes, and a samey flag
    when the closest pair of takes sits under the print distance `find` calls a near-duplicate."""
    rows, prints = [], []
    for sd in range(1, n + 1):
        x = S.render(recipe, sr=sr, seed=sd, rng_kind=rng_kind, **params)
        st = A.spectrum_stats(x, sr)
        rows.append({"seed": sd, "seconds": round(len(x) / sr, 3), "centroid_hz": st["centroid_hz"], "flatness": st["flatness"],
                     "hash": hashlib.sha256(struct.pack("<%dd" % len(x), *x)).hexdigest()[:16]})
        prints.append(A.sound_print(x, sr))

    def span(k):
        v = sorted(r[k] for r in rows if r[k] is not None)
        return {"min": v[0], "median": v[len(v) // 2], "max": v[-1]} if v else None
    dmin = None
    for i in range(n):
        for j in range(i + 1, n):
            if prints[i] and prints[j]:
                d = A.print_distance(prints[i], prints[j])["distance"]
                dmin = d if dmin is None else min(dmin, d)
    out = {"recipe": recipe, "seeds": n, "rng": rng_kind, "distinct": len({r["hash"] for r in rows}),
           "seconds": span("seconds"), "centroid_hz": span("centroid_hz"), "flatness": span("flatness"),
           "closest_pair": None if dmin is None else round(dmin, 3)}
    out["samey"] = out["distinct"] < n or (dmin is not None and dmin < SAMEY_DISTANCE)
    return {"ok": True, "range": out}


SAMEY_DISTANCE = 2.0  # print_distance under this reads as the same sound twice; see references/thresholds.md


def cmd_synth(a):
    # harvestwright: earshot https://github.com/Leonxlnx/earshot tier A 2026-12-03
    if a.ask:
        pick = S.ask(a.ask)
        if not pick["ok"]:
            pick["exit"] = 2
            return pick
        if not a.out:
            return pick
        a.recipe, a.param = pick["recipe"], ["%s=%s" % kv for kv in pick["params"].items()]
        res = cmd_synth(argparse.Namespace(**dict(vars(a), ask=None)))
        res.update({k: pick[k] for k in ("recipe", "params", "matched")})
        return res
    if not a.recipe:
        raise Fail("synth needs a recipe or --ask")
    if a.recipe == "list":
        return {"ok": True, "recipes": S.describe()}
    params = {}
    for k in ("hs", "tp", "wind", "foam", "seconds"):  # sea-state flags, mainly for `synth sea`
        if getattr(a, k, None) is not None:
            params[k] = getattr(a, k)
    for kv in a.param or []:
        k, _, v = kv.partition("=")
        try:
            params[k] = float(v) if re.fullmatch(r"-?[0-9.]+", v) else v
        except ValueError:
            params[k] = v
        if k in ("beans", "shakes") and k in params:
            params[k] = int(params[k])
        if v in ("True", "False"):
            params[k] = v == "True"
    sec = params.get("seconds")
    if a.recipe in ("riser", "downlifter", "subdrop") and isinstance(sec, float) and not sec > 0:
        return {"ok": False, "error": "%s: seconds must be above 0, got %g" % (a.recipe, sec), "exit": 2}
    rk = getattr(a, "rng", None) or "python"
    try:
        if getattr(a, "twice", False):
            return synth_twice(a.recipe, a.sr, a.seed, rk, params)
        if getattr(a, "range", None):
            if a.range < 2:
                raise Fail("--range needs at least 2 seeds")
            return synth_range(a.recipe, a.sr, a.range, rk, params)
    except TypeError:
        raise Fail("%s: a --param has the wrong name or type, given %s; see references/routes.md" % (a.recipe, sorted(params)))
    except ValueError as e:
        raise Fail(str(e))
    if not a.out:
        raise Fail("synth needs --out")
    if getattr(a, "mp4", None) and a.takes != 1:
        raise Fail("--mp4 takes one take; drop --takes or render each seed")
    outp = Path(a.out)
    files = []
    for i in range(a.takes):
        seed = a.seed + i
        try:
            x = S.render(a.recipe, sr=a.sr, seed=seed, rng_kind=rk, **params)
        except TypeError:
            raise Fail("%s: a --param has the wrong name or type, given %s; see references/routes.md" % (a.recipe, sorted(params)))
        except ValueError as e:
            raise Fail(str(e))
        f = outp if a.takes == 1 and outp.suffix else (outp if not outp.suffix else outp.parent) / ("%s_%02d.wav" % (a.name or a.recipe, i + 1))
        A.write_wav(f, A.Audio(a.sr, [x]))
        side = {"type": "procedural", "recipe": a.recipe, "params": params, "seed": seed, "licence": "procedural", "tool": "sfxwright %s" % VERSION, "date": today(), "ai_generated": False}
        if rk != "python":
            side["rng"] = rk
        write_side(f, side)
        files.append(str(f))
    res = {"ok": True, "files": files}
    if getattr(a, "mp4", None):
        res["mp4"] = write_mp4(files[0], a.mp4, " ".join([a.recipe] + ["%s=%s" % kv for kv in sorted(params.items())] + ["seed %d" % a.seed]))
    return res


def cmd_melody(a):
    if a.check:
        tunes = []
        for f in a.check:
            d = json.loads(Path(f).read_text(encoding="utf-8"))
            if d.get("format") != ME.FORMAT:
                raise Fail("%s is not a .melody.json file" % f)
            tunes.append((Path(f).name.replace(".melody.json", ""), [n["midi"] for n in d["notes"]]))
        bad = ME.clashes(tunes)
        return {"ok": not bad, "tunes": len(tunes), "clashes": bad, "exit": 3}
    if not a.out:
        raise Fail("melody needs --out DIR (or --check FILES)")
    if a.play and a.notes:
        raise Fail("give --notes N for a seeded tune or --play for your own, not both")
    tonic = ME.parse_pitch(a.tonic)
    notes = ME.parse_play(a.play) if a.play else ME.generate(a.seed, a.notes or 6, a.mood, tonic, a.meter)
    made = ME.build(notes, a.sr, a.seed, a.instrument, a.effect, a.mood, tonic, a.bpm, a.meter, a.bloom_bars, a.tail_bars)
    spec, name, folder = made["spec"], a.name or "melody_%02d_s%d" % (len(notes), a.seed), Path(a.out)
    folder.mkdir(parents=True, exist_ok=True)
    gap = int(spec["timing_s"]["bloom_at"] * a.sr)
    both = S._mix(gap + len(made["bloom"]), (1.0, 0, made["trigger"]), (1.0, gap, made["bloom"]))
    sounds = {"trigger": made["trigger"], "bloom": made["bloom"], "preview": S._finish(both, a.sr, peak=0.7)}
    sounds.update({"note_" + k.replace("#", "s"): v for k, v in made["samples"].items()} if a.samples else {})
    files = {}
    for part, x in sounds.items():
        f = folder / ("%s_%s.wav" % (name, part))
        A.write_wav(f, A.Audio(a.sr, [x]))
        write_side(f, {"type": "procedural", "recipe": "melody", "part": part, "params": {k: spec[k] for k in ("instrument", "effect", "mood", "tonic", "bpm", "meter")},
                       "tune": " ".join("%s:%g" % (n["pitch"], n["beats"]) for n in spec["notes"]), "seed": a.seed, "licence": "procedural",
                       "tool": "sfxwright %s" % VERSION, "date": today(), "ai_generated": False})
        files[part] = f.name
    spec = dict(spec, name=name, files=files)
    doc = folder / (name + ".melody.json")
    doc.write_text(json.dumps(spec, indent=1), encoding="utf-8")
    res = {"ok": True, "melody": str(doc), "tune": " ".join("%s:%g" % (n["pitch"], n["beats"]) for n in spec["notes"]), "timing_s": spec["timing_s"],
           "files": [str(folder / f) for f in files.values()], "warnings": []}
    if spec["known_tune"]:
        res["warnings"].append("this tune holds a famous game melody note for note; change it before you ship")
    if spec["off_mode"]:
        res["warnings"].append("outside %s %s: %s; pick another --mood or --tonic so the music can follow" % (spec["tonic"][:-1], spec["mode"], ", ".join(spec["off_mode"])))
    if a.mp4:
        res["mp4"] = write_mp4(str(folder / files["preview"]), a.mp4, "%s, %d notes, %s, seed %d" % (a.instrument, len(notes), spec["effect"], a.seed))
    return res


def cmd_patch(a):
    # harvestwright: m1ckc3s-procedural-sounds https://github.com/m1ckc3s/procedural-sounds tier A 2026-12-11
    if a.action == "starters":
        out = Path(a.out or "patches")
        out.mkdir(parents=True, exist_ok=True)
        files = []
        for f in sorted((Path(__file__).resolve().parent.parent / "patches").glob("*.json")):
            (out / f.name).write_bytes(f.read_bytes())
            files.append(str(out / f.name))
        return {"ok": True, "files": files}
    if not a.patch:
        raise Fail("patch %s needs a patch file" % a.action)
    try:
        p = PT.load(a.patch)
        errs = PT.validate(p)
        if a.action == "validate":
            return {"ok": not errs, "errors": errs, "version": p.get("version")}
        if errs:
            return {"ok": False, "errors": errs}
        if a.action == "check":
            return {"ok": True, "flags": PT.check(p)}
        if a.action == "randomize":
            if not a.out:
                raise Fail("randomize needs --out (a .json file)")
            q = PT.randomize(p, seed=a.seed if a.seed is not None else 1, amount=a.amount)
            Path(a.out).write_bytes((json.dumps(q, indent=2) + "\n").encode("utf-8"))
            return {"ok": True, "file": a.out, "amount": a.amount}
        if not a.out:
            raise Fail("render needs --out (a .wav file)")
        chans, sr = PT.render(p, seed=a.seed, sr=a.sr)
    except PT.PatchError as e:
        raise Fail(str(e))
    A.write_wav(a.out, A.Audio(sr, chans))
    seed = a.seed if a.seed is not None else p.get("seed", 1)
    write_side(a.out, {"type": "procedural", "recipe": "patch", "params": {"patch": p.get("name", Path(a.patch).stem), "file": Path(a.patch).name}, "seed": seed, "licence": "procedural", "tool": "sfxwright %s" % VERSION, "date": today(), "ai_generated": False})
    res = {"ok": True, "file": a.out, "seconds": round(len(chans[0]) / sr, 3), "channels": len(chans), "flags": PT.check(p)}
    if getattr(a, "mp4", None):
        res["mp4"] = write_mp4(a.out, a.mp4, "%s  seed %s" % (p.get("name", Path(a.patch).stem), seed))
    return res


def cmd_fit(a):
    """Sample to patch: a small generative formula that sketches a recorded sound."""
    guard_edit([a.file], a.override_licence)
    p = FIT.fit(A.read_audio(a.file), name=a.name or Path(a.file).stem, refine=not a.quick, second_layer=not a.quick)
    out = Path(a.out or Path(a.file).with_suffix(".patch.json"))
    FIT.save(p, out)
    res = {"ok": True, "patch": str(out), "layers": [l["source"]["type"] for l in p["layers"]], "fit": {k: p["x-fit"][k] for k in ("band_db", "env_r", "score")}}
    if a.render:
        chans, sr = PT.render(p)
        A.write_wav(a.render, A.Audio(sr, chans))
        res["render"] = a.render
    if a.floor:
        # harvestwright: earshot-render-floor https://github.com/Leonxlnx/earshot tier - 2026-12-13
        # A patch with noise in it cannot match the sample closer than two of its own renders match each other.
        r1, sr1 = PT.render(p, seed=11)
        r2, sr2 = PT.render(p, seed=12)
        try:
            fl = A.compare(A.Audio(sr1, r1), A.Audio(sr2, r2), max_s=p["x-fit"]["measured"].get("length_s", 30.0) + 0.05)
        except A.AudioError as e:
            raise Fail("fit --floor: %s" % e)
        raw = res["fit"]["band_db"]
        res["floor"] = {"band_db": fl["band_db"], "env_r": fl["env_r"], "seeds": [11, 12]}
        res["excess_band_db"] = round(raw - fl["band_db"], 2)
        res["far_raw"] = raw > A.LIMITS["compare_band_db"]
        res["far"] = res["excess_band_db"] > A.LIMITS["compare_band_db"]
    res["note"] = "a sketch, not a copy: listen beside the sample"
    return res


def cmd_daw(a):
    if a.action == "detect":
        return {"ok": True, "apps": DAW.detect(), "note": "set SFX_AUDACITY, SFX_LMMS or SFX_ARDOUR to point at an install that was not found"}
    if not a.files:
        raise Fail("daw %s needs takes (WAV files)" % a.action)
    if a.action == "bext":
        for f in a.files:
            side = read_side(f) or {}
            desc = a.description or "; ".join("%s=%s" % (k, side[k]) for k in ("type", "recipe", "seed", "licence", "library", "author") if side.get(k) not in (None, ""))
            DAW.write_bext(f, desc or Path(f).stem, originator="sfxwright %s" % VERSION, date=today())
        return {"ok": True, "files": a.files}
    placed = DAW.lay_out(a.files, gap_s=a.gap)
    out = Path(a.out or "session")
    out.mkdir(parents=True, exist_ok=True)
    made = []
    if a.to in ("audacity", "all"):
        made.append(DAW.audacity_lof(placed, out / "takes.lof"))
        made.append(DAW.audacity_labels(placed, out / "labels.txt"))
    if a.to in ("lmms", "all"):
        made.append(DAW.lmms_project(placed, out / "takes.mmp"))
    res = {"ok": True, "files": [str(m) for m in made], "placed": [{"file": f, "start_s": round(s, 3), "seconds": round(d, 3)} for f, s, d in placed]}
    if a.action == "open":
        app = "audacity" if a.to == "all" else a.to
        target = {"audacity": [str(out / "takes.lof")], "lmms": [str(out / "takes.mmp")], "ardour": []}[app]
        try:
            res["launched"] = DAW.open_in(app, target)
        except FileNotFoundError as e:
            raise Fail(str(e))
        res["next"] = {"audacity": "File > Import > Labels, pick labels.txt", "lmms": "press play", "ardour": "Session > Import, select the takes"}[app]
    return res


def cmd_library(a):
    if a.licence not in LICENCES:
        raise Fail("licence must be one of: " + ", ".join(sorted(LICENCES)))
    made = a.type == "generated"
    if made and a.ai == "no":
        raise Fail("--type generated means that a model made the sound, so it counts as AI-made; for a sound that code made without a model use --type other")
    rec = {"type": a.type, "licence": a.licence, "library": a.library or "", "title": a.title or "", "author": a.author or "", "url": a.url or "", "date": today(), "ai_generated": made or a.ai == "yes"}
    rec.update({k: v for k, v in (("model", a.model), ("prompt", a.prompt), ("seed", a.seed)) if v is not None})
    if a.licence in ("cc-by", "cc-by-sa", "cc-by-nd", "cc-by-nc", "cc-by-nc-sa", "cc-by-nc-nd", "cc-sampling+") and not a.author:
        raise Fail("this licence needs credit: pass --author")
    for f in a.files:
        write_side(f, rec)
    res = {"ok": True, "files": a.files, "note": LICENCES[a.licence]["note"]}
    if made and not a.model:
        res["warning"] = "no --model given: the record cannot say which model or service made this, and `ship` will ask"
    return res


def cmd_register(a):
    d = load_list(a.list)
    s = find_sound(d, a.id)
    root = Path(a.list).resolve().parent
    s.setdefault("takes", [])
    added = []
    for f in a.files:
        p = Path(f).resolve()
        side = read_side(p)
        try:
            rel = p.relative_to(root).as_posix()
        except ValueError:
            rel = str(p)
        take = {"file": rel, "sha256": sha(p), "source": side["source"] if side else {"type": "unknown", "licence": "unknown"}, "processing": side.get("processing", []) if side else [], "heard": None}
        s["takes"] = [t for t in s["takes"] if t["file"] != rel] + [take]
        added.append(rel)
    if s["status"] == "planned":
        s["status"] = "rendered"
    save_list(a.list, d)
    missing = [t["file"] for t in s["takes"] if sources_of(t)[0].get("licence") == "unknown"]
    res = {"ok": True, "id": a.id, "added": added}
    if missing:
        res["warning"] = "no known licence: " + ", ".join(missing)
    return res


# ---- checks ----

def seam_for(path, audio):
    """musicwright's seam score when it is installed, a small own version otherwise."""
    mw = find_mw()
    if mw:
        import subprocess
        try:
            r = subprocess.run([sys.executable, str(mw), "seam", str(path)], capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
            row = json.loads(r.stdout)["files"][0]
            for k in ("seam", "ratio", "score", "jump_ratio", "seam_ratio"):
                if isinstance(row.get(k), (int, float)):
                    return round(float(row[k]), 2), "mw.py"
        except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError):
            pass
    return A.seam_ratio(audio), "own"


def cmd_check(a):
    rows = []
    want = {}
    if a.list:
        d = load_list(a.list)
        root = Path(a.list).resolve().parent
        files = []
        for s in d["sounds"]:
            if a.id and s["id"] != a.id:
                continue
            for t in s.get("takes", []):
                files.append(str(root / t["file"]))
                want[files[-1]] = s
    else:
        files = a.files
    if not files:
        raise Fail("nothing to check")
    key = None
    if a.key:
        try:
            key = A.key_pitch_classes(a.key)
        except ValueError as e:
            raise Fail(str(e))
    for f in files:
        au = A.read_audio(f)
        m = A.measure(au)
        s = want.get(f, {})
        loop = a.loop or s.get("kind") in ("loop",)
        seam = None
        if loop and not m.get("silent"):
            seam, via = seam_for(f, au)
            m["seam"], m["seam_via"] = seam, via
            m["seam_spectral"] = A.seam_spectral(au)
        length = a.seconds or (s.get("length_s") if s.get("kind") in ("one-shot", "ui", "stinger") else None)
        flags = A.flag(m, want_seconds=length, waive=tuple((a.waive or "").split(",")), loop=loop, seam=seam, spectral=m.get("seam_spectral"))
        if a.mono or s.get("spatial") == "3D":
            m["mono_loss_db"] = A.mono_loss(au)
            if m["mono_loss_db"] > A.LIMITS["mono_loss_db"]:
                flags = flags + ["MONO_LOSS"]
            if s.get("spatial") == "3D" and len(au.channels) > 1:
                flags = flags + ["STEREO_3D"]
        if a.tone_match:
            m["tone_gaps_db"], extra = tone_match(f, a.tone_match)
            flags = flags + extra
        if len(au.channels) > 1 and not m.get("silent"):
            lag = A.channel_lag(au)
            if lag:
                m["channel_lag_ms"], m["channel_lag_corr"] = lag["lag_ms"], lag["corr"]
                if abs(lag["lag_ms"]) > A.LIMITS["haas_echo_ms"] and lag["corr"] > A.LIMITS["haas_corr"]:
                    flags = flags + ["HAAS_ECHO"]
        if a.noise and not m.get("silent"):
            npd = A.noise_period(au.mono(), au.sr)
            m["noise_period_corr"], m["noise_period_s"] = npd["corr"], npd["lag_s"]
            if npd["corr"] > A.LIMITS["noise_period"]:
                flags = flags + ["NOISE_PERIOD"]
        if key and not m.get("silent"):
            peaks = A.tonal_peaks(au.mono(), au.sr)
            m["key"] = key[0]
            m["tonal"] = [{k: p[k] for k in ("note", "hz", "cents", "level_db")} for p in peaks[:4]]
            m["off_key"] = A.key_fit(peaks, key[1], A.LIMITS["key_cents"])
            if m["off_key"]:
                flags = flags + ["OFF_KEY"]
        flags = [x for x in flags if x not in (a.waive or "").split(",")]
        rows.append({"file": Path(f).name, "flags": flags, **({} if not a.json else {"readings": m}), **({} if a.json else {"m": m})})
    bad = sum(1 for r in rows if r["flags"])
    if a.json:
        return {"ok": True, "files": rows, "flagged": bad, "note": "flags mean listen; they are not verdicts"}
    for r in rows:
        m = r["m"]
        if m.get("silent"):
            print("%s  SILENT" % r["file"])
            continue
        print("%s  %.3fs sound %.3fs peak %.1f rms %.1f attack %.0fms tail %.2fs floor %.0f click %.1f%s  %s" % (
            r["file"], m["seconds"], m["sound_s"], m["peak_db"], m["rms_db"], m["attack_ms"], m["tail_s"], m["floor_db"], m["click"]["ratio"],
            " seam %.1f" % m["seam"] if "seam" in m else "", ",".join(r["flags"]) or "ok"))
        if "key" in m:
            heard = ", ".join("%s%+.0fc" % (p["note"], p["cents"]) for p in m["tonal"]) or "no steady pitch"
            fixes = "; ".join("%s: edit --op pitch --value %.2f, or a bell cut at %.0f Hz" % (o["note"], o["shift_st"], o["hz"]) for o in m["off_key"])
            print("  key %s: %s%s" % (m["key"], heard, "  off key, " + fixes if fixes else ""))
    print("%d of %d flagged; a flag means listen, not reject" % (bad, len(rows)))
    return None


def _bands(mono, sr, size=2048, nb=16):
    m = A.magnitudes(mono, size)
    edges = [int(1 + (len(m) - 2) * (i / nb) ** 2.2) for i in range(nb + 1)]
    return [math.log(sum(m[edges[i]:max(edges[i + 1], edges[i] + 1)]) + 1e-6) for i in range(nb)]


def _down(mono, sr, target=11025):
    k = max(1, sr // target)
    return [sum(mono[i:i + k]) / k for i in range(0, len(mono), k)]


def best_corr(a, b, size=8192):
    """Peak normalised cross-correlation at the best lag, over the first second at low rate."""
    a, b = a[:size // 2], b[:size // 2]
    ea, eb = math.sqrt(sum(v * v for v in a)), math.sqrt(sum(v * v for v in b))
    if ea <= 0 or eb <= 0:
        return 0.0
    fa = A.fft(a + [0.0] * (size - len(a)))
    fb = A.fft(b + [0.0] * (size - len(b)))
    # Inverse FFT through the conjugate.
    prod = [x * y.conjugate() for x, y in zip(fa, fb)]
    inv = A.fft([p.conjugate() for p in prod])
    return max(abs(c.real) for c in inv) / size / (ea * eb)


def cmd_set(a):
    files = a.files
    if len(files) == 1 and Path(files[0]).is_dir():
        files = sorted(str(p) for p in Path(files[0]).iterdir() if p.suffix.lower() in (".wav", ".flac", ".ogg", ".mp3"))
    if len(files) < 2:
        raise Fail("a set needs at least two files")
    items = []
    for f in files:
        au = A.read_audio(f)
        mono = au.mono()
        m = A.measure(au)
        ip = int(m.get("peak_s", 0) * au.sr)
        start = max(0, ip - int(0.01 * au.sr))
        items.append({"file": Path(f).name, "m": m, "low": _down(mono[start:], au.sr), "attack": _bands(mono[start:start + int(0.05 * au.sr)], au.sr),
                      "rest": _bands(mono[start + int(0.05 * au.sr):], au.sr)})
    pairs = []
    dup = []
    for x, y in itertools.combinations(items, 2):
        c = best_corr(x["low"], y["low"])
        da = math.sqrt(sum((p - q) ** 2 for p, q in zip(x["attack"], y["attack"])) / 16)
        dr = math.sqrt(sum((p - q) ** 2 for p, q in zip(x["rest"], y["rest"])) / 16)
        pairs.append({"a": x["file"], "b": y["file"], "corr": round(c, 3), "attack_dist": round(da, 2), "rest_dist": round(dr, 2)})
        if c > A.LIMITS.get("dup_corr", 0.98):
            dup.append([x["file"], y["file"]])
    outliers = []
    for name, get in (("length", lambda m: math.log(max(m["sound_s"], 1e-3))), ("level", lambda m: m["rms_db"] / 8.7), ("brightness", lambda m: math.log(max(m["centroid_hz"] or 1, 1)))):
        vals = [get(i["m"]) for i in items if not i["m"].get("silent")]
        med = A.median(vals)
        mad = A.median([abs(v - med) for v in vals]) or 0.05
        for i in items:
            if not i["m"].get("silent") and abs(get(i["m"]) - med) > 3 * max(mad, 0.1):
                outliers.append({"file": i["file"], "by": name})
    peaks = [i["m"]["peak_db"] for i in items if not i["m"].get("silent")]
    rms = [i["m"]["rms_db"] for i in items if not i["m"].get("silent")]
    flags = []
    if dup:
        flags.append("NEAR_DUPLICATES")
    if outliers:
        flags.append("OUTLIERS")
    if max(rms) - min(rms) > 3:
        flags.append("LEVEL_SPREAD")
    force = None
    if getattr(a, "force", False):
        # Louder should be brighter: a force axis that only turns up the gain sounds like one hit at different volumes (Boulanger ed., Csound Book ch. 6).
        live = sorted((i["m"] for i in items if not i["m"].get("silent")), key=lambda m: m["rms_db"])
        third = max(1, len(live) // 3)
        soft = A.median([m["centroid_hz"] or 1 for m in live[:third]])
        loud = A.median([m["centroid_hz"] or 1 for m in live[-third:]])
        lvl = A.median([m["rms_db"] for m in live[-third:]]) - A.median([m["rms_db"] for m in live[:third]])
        force = {"level_rise_db": round(lvl, 2), "centroid_ratio": round(loud / soft, 3)}
        if lvl >= 3 and loud < soft * 1.05:
            flags.append("FORCE_GAIN_ONLY")
    return {"ok": True, "files": len(items), "flags": flags, "near_duplicates": dup, "outliers": outliers,
            "peak_spread_db": round(max(peaks) - min(peaks), 2), "rms_spread_db": round(max(rms) - min(rms), 2),
            "corr_max": max(p["corr"] for p in pairs), "corr_median": round(A.median([p["corr"] for p in pairs]), 3),
            "attack_dist_median": round(A.median([p["attack_dist"] for p in pairs]), 2), **({"force": force} if force else {}), "note": "heuristic; a blind listen decides whether a set machine-guns"}


def cmd_timing(a):
    au = A.read_audio(a.file)
    mono = au.mono()
    t = A.onsets(mono, au.sr)
    if len(t) < 3:
        return {"ok": True, "onsets": t, "flags": [], "note": "too few onsets to judge"}
    gaps = [q - p for p, q in zip(t, t[1:])]
    mean = sum(gaps) / len(gaps)
    cv = math.sqrt(sum((g - mean) ** 2 for g in gaps) / len(gaps)) / mean if mean else 0
    hits = [_down(mono[int(x * au.sr):int(x * au.sr) + int(0.2 * au.sr)], au.sr) for x in t[:12]]
    cs = [best_corr(p, q) for p, q in zip(hits, hits[1:])]
    flags = []
    if cv < A.LIMITS.get("timing_cv", 0.03):
        flags.append("TOO_EVEN")
    if cs and A.median(cs) > A.LIMITS.get("dup_corr", 0.98):
        flags.append("SAME_SAMPLE")
    return {"ok": True, "onsets": len(t), "mean_gap_s": round(mean, 3), "gap_cv": round(cv, 3), "neighbour_corr_median": round(A.median(cs), 3) if cs else None, "flags": flags}


# harvestwright: pe-sfx-category https://www.production-expert.com/production-expert-1/category/Sound+Effects tier - 2026-12-15
# Search a library by sound: rank files (and, with --segments, the takes inside long recordings) by how close their
# level-free print is to a query sound. The query can be any take, a rendered sketch or a vocal imitation.
FIND_EXT = (".wav", ".flac", ".ogg", ".mp3", ".aif", ".aiff")


def _level_runs(lv, a, b, on, off, need):
    """(start, end) frame ranges of lv[a:b] that rise over `on` and last until `need` frames in a row lie under `off`."""
    runs, start, quiet = [], None, 0
    for i in range(a, b):
        if start is None:
            if lv[i] > on:
                start, quiet = i, 0
                while start > a and lv[start - 1] > off:  # walk back over a slow attack
                    start -= 1
        elif lv[i] < off:
            quiet += 1
            if quiet >= need:
                runs.append((start, i - quiet + 1))
                start = None
        else:
            quiet = 0
    if start is not None:
        runs.append((start, b - quiet))
    return runs


def _is_new_take(lv, i, need):
    """True when the onset at frame i is a new sound in the ring of the last one, not the grain of a rumble or a crackle:
    it tops the loudest of the `need` frames before it by 10 dB, by 6 dB with a 5 dB higher mean over 10 frames, or by
    3 dB when the 20 frames before it ran smooth (a bell, a tone, a whoosh: under 1.6 dB from frame to frame)."""
    rise = max(lv[i:i + 4]) - max(lv[i - need:i])
    after, before, held = lv[i:i + 10], lv[i - 10:i], lv[i - 20:i]
    rough = sum(abs(u - v) for u, v in zip(held, held[1:])) / (len(held) - 1)
    return rise >= 10 or (rise >= 6 and sum(after) / len(after) - sum(before) / len(before) >= 5) or (rise >= 3 and rough < 1.6)


def _shows_noise(lv, a, runs):
    """True when a stretch that starts at frame a has a steady wait of 15 frames or more before one of its runs. Room
    noise is there before an attack or between takes; the held tail of a take is not, and a swell does not stand still."""
    for start, end in runs:
        gap = lv[a:start]
        half = len(gap) // 2
        if len(gap) >= 15 and abs(A.median(gap[half:]) - A.median(gap[:half])) <= 3:
            return True
        a = end
    return False


def _takes(mono, sr, max_s, frame_ms=10.0, bridge_ms=60.0):
    """(start_s, end_s) per take: where the level stands clear of the reel's own noise floor, so a take ends when its
    sound has died and the gap noise is left out. Quiet dips shorter than bridge_ms stay inside one take (a burst of
    crackles is one take); inside a long sound a new take starts only at an onset that _is_new_take accepts. Digital
    silence is no noise floor: the floor is read in each stretch between such silences."""
    hop = max(1, int(sr * frame_ms / 1000))
    lv = [A.db(max(1e-6, math.sqrt(sum(v * v for v in mono[i:i + hop]) / hop))) for i in range(0, len(mono) - hop + 1, hop)]
    if len(lv) < 4:
        return []
    need, top = math.ceil(bridge_ms / frame_ms), max(lv)
    onset = A.onsets(mono, sr)
    stretches = _level_runs(lv, 0, len(lv), -90.0, -90.0, need)  # -90 dBFS: under one 16-bit step
    regions = []
    for a, b in stretches:
        srt = sorted(lv[a:b])
        floor = srt[len(srt) // 10]
        if (a, b) == (0, len(lv)):
            if top - floor < 15:  # no quiet gaps to cut at: fall back to the onsets
                return [(s, min(e, s + max_s)) for s, e in zip(onset, onset[1:] + [len(mono) / sr])]
        runs = _level_runs(lv, a, b, floor + max(10.0, (top - floor) * 0.3), floor + 6.0, need)
        if (a, b) != (0, len(lv)) and (srt[-1] - floor < 20 or not _shows_noise(lv, a, runs)):
            runs = [(a, b)]  # no room noise in this stretch: silence on both sides already bounds the take
        regions += runs
    out = []
    for a, b in regions:
        s, e = a * hop / sr, b * hop / sr
        cuts = [t for t in onset if s + 0.25 <= t <= e - 0.1 and _is_new_take(lv, round(t * sr / hop), need)]
        for x, y in zip([s] + cuts, cuts + [e]):
            out.append((x, min(y, x + max_s)))
    return out


def _find_items(path, sr, mono, segments, over_s, max_s):
    """(start_s, end_s, print) for a whole file, or for each take inside it when segments is set and it is long."""
    if segments and len(mono) > over_s * sr:
        t = _takes(mono, sr, max_s)
        if len(t) >= 2:
            out = []
            for s, e in t:
                p = A.sound_print(mono[int(s * sr):int(e * sr)], sr)
                if p:
                    out.append((round(s, 3), round(e, 3), p))
            if out:
                return out
    p = A.sound_print(mono, sr)
    return [(0.0, round(len(mono) / sr, 3), p)] if p else []


def cmd_find(a):
    q = A.read_audio(a.query)
    qp = A.sound_print(q.mono(), q.sr)
    if qp is None:
        raise Fail("find: the query is silent")
    qpath = Path(a.query).resolve()
    files = []
    for root in a.library:
        r = Path(root)
        if r.is_dir():
            files += sorted(p for p in (r.rglob("*") if not a.flat else r.iterdir()) if p.suffix.lower() in FIND_EXT)
        elif r.is_file():
            files.append(r)
        else:
            raise Fail("find: no such file or folder: %s" % root)
    files = [f for f in files if f.resolve() != qpath][:a.max_files]
    if not files:
        raise Fail("find: no audio files to search")
    hits, skipped = [], []
    for f in files:
        try:
            au = A.read_audio(f)
        except A.AudioError as e:
            skipped.append("%s: %s" % (f, e))
            continue
        for s, e, p in _find_items(f, au.sr, au.mono(), a.segments, a.segment_over, a.segment_max):
            d = A.print_distance(qp, p, a.env_weight)
            hits.append(dict({"file": str(f), "start_s": s, "end_s": e}, **d, seconds=p["seconds"], centroid_hz=p["centroid_hz"], flatness=p["flatness"]))
    hits.sort(key=lambda h: h["distance"])
    return {"ok": True, "query": a.query, "query_print": {k: qp[k] for k in ("seconds", "centroid_hz", "flatness")},
            "searched_files": len(files), "searched_items": len(hits), "hits": hits[:a.top], "skipped": skipped[:20],
            "note": "ranked by measured likeness of spectrum and envelope, not by name or tags; listen before using, and each file's own licence still decides"}


# harvestwright: kevintngo-audio https://github.com/kevintngo/lumenwake tier - 2026-11-28
def cmd_compare(a):
    """Reference against a re-encoded or re-synthesized copy; the flags are hints to listen, never a verdict."""
    test = A.read_audio(a.test)
    r = A.compare(A.read_audio(a.ref), test, floor_db=a.floor, max_s=a.seconds)
    band, env_short = r["band_db"], A.LIMITS["compare_env_r"] - r["env_r"]
    extra = {}
    if a.model_floor:
        # harvestwright: earshot-render-floor https://github.com/Leonxlnx/earshot tier - 2026-12-13
        # Model floor: the same metrics between two renders of the same model with different seeds. Only the gap
        # above that floor is error the model could fix; the flags read the gap when a floor is given.
        fl = A.compare(test, A.read_audio(a.model_floor), floor_db=a.floor, max_s=a.seconds)
        extra = {"model_floor": {"file": a.model_floor, "band_db": fl["band_db"], "env_r": fl["env_r"]},
                 "excess_band_db": round(r["band_db"] - fl["band_db"], 2), "excess_env_r": round(fl["env_r"] - r["env_r"], 3)}
        band = extra["excess_band_db"]
        env_short = extra["excess_env_r"] - (1 - A.LIMITS["compare_env_r"])
    flags = []
    if band > A.LIMITS["compare_band_db"]:
        flags.append("FAR")
    if env_short > 0:
        flags.append("ENV_DRIFT")
    return dict({"ok": True, "ref": a.ref, "test": a.test}, flags=flags, **dict(r, **extra))


# harvestwright: earshot-placement-mixes https://github.com/Leonxlnx/earshot tier - 2026-12-13
# Ground truth for the onset detector, written fresh from our notes: one-shots laid over a bed at known times and
# known SNR, then recall per SNR band, precision and timing error. Tune on some seeds, judge on a seed kept aside.
def _first_onset(m, sr, rel_db=-30.0):
    top = max((abs(v) for v in m), default=0.0)
    th = top * 10 ** (rel_db / 20)
    return next((k for k, v in enumerate(m) if abs(v) > th), 0)


def cmd_mixtest(a):
    hits = sorted(Path(a.hits).glob("*.wav")) if Path(a.hits).is_dir() else [Path(a.hits)]
    if not hits:
        raise Fail("mixtest: no .wav in %s" % a.hits)
    bed_au = A.read_audio(a.bed)
    sr = bed_au.sr
    shots = []
    for h in hits:
        au = A.read_audio(h)
        m = au.mono() if au.sr == sr else resample_linear(au.mono(), au.sr / sr)
        shots.append((h.name, m))
    snrs = [float(v) for v in a.snr.split(",")]
    rng = random.Random("mixtest:%s" % a.seed)
    gap = max(a.gap, max(len(m) for _, m in shots) / sr * 0.5)
    total = int((a.count * gap + 1.0) * sr)
    bed = bed_au.mono()
    bed = [bed[i % len(bed)] for i in range(total)]  # loop a short bed
    btop = max(abs(v) for v in bed) or 1.0
    mix = [v * 0.25 / btop for v in bed]
    bed_only = list(mix)
    truth, t = [], 0.5
    for k in range(a.count):
        name, m = shots[rng.randrange(len(shots))]
        snr = snrs[k % len(snrs)]
        start = int((t + rng.uniform(0, gap * 0.4)) * sr)
        on = _first_onset(m, sr)
        # SNR: the hit's loudest 50 ms against the bed's level over the same stretch of the mix
        span = bed_only[start:start + max(len(m), int(0.05 * sr))]
        bed_db = A.db(math.sqrt(sum(v * v for v in span) / max(1, len(span))))
        g = A.undb(bed_db + snr - A.win_db(m, sr))
        for i, v in enumerate(m):
            if start + i < total:
                mix[start + i] += g * v
        truth.append({"t": round((start + on) / sr, 4), "snr_db": snr, "file": name})
        t += gap
    top = max(abs(v) for v in mix) or 1.0
    if top > 0.9:
        mix = [v * 0.9 / top for v in mix]
    d = Path(a.out)
    d.mkdir(parents=True, exist_ok=True)
    A.write_wav(d / "mix.wav", A.Audio(sr, [mix]))
    (d / "truth.json").write_bytes(json.dumps({"seed": a.seed, "sr": sr, "bed": str(a.bed), "hits": truth}, indent=1).encode())
    return {"ok": True, "mix": str(d / "mix.wav"), "truth": str(d / "truth.json"), "hits": len(truth), "seconds": round(total / sr, 2)}


def score_onsets(found, truth, tol_s):
    """Greedy nearest match inside tol_s. Returns recall overall and per SNR band, precision and timing error."""
    used, errs, per = set(), [], {}
    for h in sorted(truth, key=lambda h: h["t"]):
        best = None
        for j, f in enumerate(found):
            if j not in used and abs(f - h["t"]) <= tol_s and (best is None or abs(f - h["t"]) < abs(found[best] - h["t"])):
                best = j
        band = per.setdefault(str(h.get("snr_db")), [0, 0])
        band[1] += 1
        if best is not None:
            used.add(best)
            band[0] += 1
            errs.append((found[best] - h["t"]) * 1000)
    ab = sorted(abs(e) for e in errs)
    return {"recall": round(len(errs) / max(1, len(truth)), 3),
            "recall_by_snr": {k: round(v[0] / v[1], 3) for k, v in sorted(per.items(), key=lambda kv: float(kv[0]))},
            "precision": round(len(used) / max(1, len(found)), 3), "found": len(found), "truth": len(truth),
            "timing_ms_median": round(A.median(ab), 1) if ab else None,
            "timing_ms_p90": round(A.percentile(ab, 90), 1) if ab else None}


def cmd_onsets(a):
    au = A.read_audio(a.file)
    found = A.onsets(au.mono(), au.sr, a.merge_ms, a.rise_db)
    if not a.truth:
        return {"ok": True, "onsets": found}
    if not Path(a.truth).is_file():
        raise Fail("onsets --truth: no such file %s" % a.truth)
    truth = json.loads(Path(a.truth).read_text(encoding="utf-8"))
    truth = truth["hits"] if isinstance(truth, dict) else truth
    return dict({"ok": True, "file": a.file, "tol_ms": a.tol_ms, "merge_ms": a.merge_ms, "rise_db": a.rise_db}, **score_onsets(found, truth, a.tol_ms / 1000))


def cmd_degrade(a):
    au = A.read_audio(a.input)
    n = au.n
    rng = random.Random(a.seed)
    ch = [list(c) for c in au.channels]
    if a.fault == "click":
        i = int(a.at * au.sr) if a.at is not None else rng.randrange(n // 3, n * 2 // 3)
        for c in ch:
            c[i] += a.amount if a.amount is not None else 0.5
    elif a.fault == "dc":
        v = a.amount if a.amount is not None else 0.01
        ch = [[s + v for s in c] for c in ch]
    elif a.fault == "clip":
        k = A.undb(a.amount if a.amount is not None else 12.0)
        top = max(abs(s) for c in ch for s in c) or 1.0
        lim = top * 0.99 if top < 0.99 else 0.99
        ch = [[max(-lim, min(lim, s * k)) for s in c] for c in ch]
    elif a.fault == "cut-head":
        i = max((c.index(max(c, key=abs)) for c in ch), default=0)
        i = max(0, i - int(0.0005 * au.sr))
        ch = [c[i:] for c in ch]
    elif a.fault == "cut-tail":
        keep = int(n * (a.amount if a.amount is not None else 0.4))
        ch = [c[:keep] for c in ch]
    elif a.fault == "seam":
        v = a.amount if a.amount is not None else 0.3
        ch = [[s + v * i / n for i, s in enumerate(c)] for c in ch]  # a ramp: the end no longer meets the start
    elif a.fault == "noise":
        k = A.undb(a.amount if a.amount is not None else -45.0)
        ch = [[s + k * rng.uniform(-1, 1) for s in c] for c in ch]
    elif a.fault == "pad":
        pad = [0.0] * int((a.amount if a.amount is not None else 1.0) * au.sr)
        ch = [pad + c + pad for c in ch]
    A.write_wav(a.out, A.Audio(au.sr, ch))
    return {"ok": True, "out": a.out, "fault": a.fault}


# ---- edits ----

def resample_linear(x, ratio):
    """Varispeed: pitch and length move together, with no phase artifacts."""
    n = int(len(x) / ratio)
    o = []
    for i in range(n):
        p = i * ratio
        j = int(p)
        f = p - j
        o.append(x[j] * (1 - f) + (x[j + 1] if j + 1 < len(x) else 0.0) * f)
    return o


def fade(ch, sr, in_ms, out_ms):
    n = len(ch)
    a, b = int(in_ms * sr / 1000), int(out_ms * sr / 1000)
    for i in range(min(a, n)):
        ch[i] *= i / a
    for i in range(min(b, n)):
        ch[n - 1 - i] *= i / b
    return ch


def remove_dc(c):
    mean = sum(c) / len(c)
    return [s - mean for s in c]


def tidy(au, head_db=-50.0, tail_db=-60.0, keep_ms=2.0, out_ms=10.0):
    """Remove DC, trim silence at both ends, fade so both ends reach exact zero."""
    chans = [remove_dc(c) for c in au.channels]
    peak = max(max(abs(s) for s in c) for c in chans) or 1.0
    hi, lo = peak * A.undb(head_db), peak * A.undb(tail_db)
    mono = [max(abs(c[i]) for c in chans) for i in range(au.n)]
    start = next((i for i, v in enumerate(mono) if v >= hi), 0)
    end = au.n
    while end > start + 1 and mono[end - 1] < lo:
        end -= 1
    start = max(0, start - int(keep_ms * au.sr / 1000))
    out = [fade(c[start:end], au.sr, min(keep_ms, 1.0), out_ms) for c in chans]
    return A.Audio(au.sr, out)


# harvestwright: envato-ai-sound https://elements.envato.com/learn/c/ai-creativity/ai-sound-generation blog - 2026-12-15
# (EQ steps from its UI sound design post: cut rumble under about 200 Hz, soften a tap's 3 to 6 kHz.)
EQ_OPS = ("highpass", "lowpass", "bell")


def eq_coeffs(kind, hz, q, gain_db, sr):
    """Second-order filter coefficients from the RBJ Audio EQ Cookbook (Bristow-Johnson): b0, b1, b2, a1, a2 over a0."""
    w = 2 * math.pi * hz / sr
    cw, alpha = math.cos(w), math.sin(w) / (2 * q)
    if kind == "bell":
        g = 10 ** (gain_db / 40.0)
        b, a = (1 + alpha * g, -2 * cw, 1 - alpha * g), (1 + alpha / g, -2 * cw, 1 - alpha / g)
    else:
        edge = (1 - cw) / 2 if kind == "lowpass" else (1 + cw) / 2
        b = (edge, (1 - cw) if kind == "lowpass" else -(1 + cw), edge)
        a = (1 + alpha, -2 * cw, 1 - alpha)
    return b[0] / a[0], b[1] / a[0], b[2] / a[0], a[1] / a[0], a[2] / a[0]


def eq(au, kind, hz, q=0.7071, gain_db=0.0, stages=1):
    """Run a high-pass, low-pass or bell filter over every channel, `stages` times in series (two stages: 24 dB per octave, -6 dB at the corner)."""
    if kind not in EQ_OPS:
        raise Fail("eq kind is one of %s" % ", ".join(EQ_OPS))
    if not hz or not 10 <= hz < au.sr * 0.45:
        raise Fail("--hz is 10 Hz up to 45%% of the sample rate (%d Hz here)" % int(au.sr * 0.45))
    if q <= 0 or stages < 1 or stages > 4:
        raise Fail("--q is above 0 and --stages is 1 to 4")
    b0, b1, b2, a1, a2 = eq_coeffs(kind, hz, q, gain_db, au.sr)
    out = []
    for c in au.channels:
        y = list(c)
        for _ in range(stages):
            x1 = x2 = y1 = y2 = 0.0
            z = []
            for x in y:
                v = b0 * x + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
                x2, x1, y2, y1 = x1, x, y1, v
                z.append(v)
            y = z
        out.append(y)
    return A.Audio(au.sr, out)


def gain_computer(x_db, thresh_db, ratio, knee_db=0.0):
    """Static curve: dB of gain reduction (>= 0) for an input level in dB; a soft knee of knee_db spreads the bend
    over thresh +- knee/2 with a quadratic, so the curve has no kink at the threshold."""
    over = x_db - thresh_db
    slope = 1 - 1 / ratio
    if knee_db > 0 and abs(over) <= knee_db / 2:
        return slope * (over + knee_db / 2) ** 2 / (2 * knee_db)
    return slope * over if over > 0 else 0.0


def compress(au, thresh_db=-6.0, ratio=6.0, attack_ms=5.0, release_ms=120.0, knee_db=0.0, makeup_db=0.0):
    """Master bus compressor, log-domain feed-forward: the peak across channels goes to dB, the gain computer gives
    the reduction, and the reduction itself is smoothed (attack while it grows, release while it shrinks). Smoothing
    the reduction rather than the linear level makes release time the same however hard it compressed and removes
    the attack lag of a level follower placed before the threshold (Reiss and McPherson, Audio Effects ch. 6)."""
    ka = math.exp(-1000.0 / (attack_ms * au.sr))
    kr = math.exp(-1000.0 / (release_ms * au.sr))
    gr, gains = 0.0, []
    for i in range(au.n):
        v = max(abs(c[i]) for c in au.channels)
        target = gain_computer(20 * math.log10(v), thresh_db, ratio, knee_db) if v > 1e-9 else 0.0
        k = ka if target > gr else kr
        gr = k * gr + (1 - k) * target
        gains.append(A.undb(makeup_db - gr))
    return A.Audio(au.sr, [[s * g for s, g in zip(c, gains)] for c in au.channels])


def _rms(chs):
    n = sum(len(c) for c in chs)
    return math.sqrt(sum(v * v for c in chs for v in c) / n) if n else 0.0


def convolve(inp, ir, outp, mix, wet_db=0.0):
    """Convolve with an IR, level-matched: the wet signal is scaled to the dry RMS (plus wet_db), then mixed.
    ffmpeg afir's default irnorm=1 rescales the IR and left the wet path about 43 dB down, so the IR goes in raw
    (irnorm=-1, gtype=none) and the level is set here."""
    import tempfile
    dry = A.read_audio(inp)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "wet.wav"
        # afir stops at the input's end, which cut the reverb tail; pad the input by the IR's length first (Wilson, Make: Analog Synthesizers ch. 7).
        pad = A.read_audio(ir).seconds
        A.run_ffmpeg(["-i", str(inp), "-i", str(ir), "-filter_complex", "[0:a]apad=pad_dur=%.4f[d];[d][1:a]afir=dry=1:wet=1:irnorm=-1:gtype=none" % pad, "-c:a", "pcm_f32le", str(tmp)])
        wet = A.read_audio(tmp)
    n = max(dry.n, wet.n)
    nch = max(len(dry.channels), len(wet.channels))
    d = [list(dry.channels[i % len(dry.channels)]) + [0.0] * (n - dry.n) for i in range(nch)]
    w = [list(wet.channels[i % len(wet.channels)]) + [0.0] * (n - wet.n) for i in range(nch)]
    rd, rw = _rms(d), _rms(w)
    k = (rd / rw) * A.undb(wet_db) if rw > 1e-12 else 0.0
    out = [[(1 - mix) * x + mix * k * y for x, y in zip(dc, wc)] for dc, wc in zip(d, w)]
    pk = max((abs(v) for c in out for v in c), default=0.0)
    if pk > 0.999:
        g = A.undb(-1.0) / pk
        out = [[v * g for v in c] for c in out]
    A.write_wav(outp, A.Audio(dry.sr, out))


def cmd_edit(a):
    guard_edit([a.input], a.override_licence)
    outp = Path(a.out)
    step = {"op": a.op, "value": a.value, "date": today()}
    if a.op in ("stretch", "convolve"):
        if a.op == "stretch":
            if not a.value or not 0.25 <= a.value <= 4:
                raise Fail("--value is the speed factor, 0.25 to 4; above 1 is shorter")
            chain = []
            v = a.value
            while v > 2:
                chain.append("atempo=2")
                v /= 2
            while v < 0.5:
                chain.append("atempo=0.5")
                v *= 2
            chain.append("atempo=%g" % v)
            A.run_ffmpeg(["-i", a.input, "-filter:a", ",".join(chain), "-c:a", "pcm_s24le", str(outp)])
        else:
            if not a.ir:
                raise Fail("convolve needs --ir, an impulse response whose licence you know")
            mix = a.value if a.value is not None else 0.3
            convolve(a.input, a.ir, outp, mix, a.wet_db)
            step["ir"] = Path(a.ir).name
            step["wet_db"] = a.wet_db
        warn = "stretch on an impact smears the attack; prefer pitch (varispeed)" if a.op == "stretch" else None
    else:
        au = A.read_audio(a.input)
        warn = None
        if a.op == "tidy":
            au = tidy(au)
        elif a.op == "trim":
            lo, hi = int((a.start or 0) * au.sr), int((a.end or au.seconds) * au.sr)
            au = A.Audio(au.sr, [c[lo:hi] for c in au.channels])
        elif a.op == "fade":
            au = A.Audio(au.sr, [fade(list(c), au.sr, a.fade_in, a.fade_out) for c in au.channels])
        elif a.op == "gain":
            k = A.undb(a.value or 0.0)
            au = A.Audio(au.sr, [[s * k for s in c] for c in au.channels])
        elif a.op == "peak":
            top = max(max(abs(s) for s in c) for c in au.channels) or 1.0
            k = A.undb(a.value if a.value is not None else -3.0) / top
            au = A.Audio(au.sr, [[s * k for s in c] for c in au.channels])
        elif a.op == "compress":
            if a.ratio < 1:
                raise Fail("--ratio is 1 or more")
            au = compress(au, a.value if a.value is not None else -6.0, a.ratio, knee_db=a.knee, makeup_db=a.makeup)
            step.update(ratio=a.ratio, knee=a.knee, makeup=a.makeup)
        elif a.op == "softclip":
            # Linear near zero, rounder above: tanh at --value dB of drive, scaled back to the input peak (Boulanger ed., Csound Book ch. 29-30).
            g = A.undb(a.value if a.value is not None else 6.0)
            top = max(max(abs(s) for s in c) for c in au.channels) or 1.0
            k = top / math.tanh(g * top)
            au = A.Audio(au.sr, [[k * math.tanh(g * s) for s in c] for c in au.channels])
        elif a.op in EQ_OPS:
            if a.op == "bell" and a.value is None:
                raise Fail("bell needs --value, the gain in dB at --hz (below 0 cuts)")
            au = eq(au, a.op, a.hz, a.q if a.q is not None else (1.0 if a.op == "bell" else 0.7071), a.value or 0.0, a.stages)
            step.update({"hz": a.hz, "q": a.q, "stages": a.stages})
        elif a.op == "reverse":
            au = A.Audio(au.sr, [c[::-1] for c in au.channels])
        elif a.op == "dc":
            au = A.Audio(au.sr, [remove_dc(c) for c in au.channels])
        elif a.op == "pitch":
            if a.value is None:
                raise Fail("--value is semitones")
            r = 2 ** (a.value / 12)
            au = A.Audio(au.sr, [resample_linear(c, r) for c in au.channels])
            step["route"] = "varispeed"
    A.write_wav(outp, au) if a.op not in ("stretch", "convolve") else None
    derive(outp, [a.input], step)
    res = {"ok": True, "out": str(outp), "route": step.get("route", a.op)}
    if warn:
        res["warning"] = warn
    au2 = A.read_audio(outp)
    res["flags"] = A.flag(A.measure(au2))
    return res


def recipe_layers(au, recipe):
    """Layers from one sound, from the books' recipes: `bigger` 100, 80, 50% speed; `pitch` 0, -3, -6, -9 semitones; `offset` six rotated copies of a bed."""
    if recipe == "offset":
        return [A.Audio(au.sr, [c[len(c) * i // 6:] + c[:len(c) * i // 6] for c in au.channels]) for i in range(6)]
    speeds = {"bigger": (1.0, 0.8, 0.5), "pitch": tuple(2 ** (-st / 12) for st in (0, 3, 6, 9))}[recipe]
    return [A.Audio(au.sr, [resample_linear(c, v) for c in au.channels]) if v != 1.0 else au for v in speeds]


def cmd_layer(a):
    guard_edit(a.files, a.override_licence)
    parts = [A.read_audio(f) for f in a.files]
    if a.recipe:
        if len(parts) != 1:
            raise Fail("--recipe builds layers from one file")
        parts = recipe_layers(parts[0], a.recipe)
    sr = parts[0].sr
    if any(p.sr != sr for p in parts):
        raise Fail("all layers must share a sample rate; found %s" % sorted({p.sr for p in parts}))
    gains = [float(x) for x in (a.gains or "").split(",") if x] or [0.0] * len(parts)
    offs = [float(x) for x in (a.offsets or "").split(",") if x] or [0.0] * len(parts)
    if len(gains) != len(parts) or len(offs) != len(parts):
        raise Fail("--gains and --offsets need one value per file")
    peaks = [A.measure(p).get("peak_s", 0.0) for p in parts]
    ref = max(peaks) if a.align == "peak" else 0.0
    starts = [int(((ref - pk) if a.align == "peak" else 0.0 + o) * sr) + int((o if a.align == "peak" else 0) * sr) for pk, o in zip(peaks, offs)]
    low = min(starts)
    starts = [s - low for s in starts]
    n = max(s + p.n for s, p in zip(starts, parts))
    nch = max(len(p.channels) for p in parts)
    mix = [[0.0] * n for _ in range(nch)]
    for s, p, g in zip(starts, parts, gains):
        k = A.undb(g)
        for c in range(nch):
            src = p.channels[c % len(p.channels)]
            dst = mix[c]
            for i, v in enumerate(src):
                dst[s + i] += v * k
    top = max(max(abs(v) for v in c) for c in mix)
    if top > 0.89:
        mix = [[v * 0.89 / top for v in c] for c in mix]
    A.write_wav(a.out, A.Audio(sr, mix))
    derive(a.out, a.files, {"op": "layer", "recipe": a.recipe, "gains_db": gains, "offsets_s": offs, "align": a.align, "date": today()})
    names = [Path(a.files[0]).name + " #%d" % i for i in range(len(parts))] if a.recipe else [Path(f).name for f in a.files]
    levels = {n: A.measure(p).get("peak_db") for n, p in zip(names, parts)}
    res = {"ok": True, "out": a.out, "layer_peaks_db": levels, "flags": A.flag(A.measure(A.read_audio(a.out)))}
    same = [] if a.recipe == "offset" else coincident_onsets(parts, starts, names, sr)  # a bed has no single onset
    if same:
        res["warnings"] = ["ONSETS_COINCIDE: %s and %s start within %d ms; stage them a few ms apart with --offsets" % (x, y, ONSET_MS) for x, y in same]
    return res


ONSET_MS = 3


def coincident_onsets(parts, starts, names, sr):
    """Pairs of layers whose first onsets land within ONSET_MS of each other in the mix."""
    at = []
    for p, s, n in zip(parts, starts, names):
        on = A.onsets(p.mono(), sr)
        at.append((s / sr + (on[0] if on else A.measure(p).get("lead_silence_s", 0.0)), n))
    return [(at[i][1], at[j][1]) for i in range(len(at)) for j in range(i + 1, len(at)) if abs(at[i][0] - at[j][0]) * 1000 < ONSET_MS]


def cmd_vary(a):
    guard_edit(a.files, a.override_licence)
    rng = random.Random(a.seed)
    outdir = Path(a.out)
    files = []
    for i in range(a.count):
        src = a.files[i % len(a.files)]
        au = A.read_audio(src)
        st = rng.uniform(-a.pitch, a.pitch)
        g = rng.uniform(-a.gain, a.gain)
        r = 2 ** (st / 12)
        k = A.undb(g)
        ch = [[s * k for s in resample_linear(c, r)] for c in au.channels]
        f = outdir / ("%s_%02d.wav" % (a.name, i + 1))
        A.write_wav(f, A.Audio(au.sr, ch))
        derive(f, [src], {"op": "vary", "pitch_st": round(st, 3), "gain_db": round(g, 2), "route": "varispeed", "seed": a.seed, "date": today()})
        files.append(str(f))
    note = None
    if len(a.files) == 1:
        note = "one source shifted in pitch keeps one attack; add more sources if the set machine-guns by ear"
    return {"ok": True, "files": files, "note": note}


def cmd_sequence(a):
    guard_edit(a.files, a.override_licence)
    if not 0.5 <= a.limp <= 2:
        raise Fail("--limp is a factor from 0.5 to 2: 1.1 makes every second gap 10 percent longer; got %g" % a.limp)
    rng = random.Random(a.seed)
    hits = [A.read_audio(f) for f in a.files]
    sr = hits[0].sr
    placed = []
    end = 0.0
    walkers = max(1, getattr(a, "walkers", 1))
    for w in range(walkers):
        # extra walkers: own start phase and pace, quieter, so the steps blur into a group bed
        t = rng.uniform(0, a.gap) if w else 0.0
        pace = a.gap * (rng.uniform(0.9, 1.1) if w else 1.0)
        trim = A.undb(-3.0) if walkers > 1 else 1.0
        breaks = [float(x) for x in (a.breaks or "").split(",") if x]
        last = -1
        for i in range(a.count):
            pool = [j for j in range(len(hits)) if j != last] or [0]
            j = rng.choice(pool)
            last = j
            placed.append((t, j, trim * A.undb(rng.uniform(-a.gain, a.gain))))
            gap = pace * (1 + rng.uniform(-a.jitter, a.jitter))
            if i % 2 == 1:
                gap *= a.limp
            t += gap
            while breaks and t >= breaks[0]:
                t = breaks.pop(0) + a.gap
        end = max(end, t)
    placed.sort()
    t = end
    n = int((t + max(h.seconds for h in hits)) * sr)
    x = [0.0] * n
    for at, j, k in placed:
        s = int(at * sr)
        for i, v in enumerate(hits[j].mono()):
            if s + i < n:
                x[s + i] += v * k
    top = max(abs(v) for v in x) or 1.0
    if top > 0.89:
        x = [v * 0.89 / top for v in x]
    A.write_wav(a.out, A.Audio(sr, [x]))
    derive(a.out, a.files, {"op": "sequence", "count": a.count, "walkers": a.walkers, "gap_s": a.gap, "jitter": a.jitter, "seed": a.seed, "date": today()})
    return {"ok": True, "out": a.out, "events": [round(p[0], 3) for p in placed], "seconds": round(n / sr, 2)}


def cmd_loop(a):
    guard_edit([a.input], a.override_licence)
    au = A.read_audio(a.input)
    xf = int(a.crossfade * au.sr)
    if xf < 1:  # c[:-0] is empty: a zero crossfade used to write an empty WAV
        raise Fail("crossfade must be above 0 s; a loop needs a fade across its seam")
    if xf * 2 >= au.n:
        raise Fail("crossfade too long for a %.2f s file" % au.seconds)
    # harvestwright: pse-learn-editing https://blog.prosoundeffects.com/top-8-resources-to-learn-sound-editing blog - 2026-12-15
    # Equal power suits uncorrelated beds; equal gain suits material that matches itself across the seam (a hum, two
    # parts of one take), where equal power swells 3 dB. auto measures the head-tail correlation r (clipped to 0..1)
    # and scales the equal-power gains by 1/sqrt(1 + r sin 2th), so r = 0 is equal power and r = 1 sums to 1.
    # r and the mix are per channel: a stereo file with one correlated side and one not gets the right law on each.
    rs, mixes, out = [], [], []
    for c in au.channels:
        body = list(c[:-xf])
        tail = c[-xf:]
        num = sum(h * t for h, t in zip(c[:xf], tail))
        den = math.sqrt(sum(h * h for h in c[:xf]) * sum(t * t for t in tail))
        r = num / den if den > 0 else 0.0
        mix = {"power": 0.0, "gain": 1.0}.get(a.law, max(0.0, min(1.0, r)))
        rs.append(r)
        mixes.append(mix)
        for i in range(xf):
            th = i / xf * math.pi / 2
            s, co = math.sin(th), math.cos(th)
            k = 1.0 / math.sqrt(1.0 + mix * 2.0 * s * co)
            body[i] = c[i] * s * k + tail[i] * co * k
        out.append(body)
    r, mix = (rs[0], mixes[0]) if len(rs) == 1 else ([round(v, 3) for v in rs], [round(v, 3) for v in mixes])
    res_au = A.Audio(au.sr, out)
    A.write_wav(a.out, res_au)
    derive(a.out, [a.input], {"op": "loop", "crossfade_s": a.crossfade, "law": a.law, "correlation": r if isinstance(r, list) else round(r, 3), "date": today()})
    seam, via = seam_for(a.out, res_au)
    spectral = A.seam_spectral(res_au)
    flags = (["SEAM"] if seam > A.LIMITS["seam"] else []) + (["SEAM_SPECTRAL"] if spectral > A.LIMITS["seam_spectral"] else [])
    return {"ok": True, "out": a.out, "seconds": round(res_au.seconds, 3), "law": a.law, "correlation": r if isinstance(r, list) else round(r, 3), "law_mix": mix if isinstance(mix, list) else round(mix, 3), "seam": seam, "seam_via": via, "seam_spectral": spectral, "flags": flags, "note": "use WAV or OGG: MP3 padding breaks loops"}


def cmd_record_sheet(a):
    """A one-page recording plan for the sounds on the list that someone will record."""
    d = load_list(a.list)
    rows = [s for s in d["sounds"] if a.all or s.get("route") in ("record", "own", "foley", "recorded")]
    if not rows:
        raise Fail("no sound has route record; set the route or pass --all")
    lines = ["# Recording sheet: %s" % d.get("project", ""), "", "Before the first take: stop the fridge, heating and fans, with your keys in the fridge so you restart it. Stand where the sound will be and listen. Clap, record and play back. Wear quiet clothes.", "",
             "48 kHz 24-bit; 96 kHz if it will be pitched far down. Watch peaks and leave at least 6 dB. Do not cut rumble now. Say the slate before each take. Vary each take: soft, hard, short, long. Record 30 s of the room with nobody moving.", "",
             "| Slate | Event | Layers | Length | Takes | Surface, material, distance | Done |", "|---|---|---|---|---|---|---|"]
    for s in rows:
        roles = ", ".join(r["role"] for r in s.get("layers", [])) or "whole"
        lines.append("| %s | %s | %s | %g s | %d | %s |  |" % (s["id"], s["event"].replace("|", "/"), roles, s["length_s"], s["variations"] + 2, (s.get("brief") or "").replace("|", "/")))
    text = "\n".join(lines) + "\n"
    if a.out:
        Path(a.out).write_bytes(text.encode("utf-8"))  # Path.write_text has no newline= before 3.10
        return {"ok": True, "out": a.out, "sounds": len(rows)}
    return {"ok": True, "sounds": len(rows), "sheet": text}


def cmd_tone(a):
    """Find the steadiest quiet stretch in a recording and optionally make a fill of it."""
    guard_edit([a.input], a.override_licence)
    au = A.read_audio(a.input)
    start, length, rms = A.quietest_stretch(au.mono(), au.sr)
    i0, i1 = int(start * au.sr), int((start + length) * au.sr)
    flags = ["TONE_SHORT"] if length < a.min_seconds else []
    res = {"ok": True, "start_s": round(start, 2), "seconds": round(length, 2), "rms_db": round(rms, 1), "flags": flags,
           "bands_low_mid_high_db": A.band_levels(A.Audio(au.sr, [c[i0:i1] for c in au.channels]).mono(), au.sr)}
    if not a.out:
        return res
    if i1 - i0 < au.sr // 2:
        raise Fail("only %.2f s of steady tone found: too short for a fill" % length)
    want = int((a.seconds or length) * au.sr)
    xf = min((i1 - i0) // 4, au.sr)
    out = []
    for c in au.channels:
        part = c[i0:i1]
        buf = list(part[:want])
        while len(buf) < want:  # equal power: tone is uncorrelated noise, and a straight repeat would click
            for k in range(xf):
                th = k / xf * math.pi / 2
                buf[len(buf) - xf + k] = buf[len(buf) - xf + k] * math.cos(th) + part[k] * math.sin(th)
            buf.extend(part[xf:])
        out.append(buf[:want])
    A.write_wav(a.out, A.Audio(au.sr, out))
    derive(a.out, [a.input], {"op": "tone", "start_s": res["start_s"], "seconds": round(want / au.sr, 3), "date": today()})
    res["out"], res["fill_seconds"] = a.out, round(want / au.sr, 3)
    return res


def tone_match(fill, neighbour):
    """Band level gaps in dB, fill minus neighbour; a gap flags TONE_MISMATCH, never a verdict."""
    x, y = A.read_audio(fill), A.read_audio(neighbour)
    gaps = [round(p - q, 1) for p, q in zip(A.band_levels(x.mono(), x.sr), A.band_levels(y.mono(), y.sr))]
    return gaps, ["TONE_MISMATCH"] if max(abs(g) for g in gaps) > A.LIMITS["tone_gap_db"] else []


def cmd_pop(a):
    """Add a head and tail 2 pop to a stem, or verify them: one frame of 1 kHz, 2 s clear of the programme."""
    au = A.read_audio(a.input)
    frame = int(round(au.sr / a.fps))
    gap = int(2 * au.sr)
    if a.verify:
        mono = au.mono()
        limit = A.undb(-60)
        loud = [i for i, v in enumerate(mono) if abs(v) > limit]
        if not loud:
            raise Fail("silent file: no pop to find")
        gaps = [(p, q) for p, q in zip(loud, loud[1:]) if q - p > au.sr // 2]
        if not gaps:
            return {"ok": True, "head_frames_off": None, "tail_frames_off": None, "flags": ["POP_OFF"]}
        head = round((gaps[0][1] - loud[0] - gap) / frame, 2)  # frames off the 2 s mark
        tail = round((gaps[-1][1] - gaps[-1][0] + frame - gap) / frame, 2)
        ok = len(gaps) >= 2 and abs(head) <= a.tolerance and abs(tail) <= a.tolerance
        return {"ok": True, "head_frames_off": head, "tail_frames_off": tail, "flags": [] if ok else ["POP_OFF"]}
    if not a.out:
        raise Fail("pop needs --out, or --verify")
    amp = A.undb(a.level)
    beep = [amp * math.sin(2 * math.pi * 1000 * i / au.sr) for i in range(frame)]
    silence = [0.0] * (gap - frame)
    A.write_wav(a.out, A.Audio(au.sr, [beep + silence + list(c) + [0.0] * (gap - frame) + beep for c in au.channels]))
    derive(a.out, [a.input], {"op": "pop", "fps": a.fps, "level_db": a.level, "date": today()})
    return {"ok": True, "out": a.out, "programme_starts_s": round(gap / au.sr, 3), "note": "cut the pops off before anything but a sync check"}


def cmd_place(a):
    """Lay each sound's first take at at_s, aligned on its sync point, and report the error in frames."""
    d = load_list(a.list)
    root = Path(a.list).resolve().parent
    fps = d.get("frame_rate") or 24
    sr = a.sr
    items = []
    report = []
    for s in d["sounds"]:
        if s.get("at_s") is None or not s.get("takes"):
            continue
        pick = next((t for t in s["takes"] if t.get("picked")), s["takes"][0])
        au = A.read_audio(root / pick["file"])
        if au.sr != sr:
            raise Fail("%s is %d Hz; finish to %d first" % (pick["file"], au.sr, sr))
        m = A.measure(au)
        sp = s.get("sync_point_s")
        anchored = sp is not None
        if sp is None:  # a bed starts where it is placed; its loudest moment means nothing
            sp = 0.0 if s.get("sync_class") == "bed" else m.get("peak_s", 0.0)
        start = s["at_s"] - sp
        err = (m.get("peak_s", 0.0) - sp) * fps
        limit = 1 if s.get("sync_class", "tight") == "tight" else 2
        report.append({"id": s["id"], "start_s": round(start, 3), "anchor": "sync_point_s" if anchored else "measured peak", "peak_vs_anchor_frames": round(err, 2), "over_limit": abs(err) > limit, "gain_db": s.get("gain_db", 0.0)})
        items.append((max(0, int(start * sr)), au, A.undb(s.get("gain_db", 0.0))))
    if not items:
        raise Fail("no sound has both at_s and a take")
    n = max(s + au.n for s, au, _ in items)
    if a.out:
        mix = [[0.0] * n, [0.0] * n]
        for s, au, k in items:
            for c in range(2):
                src = au.channels[c % len(au.channels)]
                dst = mix[c]
                for i, v in enumerate(src):
                    dst[s + i] += v * k
        top = max(max(abs(v) for v in c) for c in mix)
        if top > 0.89:
            mix = [[v * 0.89 / top for v in c] for c in mix]
        A.write_wav(a.out, A.Audio(sr, mix))
    return {"ok": True, "fps": fps, "placed": report, "out": a.out, "note": "the peak is a measured stand-in for sync; check with picture"}


def cmd_avsync(a):
    """Score a soundtrack against its picture: video motion events against audio onsets.

    Motion is the mean change of 64x36 gray frames at --fps; an event is a rise in it (median + 3 MAD, 4-frame
    refractory). Audio onsets come from A.onsets. lag_ms is the median nearest audio-minus-video offset (positive =
    audio late). Idea after LiveFoley (arXiv:2611.05988): sync is measured against the picture per event, with a
    perceptual bound (action about 0.34 s); sfxwright keeps its own frame limits. Written fresh; no code from the paper.
    A heuristic: camera moves, cuts and steady beds make false events, so read the counts before the flags.
    """
    fps = a.fps
    if fps <= 0 or a.tol < 0:
        raise Fail("--fps must be positive and --tol not negative")
    motion = A.video_motion(a.video, fps)
    vid = [i / fps for i in A.motion_events(motion, fps)]
    src = a.audio or a.video
    try:
        au = A.read_audio(src)
    except A.AudioError as e:
        raise Fail("no audio read from %s (%s); pass --audio" % (src, e))
    aud = A.onsets(au.mono(), au.sr)
    tol_s = a.tol / fps
    lag, used = A.event_lag(vid, aud, a.max_lag)
    lag = lag or 0.0
    at0 = A.matched(vid, aud, 0.0, tol_s)
    after = A.matched(vid, aud, lag, tol_s)
    flags = []
    if not vid or not aud:
        flags.append("NO_EVENTS")
    elif used < 3:  # on real clips one or two pairs gave 150-250 ms lags that meant nothing
        flags.append("FEW_EVENTS")
    elif lag > tol_s + 1e-9:
        flags.append("LATE")
    elif lag < -tol_s - 1e-9:
        flags.append("EARLY")
    if vid and aud and after * 2 < len(vid):
        flags.append("LOW_MATCH")
    return {"ok": True, "fps": fps, "tol_frames": a.tol, "lag_ms": round(lag * 1000), "lag_frames": round(lag * fps, 2),
            "video_events": len(vid), "audio_onsets": len(aud), "offsets_used": used,
            "matched_at_0": at0, "matched_after_lag": after,
            "match_rate_at_0": round(at0 / len(vid), 3) if vid else None,
            "match_rate_after_lag": round(after / len(vid), 3) if vid else None,
            "video_events_s": [round(t, 3) for t in vid[:50]], "audio_onsets_s": aud[:50], "flags": flags,
            "note": "heuristic: camera moves, cuts and beds add false events; about 0.34 s is where viewers notice action lag (arXiv:2611.05988)"}


# ---- scene: sources moved through a room by a plan ----

# RT60 per room class: midpoints of the bands in the synthetic-data recipe of AMBIT (arXiv:2610.34415, room table):
# dry 0.16-0.28 s, moderate 0.38-0.62 s, reverberant 0.78-1.20 s, outdoor no reflections.
ROOMS = {"dry": 0.22, "moderate": 0.5, "reverberant": 1.0, "outdoor": None}
FDN_MS = (29.7, 37.1, 41.1, 43.7, 53.3, 59.9, 67.7, 73.1)
ALLPASS_MS = (4.1, 7.3, 11.9)


def _fdn(x, sr, rt60, n):
    """Mono room tail: an 8-line feedback delay network with a Householder mix; each line's gain sets the same RT60.
    Python cannot convolve a second-long noise IR at speed, so the tail is built by recursion."""
    m = [max(1, int(d * sr / 1000)) for d in FDN_MS]
    g = [10 ** (-3.0 * k / (rt60 * sr)) for k in m]
    bufs = [[0.0] * k for k in m]
    pos = [0] * 8
    lines = list(zip(range(8), m, g, bufs))
    a = 1 - math.exp(-2 * math.pi * min(6000.0, sr * 0.45) / sr)  # a darker tail than the direct sound
    y, out, nx = 0.0, [0.0] * n, len(x)
    for i in range(n):
        xi = x[i] if i < nx else 0.0
        v = [b[pos[j]] for j, _, _, b in lines]
        s = sum(v) * 0.25  # 2/N
        for j, k, gj, b in lines:
            p = pos[j]
            b[p] = gj * (v[j] - s) + xi
            pos[j] = p + 1 if p + 1 < k else 0
        y += a * ((v[0] - v[1] + v[2] - v[3] + v[4] - v[5] + v[6] - v[7]) - y)
        out[i] = y
    return out


def _allpass(x, sr, ms, g=0.6):
    d = max(1, int(ms * sr / 1000))
    xb, yb, out = [0.0] * d, [0.0] * d, [0.0] * len(x)
    for i, v in enumerate(x):
        p = i % d
        y = -g * v + xb[p] + g * yb[p]
        xb[p], yb[p] = v, y
        out[i] = y
    return out


def _hp1(x, sr, hz):
    a = 1 - math.exp(-2 * math.pi * hz / sr)
    lp, out = 0.0, [0.0] * len(x)
    for i, v in enumerate(x):
        lp += a * (v - lp)
        out[i] = v - lp
    return out


def room_tail(send, sr, rt60, n, width=0.7, cross_hz=1000.0):
    """Stereo reverb return with L and R matched per band. One mono tail M (unit energy per impulse) feeds both sides;
    a side signal S is M through three all-passes (same magnitude as M at every frequency, other phase), high-passed
    twice at cross_hz, and L = M + S, R = M - S. Separate noise tails per channel pulled a centred 440 Hz tone 6.5 dB
    sideways in the harvest prototype; here L and R carry the same energy in every band and share the low band."""
    imp = _fdn([1.0], sr, rt60, int(rt60 * sr) + int(max(FDN_MS) * sr / 1000))
    e = sum(v * v for v in imp)
    k = 1 / math.sqrt(e) if e > 0 else 0.0
    mid = [v * k for v in _fdn(send, sr, rt60, n)]
    side = mid
    for ms in ALLPASS_MS:
        side = _allpass(side, sr, ms)
    side = _hp1(_hp1(side, sr, cross_hz), sr, cross_hz)
    return [m + width * s for m, s in zip(mid, side)], [m - width * s for m, s in zip(mid, side)]


SOUND_MPS = 343.0


def _hermite(x, p):
    """x at fractional index p by 4-point cubic Hermite interpolation; 0 outside the signal."""
    k = math.floor(p)
    if k < 0 or k >= len(x) - 1:
        return 0.0
    f = p - k
    xm, x0, x1 = x[k - 1] if k > 0 else x[k], x[k], x[k + 1]
    x2 = x[k + 2] if k + 2 < len(x) else x1
    c1, c2 = 0.5 * (x1 - xm), xm - 2.5 * x0 + 2 * x1 - 0.5 * x2
    c3 = 0.5 * (x2 - xm) + 1.5 * (x0 - x1)
    return ((c3 * f + c2) * f + c1) * f + x0


def _keys_at(keys, t):
    if t <= keys[0][0]:
        return keys[0][1:]
    for k0, k1 in zip(keys, keys[1:]):
        if t <= k1[0]:
            f = (t - k0[0]) / (k1[0] - k0[0]) if k1[0] > k0[0] else 1.0
            return [u + (w - u) * f for u, w in zip(k0[1:], k1[1:])]
    return keys[-1][1:]


def scene_params(az, el, dist, sr):
    """Equal-power stereo gains from azimuth and elevation (positive azimuth is left), 1/d past 1 m, and a one-pole
    air low-pass whose cutoff falls from 20 kHz at 1 m to 6 kHz at 50 m."""
    return side_params(-math.sin(math.radians(az)) * math.cos(math.radians(el)), dist, sr)


def side_params(side, dist, sr, gain=1.0):
    """scene_params from the side itself, -1 hard left to 1 hard right, and one more gain."""
    p = max(-1.0, min(1.0, side))
    th = (p + 1) * math.pi / 4
    d = max(1.0, dist)
    hz = 20000.0 * (6000.0 / 20000.0) ** min(1.0, math.log(d) / math.log(50.0))
    a = 1 - math.exp(-2 * math.pi * min(hz, sr * 0.45) / sr)
    return math.cos(th), math.sin(th), gain / d, a


def _lr(el, er):
    if el <= 1e-20 and er <= 1e-20:
        return None
    return round(max(-60.0, min(60.0, 10 * math.log10(max(el, 1e-20) / max(er, 1e-20)))), 2)


# harvestwright: hn-padluv-poisson https://news.ycombinator.com/item?id=50870160 tier - 2026-12-21
EVENTS_MAX = 2000


def _finite(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e12  # NaN and infinity fail too


EVENT_KEYS = {"name", "files", "rate_per_min", "min_gap_s", "active", "az", "el", "dist", "pos", "gain_db", "send_db"}


def _event_range(e, key, default):
    """A number or a [low, high] pair -> (low, high)."""
    v = e.get(key)
    v = default if v is None else v
    v = [v, v] if _finite(v) else v
    if not (isinstance(v, list) and len(v) == 2 and all(_finite(x) for x in v) and v[0] <= v[1]):
        raise Fail("event '%s': %s must be a number or [low, high]" % (e["name"], key))
    return float(v[0]), float(v[1])


def scene_events(plan):
    """Scatter each entry of plan["events"] as a Poisson process of its own rate: exponential gaps, a fresh file, bearing,
    distance and level per hit, never the same file twice in a row when there are two or more. Seeded per name, so
    adding a category leaves the other named ones where they were. Returns (sources, summary)."""
    out, summary, names = [], [], set()
    events = plan.get("events")
    if events is None:
        return out, summary
    if not isinstance(events, list):
        raise Fail("events must be a list")
    dur = float(plan["duration"])
    for i, e in enumerate(events):
        if not isinstance(e, dict):
            raise Fail("event %d must be an object" % i)
        e = dict(e, name=str(e.get("name") or "event%d" % i))
        if set(e) - EVENT_KEYS:
            raise Fail("event '%s': unknown %s; have %s" % (e["name"], ", ".join(sorted(set(e) - EVENT_KEYS)), ", ".join(sorted(EVENT_KEYS))))
        if e["name"] in names:
            raise Fail("two events are named '%s'" % e["name"])
        names.add(e["name"])
        files, rate, gap = e.get("files"), e.get("rate_per_min"), e.get("min_gap_s")
        gap = 0 if gap is None else gap
        if not (isinstance(files, list) and files and all(isinstance(f, str) and f for f in files)):
            raise Fail("event '%s' needs files, a list of paths" % e["name"])
        if not _finite(rate) or rate < 0:
            raise Fail("event '%s': rate_per_min must be 0 or more" % e["name"])
        if not _finite(gap) or gap < 0:
            raise Fail("event '%s': min_gap_s must be 0 or more" % e["name"])
        t0, t1 = _event_range(e, "active", [0.0, dur])
        az, el, dist, gain = _event_range(e, "az", [-60, 60]), _event_range(e, "el", 0), _event_range(e, "dist", [4, 20]), _event_range(e, "gain_db", [-4, 0])
        if dist[0] <= 0:
            raise Fail("event '%s': dist must be above 0" % e["name"])
        if e.get("pos") is not None:
            if any(e.get(k) is not None for k in ("az", "el", "dist")):
                raise Fail("event '%s': give pos (a place in the world) or az, el and dist, not both" % e["name"])
            LI.Path3("event '%s'" % e["name"], pos=e["pos"])
        if max(map(abs, gain)) > 120 or (e.get("send_db") is not None and not (_finite(e["send_db"]) and abs(e["send_db"]) <= 120)):
            raise Fail("event '%s': gain_db and send_db are decibels, -120 to 120" % e["name"])
        rng = S.SplitMix(plan.get("seed", 0), "scene", e["name"])
        t0, t1 = max(0.0, t0), min(t1, dur)
        t, last, times = t0, None, []
        while rate > 0:
            t += -math.log(1.0 - rng.random()) * 60.0 / rate + (gap if times else 0.0)
            if t >= t1:
                break
            if len(out) >= EVENTS_MAX:
                raise Fail("over %d events; lower rate_per_min or the duration" % EVENTS_MAX)
            pool = [f for f in files if f != last] or files
            last = pool[rng.below(len(pool))]
            keys = [[0, rng.uniform(*az), rng.uniform(*el), rng.uniform(*dist)]]
            src = {"file": last, "event": e["name"], "active": [t, dur], "gain_db": rng.uniform(*gain)}
            src.update({"keys": keys} if e.get("pos") is None else {"pos": e["pos"]})
            if e.get("send_db") is not None:
                src["send_db"] = e["send_db"]
            out.append(src)
            times.append(round(t, 3))
        summary.append({"name": e["name"], "rate_per_min": rate, "count": len(times), "times_s": times})
        if gap and rate > 0:
            summary[-1]["rate_with_gap"] = round(60.0 / (60.0 / rate + gap), 3)
    return out, summary


SOURCE_KEYS = {"file", "keys", "pos", "path", "gain_db", "send_db", "active", "loop", "doppler", "name", "note"}


def scene_source(i, s, listener):
    """Check one source of a plan and turn its place into keys (relative to a listener who stands still) or a world path."""
    if not isinstance(s, dict) or not (isinstance(s.get("file"), str) and s["file"]):
        raise Fail("source %d has no file" % i)
    s.pop("_world", None)
    if s.get("send_db", 0) is None:  # left out, as in events
        del s["send_db"]
    for k in ("gain_db", "send_db"):
        if k in s and not (_finite(s[k]) and s[k] <= 240):
            raise Fail("source %d: %s must be a number of decibels, 240 at most" % (i, k))
    act = s.get("active") or [0, 0]  # 0, null and [] are the whole scene
    if not (isinstance(act, list) and len(act) >= 2 and all(_finite(v) for v in act[:2]) and act[0] <= act[1]):
        raise Fail("source %d: active is [from, to] in seconds" % i)
    for k in ("doppler", "loop"):
        scene_switch("source %d: " % i, s, k)
    world = [k for k in ("pos", "path") if s.get(k) is not None]
    if world and not listener:
        raise Fail("source %d: %s is a place in the world, so the plan needs a listener" % (i, world[0]))
    if listener:
        if len(world) + bool(s.get("keys")) != 1:
            raise Fail("source %d: with a listener give one of pos, path (places in the world) or keys (moves along with the head)" % i)
        if not s.get("event") and set(s) - SOURCE_KEYS:
            raise Fail("source %d: unknown %s; have %s" % (i, ", ".join(sorted(set(s) - SOURCE_KEYS)), ", ".join(sorted(SOURCE_KEYS))))
    if world:
        s["_world"] = LI.Path3("source %d" % i, s.get("pos"), s.get("path"))
        return
    try:
        keys = [[float(v) for v in k] for k in s.get("keys") or [[0, 0, 0, 1]]]  # "30" counts as 30
    except (TypeError, ValueError, OverflowError):
        keys = [[]]
    if not all(len(k) == 4 and all(map(_finite, k)) for k in keys):
        raise Fail("source %d: each key is [t, az_deg, el_deg, dist_m], all numbers" % i)
    s["keys"] = sorted(keys)


def scene_switch(who, d, key):
    """true or false; 1, 0 and null still mean yes, no and no. A word such as "no" once counted as yes."""
    if not any(d.get(key) == v for v in (None, True, False)):
        raise Fail("%s%s must be true or false, got %s" % (who, key, json.dumps(d[key])))


def scene_target(path, taken, report=False):
    """Refuse to write over anything `scene` did not write itself: what the plan names, a sidecar, or a file from elsewhere."""
    p = Path(path)
    if any(p.resolve() == Path(f).resolve() or (p.exists() and Path(f).exists() and p.samefile(f)) for f in taken):
        raise Fail("%s belongs to an input or output of this scene; choose another name" % path)
    if not p.exists():
        if not report and side_path(p).exists():
            raise Fail("%s is there without its sound file; move it or choose another name" % side_path(path))
        return
    made = False
    try:
        if report:
            d = json.loads(p.read_text(encoding="utf-8"))
            made = isinstance(d, dict) and {"out", "mix", "trim_db", "sources"} <= set(d)
        else:
            side = read_side(p) or {}
            made = (side.get("processing") or [{}])[-1].get("op") == "scene" and side.get("sha256") == sha(p)
    except (OSError, ValueError, AttributeError):
        pass
    if not made:
        raise Fail("%s exists and is not an unchanged output of scene; choose another name" % path)


def load_scene(path):
    plan = LI.read_json(path, "plan")
    if not isinstance(plan.get("sources") or [], list):
        raise Fail("the plan must be an object, and its sources a list")
    room = plan.setdefault("room", "outdoor")
    if not isinstance(room, str) or room not in ROOMS:
        raise Fail("room must be one of %s" % ", ".join(ROOMS))
    if not plan.get("sources") and not plan.get("events"):
        raise Fail("the plan has no sources and no events")
    if not _finite(plan.get("duration")) or not 0 < plan["duration"] <= 10800:
        raise Fail("duration (seconds) must be positive, up to 3 hours")
    if plan.get("rt60") and not (_finite(plan["rt60"]) and plan["rt60"] > 0):
        raise Fail("rt60 must be a number of seconds, 0 or more; 0 and null are dry in every room")
    scene_switch("", plan, "doppler")
    plan["track"] = LI.load(plan["listener"], Path(path).resolve().parent) if plan.get("listener") is not None else None
    scattered, plan["event_summary"] = scene_events(plan)
    for e in plan.get("events") or []:  # every file, not only the drawn ones: a rare category must not fail on another seed
        for f in e["files"]:
            if not (Path(path).resolve().parent / f).is_file():
                raise Fail("event file not found: %s" % f)
    plan["sources"] = (plan.get("sources") or []) + scattered
    for i, s in enumerate(plan["sources"]):
        scene_source(i, s, plan["track"])
    return plan


# harvestwright: sqv-listener-track https://github.com/Zambrini/squirrel-view-opus-5-6 tier A 2026-12-25
def world_steps(track, src, i0, i1, clip, B, sr, dop):
    """(gains per 10 ms step, distances, steps with a camera cut inside, last sample) of a source with a place in the world.
    With doppler the clip arrives late, so it ends when its last sample has been heard, or at i1."""
    steps, dists, cut = [], [], []
    j = 0
    while True:
        t = (i0 + j * B) / sr
        place = src["_world"].at(t)
        side, d, g = track.hear(place, t)
        steps.append(side_params(side, d, sr, g))
        dists.append(d)
        cut.append(track.shot(t))
        if j and (i0 + (j - 1) * B >= i1 or (dop and all((j - 1 + k) * B - dists[j - 1 + k] * sr / SOUND_MPS >= clip for k in (0, 1)))):
            break
        j += 1
    return steps, dists, [u != w for u, w in zip(cut, cut[1:])], min(i1, i0 + j * B)


def cmd_scene(a):
    """Render a scene plan to stereo: per source keyframe interpolation (10 ms steps, ramped per sample), equal-power pan,
    1/d gain, a distance low-pass and a reverb send that does not fall with distance, so far sources read as far.
    "events" scatters categories of one-shots at their own rates (scene_events).
    "listener" is a camera or head track (sfx_listener); sources with pos or path then stay in the world and are heard from it.
    "doppler": true (per source or for the plan) adds propagation delay, dist / 343 m/s, read with cubic
    interpolation, so a moving source changes pitch by c/(c-v) coming and c/(c+v) going (Reiss and McPherson ch. 10).
    Idea after AMBIT (arXiv:2610.34415): a structured plan rendered by code; the model itself is not used. Written fresh."""
    if not 1000 <= a.sr <= 384000 or not 0 <= a.width <= 4:
        raise Fail("--sr goes from 1000 to 384000 and --width from 0 to 4")
    plan = load_scene(a.plan)
    track = plan["track"]
    root = Path(a.plan).resolve().parent
    files = [str(root / s["file"]) if not Path(s["file"]).is_absolute() else s["file"] for s in plan["sources"]]
    named = plan.get("listener")
    named = named.get("file") if isinstance(named, dict) else named
    named = [s["file"] for s in plan["sources"]] + [f for e in plan.get("events") or [] for f in e["files"]] + ([named] if named else [])
    inputs = [a.plan] + sorted({str(root / f) for f in named})  # drawn by this seed or not
    inputs += [side_path(f) for f in inputs]
    scene_target(a.out, inputs)
    if any(side_path(a.out).resolve() == Path(f).resolve() for f in inputs):
        raise Fail("the sidecar %s would replace an input of this scene; choose another name" % side_path(a.out))
    if a.report:
        scene_target(a.report, inputs + [a.out, side_path(a.out)], report=True)
    guard_edit(files, a.override_licence)
    sr = a.sr
    rt60 = plan.get("rt60", ROOMS[plan["room"]])  # an rt60 of null is dry, not the room's
    dur = float(plan["duration"])
    nd = int(dur * sr)
    if not nd:
        raise Fail("duration %g s is shorter than one sample" % dur)
    n = nd + (int(rt60 * sr) if rt60 else 0)
    B = max(1, sr // 100)
    L, R, send = [0.0] * n, [0.0] * n, [0.0] * n
    blk = max(1, sr // 2)
    nb = (nd + blk - 1) // blk
    per = []
    for s, f in zip(plan["sources"], files):
        au = A.read_audio(f)
        x = au.mono()
        if au.sr != sr:
            x = resample_linear(x, au.sr / sr)
        on, off = (s.get("active") or [0.0, dur])[:2]
        i0, i1 = max(0, int(on * sr)), min(nd, int(off * sr))
        if s.get("loop") and x:
            x = (x * (1 + (i1 - i0) // len(x)))[:max(0, i1 - i0)]
        dop = s.get("doppler", plan.get("doppler", False))
        eL, eR = [0.0] * nb, [0.0] * nb
        jump = ()
        if track and s.get("_world"):
            i1 = i1 if dop else min(i1, i0 + len(x))
            steps, dists, jump, i1 = world_steps(track, s, i0, i1, len(x), B, sr, dop) if i1 > i0 and x else ((), (), (), i0)
        else:
            late = int(max(k[3] for k in s["keys"]) * sr / SOUND_MPS) + 1 if dop else 0  # the clip arrives late, so it ends late
            i1 = min(i1, i0 + len(x) + late)
        if i1 > i0:
            g0 = A.undb(s.get("gain_db", 0.0))
            gs = A.undb(s.get("send_db", -12.0)) if rt60 else 0.0
            if not s.get("_world"):
                keyed = [_keys_at(s["keys"], (i0 + j * B) / sr) for j in range((i1 - i0) // B + 2)]
                steps = [scene_params(*k, sr) for k in keyed]
                dists = [k[2] for k in keyed]
            fl = max(1, int(0.01 * sr))
            lp = 0.0
            for i in range(i0, i1):
                j, fr = divmod(i - i0, B)
                u, w = steps[j], steps[j + 1]
                fr /= B
                gl, gr, gd, ca = (p + (q - p) * fr for p, q in zip(u, w))
                if dop:  # read what left the source dist/c seconds ago: moving sources shift pitch and arrive late
                    if jump and jump[j]:  # a cut: fade from the old distance to the new one, a glide between them would chirp
                        xv = (1 - fr) * _hermite(x, i - i0 - dists[j] * sr / SOUND_MPS) + fr * _hermite(x, i - i0 - dists[j + 1] * sr / SOUND_MPS)
                    else:
                        dd = dists[j] + (dists[j + 1] - dists[j]) * fr
                        xv = _hermite(x, i - i0 - dd * sr / SOUND_MPS)
                else:
                    xv = x[i - i0]
                lp += ca * (xv - lp)
                v = lp * g0 * min(1.0, (i - i0) / fl, (i1 - 1 - i) / fl)
                dl, dr = v * gd * gl, v * gd * gr
                L[i] += dl
                R[i] += dr
                send[i] += v * gs
                b = i // blk
                eL[b] += dl * dl
                eR[b] += dr * dr
        if s.get("event"):  # hundreds of short hits: the summary has their times, blocks would be mostly silence
            per.append({"file": s["file"], "event": s["event"], "t": round(on, 3)})
            continue
        per.append({"file": s["file"], "blocks": [{"t": round(b * blk / sr, 2), "lr_db": _lr(eL[b], eR[b]),
                                                   "level_db": round(A.db(math.sqrt((eL[b] + eR[b]) / 2 / blk)), 2)} for b in range(nb)]})
        if s.get("_world"):
            for b in per[-1]["blocks"]:
                b["az"], b["dist_m"] = track.bearing(s["_world"].at(b["t"]), b["t"])
    if rt60:
        rl, rr = room_tail(send, sr, rt60, n, a.width)
        L = [p + q for p, q in zip(L, rl)]
        R = [p + q for p, q in zip(R, rr)]
    pk = max(max(abs(v) for v in L), max(abs(v) for v in R))
    trim = A.undb(-1.0) / pk if pk > A.undb(-1.0) else 1.0
    if trim != 1.0:
        L, R = [v * trim for v in L], [v * trim for v in R]
    A.write_wav(a.out, A.Audio(sr, [L, R]))
    derive(a.out, files, {"op": "scene", "room": plan["room"], "rt60_s": rt60, "sources": len(files), "date": today()})
    mix = []
    for b in range(nb):
        el = sum(v * v for v in L[b * blk:(b + 1) * blk])
        er = sum(v * v for v in R[b * blk:(b + 1) * blk])
        mix.append({"t": round(b * blk / sr, 2), "lr_db": _lr(el, er), "level_db": round(A.db(math.sqrt((el + er) / 2 / blk)), 2)})
    rep = {"ok": True, "out": a.out, "sr": sr, "seconds": round(n / sr, 3), "room": plan["room"], "rt60_s": rt60,
           "trim_db": round(A.db(trim), 2), "mix": mix, "sources": per, "events": plan["event_summary"],
           "note": "lr_db above 0 is left; stereo cannot place front against back (az 0 and 180 both read centre). RT60 bands from arXiv:2610.34415"}
    if track:
        rep["listener"], rep["warnings"] = track.report(dur)
        dist = [b["dist_m"] for p in per for b in p.get("blocks", ()) if "dist_m" in b]
        if dist and min(dist) > 200:
            rep["warnings"].append("no source ever comes nearer than %.0f m; check metres_per_unit (centimetres are 0.01)" % min(dist))
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(json.dumps(rep, indent=1), encoding="utf-8")
    return rep


def cmd_finish(a):
    guard_edit([a.input], a.override_licence)
    if a.dest not in DESTS:
        raise Fail("unknown destination %s; have %s" % (a.dest, ", ".join(sorted(DESTS))))
    ceil, sr, fmt = DESTS[a.dest]
    if a.ceiling is not None:
        ceil = a.ceiling
    fmt = a.format or fmt
    sr = a.sr or sr
    au = A.read_audio(a.input)
    # Gain only: a one-shot is levelled, not compressed. Encode last.
    top = max(max(abs(s) for s in c) for c in au.channels) or 1.0
    k = A.undb(ceil) / top
    au = tidy(A.Audio(au.sr, [[s * k for s in c] for c in au.channels])) if not a.keep_ends else A.Audio(au.sr, [[s * k for s in c] for c in au.channels])
    outp = Path(a.out)
    if outp.suffix.lower() != "." + fmt:
        outp = outp.with_suffix("." + fmt)  # the extension sets ffmpeg's container, so it must match the format
    if fmt == "wav" and au.sr == sr:
        A.write_wav(outp, au, bits=24 if a.bits == 24 else 16)
    else:
        with __import__("tempfile").TemporaryDirectory(prefix="sfx_") as td:
            tmp = Path(td) / "t.wav"
            A.write_wav(tmp, au)
            codec = {"wav": ["-c:a", "pcm_s24le"], "ogg": ["-c:a", "libvorbis", "-q:a", "6"], "flac": ["-c:a", "flac"], "mp3": ["-c:a", "libmp3lame", "-q:a", "2"]}.get(fmt)
            if not codec:
                raise Fail("format must be wav, ogg, flac or mp3")
            A.run_ffmpeg(["-i", str(tmp), "-ar", str(sr)] + codec + [str(outp)])
    derive(outp, [a.input], {"op": "finish", "dest": a.dest, "ceiling_db": ceil, "sr": sr, "format": fmt, "date": today()})
    res = {"ok": True, "out": str(outp), "dest": a.dest, "peak_ceiling_db": ceil, "sr": sr, "format": fmt, "note": "a file-level peak reference, not a delivery spec; balance the whole project by ear"}
    if au.sr < sr:
        res["warning"] = "upsampled from %d Hz; that adds no quality" % au.sr
    if fmt == "mp3" and a.dest.startswith("game"):
        res["warning"] = "MP3 padding breaks gapless loops"
    return res


# level: harvestwright: m1ckc3s-procedural-sounds https://github.com/m1ckc3s/procedural-sounds tier A 2026-12-11
def level_gain(win, peak, target, strength, ceiling, max_db=24.0):
    """Gain in dB for one sound: pull its loudness `strength` of the way to target, never past the peak ceiling,
    never more than max_db either way. Returns (gain_db, what limited it)."""
    want = (target - win) * strength
    g, by = want, "target"
    if g > ceiling - peak:
        g, by = ceiling - peak, "peak"
    if g > max_db:
        g, by = max_db, "clamp"
    if g < -max_db:
        g, by = -max_db, "clamp"
    return g, by


def _spread(vals):
    return {"range_db": round(max(vals) - min(vals), 2), "p10_p90_db": round(A.percentile(vals, 0.9) - A.percentile(vals, 0.1), 2)}


def cmd_level(a):
    files = a.files
    if len(files) == 1 and Path(files[0]).is_dir():
        files = sorted(str(p) for p in Path(files[0]).iterdir() if p.suffix.lower() in (".wav", ".flac", ".ogg", ".mp3"))
    if not files:
        raise Fail("no files to level")
    if not 0 <= a.strength <= 1:
        raise Fail("--strength must be 0..1")
    offsets = []
    for o in a.offset or []:
        if "=" not in o:
            raise Fail("--offset takes PATTERN=dB, e.g. hover_*=-6")
        pat, val = o.rsplit("=", 1)
        offsets.append((pat, float(val)))
    guard_edit(files, a.override_licence)
    outdir = Path(a.out)
    outdir.mkdir(parents=True, exist_ok=True)
    rows, before, after = [], [], []
    for f in files:
        au = A.read_audio(f)
        mono = au.mono()
        peak = A.db(max((abs(v) for c in au.channels for v in c), default=0.0))
        if peak < -200:
            rows.append({"file": Path(f).name, "silent": True})
            continue
        win = A.win_db(mono, au.sr)
        off = next((v for pat, v in offsets if fnmatch.fnmatch(Path(f).name, pat)), 0.0)
        g, by = level_gain(win, peak, a.target + off, a.strength, a.ceiling)
        k = A.undb(g)
        outp = outdir / (Path(f).stem + ".wav")
        A.write_wav(outp, A.Audio(au.sr, [[s * k for s in c] for c in au.channels]))
        derive(outp, [f], {"op": "level", "gain_db": round(g, 2), "target_db": a.target + off, "strength": a.strength, "date": today()})
        before.append(win)
        after.append(win + g)
        rows.append({"file": Path(f).name, "win_db": round(win, 2), "offset_db": off, "gain_db": round(g, 2),
                     "win_after_db": round(win + g, 2), "peak_after_db": round(peak + g, 2), "limited_by": by})
    if not before:
        raise Fail("every file is silent")
    return {"ok": True, "out": str(outdir), "target_db": a.target, "strength": a.strength, "files": rows,
            "spread_before": _spread(before), "spread_after": _spread(after),
            "note": "loudness is the loudest 50 ms window RMS; strength below 1 keeps some designed softness. Listen to the set after."}


def cmd_name(a):
    if a.check:
        bad = []
        for f in a.check:
            stem = Path(f).stem
            seg = stem.split("_")
            if len(seg) < 3 or not re.fullmatch(r"[A-Z]+[A-Za-z0-9]*(-[A-Za-z0-9]+)?", seg[0]):
                bad.append(stem)
        return {"ok": not bad, "not_ucs_shape": bad, "note": "this checks the shape; the CatID list is at universalcategorysystem.com"}
    clean = lambda v: re.sub(r"[^A-Za-z0-9 -]+", "", v or "").strip()
    fx = re.sub(r"\s+", " ", clean(a.fx))
    if a.style == "ucs":
        if not a.catid or not a.creator or not a.source:
            raise Fail("ucs needs --catid, --creator and --source")
        parts = [a.catid, fx, clean(a.creator).replace(" ", ""), clean(a.source).replace(" ", "")]
        if a.user:
            parts.append(clean(a.user))
        name = "_".join(parts)
    else:
        name = re.sub(r"[ -]+", "_", fx.lower())
    if a.index is not None:
        name += ("_%02d" if a.style != "ucs" else " %02d") % a.index
    return {"ok": True, "name": name, "warning": "FXName is long; aim under 25 characters" if len(fx) > 25 else None}


# ---- looking and listening ----

def _png(path, rows, width, height):
    raw = b"".join(b"\x00" + bytes(r) for r in rows)

    def chunk(t, data):
        c = struct.pack(">I", len(data)) + t + data
        return c + struct.pack(">I", zlib.crc32(t + data) & 0xFFFFFFFF)
    Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def cmd_sheet(a):
    rows_px = []
    w, h = a.width, 80
    names = []
    longest = 0.0
    loaded = []
    for f in a.files:
        au = A.read_audio(f)
        loaded.append((f, au))
        longest = max(longest, au.seconds)
    for f, au in loaded:
        names.append(Path(f).name)
        mono = au.mono()
        step = max(1, int(longest * au.sr / w))
        cols = []
        for x in range(w):
            seg = mono[x * step:(x + 1) * step]
            cols.append((min(seg), max(seg)) if seg else (0.0, 0.0))
        for y in range(h):
            v = 1 - 2 * y / (h - 1)
            rows_px.append([200 if lo <= v <= hi else (232 if abs(v) < 0.012 else 18) for lo, hi in cols])
        rows_px.append([90] * w)
    _png(a.out, rows_px, w, len(rows_px))
    return {"ok": True, "out": a.out, "rows_top_to_bottom": names, "seconds_across": round(longest, 2), "note": "waveforms share one time scale"}


def cmd_review(a):
    if a.score:
        return review_score(a.score, a.answers)
    if a.blind:
        return review_blind(a)
    if not a.files or not a.out:
        raise Fail("review needs FILES and --out (or --blind --pairs, or --score DIR)")
    clips = [A.read_audio(f) for f in a.files]
    sr = clips[0].sr
    gap = [0.0] * int(a.gap * sr)
    x = []
    times = []
    for f, c in zip(a.files, clips):
        if c.sr != sr:
            c = A.Audio(sr, [resample_linear(ch, c.sr / sr) for ch in c.channels])
        times.append({"at_s": round(len(x) / sr, 3), "file": Path(f).name})
        m = c.mono()
        if a.match:
            top = max(abs(v) for v in m) or 1.0
            m = [v * 0.5 / top for v in m]
        x.extend(m)
        x.extend(gap)
    A.write_wav(a.out, A.Audio(sr, [x]), bits=16)
    return {"ok": True, "out": a.out, "index": times}


# harvestwright: earshot-blind-kit https://github.com/Leonxlnx/earshot tier - 2026-12-13
# A fair blind A/B kit for real-vs-made pairs, written fresh from our notes: same cut rule for both clips, matched on
# the loudest 400 ms, a shared true-peak cap, the real clip first on exactly half the trials, a key apart from a
# report that is safe to open, and a one-sided binomial score.
def _cut(m, sr, floor_db=-50.0, fade_ms=5.0):
    """From the first to the last sample above floor_db under the peak, with short fades."""
    top = max((abs(v) for v in m), default=0.0)
    if top <= 0:
        raise Fail("review --blind: a silent clip")
    th = top * 10 ** (floor_db / 20)
    i = next(k for k, v in enumerate(m) if abs(v) > th)
    j = len(m) - next(k for k, v in enumerate(reversed(m)) if abs(v) > th)
    x = list(m[i:j])
    f = max(1, int(fade_ms * sr / 1000))
    for k in range(min(f, len(x))):
        x[k] *= k / f
        x[-1 - k] *= k / f
    return x


def _true_peak_db(x):
    """Peak with 4x linear oversampling: a cheap stand-in for a true-peak meter."""
    top = 0.0
    for p, q in zip(x, x[1:]):
        for t in (0.0, 0.25, 0.5, 0.75):
            top = max(top, abs(p + (q - p) * t))
    return A.db(max(top, 1e-12))


def _limit(x, sr, ceil, hold_ms=3.0):
    """Peak limiter: per-sample gain held at its minimum over +-hold, then averaged over +-hold/2, so it stays under ceil."""
    from collections import deque
    need = [min(1.0, ceil / abs(v)) if v else 1.0 for v in x]
    n, w = len(x), max(2, int(hold_ms * sr / 1000))
    held, q = [1.0] * n, deque()
    for k in range(n + w):
        if k < n:
            while q and need[q[-1]] >= need[k]:
                q.pop()
            q.append(k)
        c = k - w
        while q and q[0] < c - w:
            q.popleft()
        if c >= 0:
            held[c] = need[q[0]]
    h = w // 2
    pre = [0.0]
    for v in held:
        pre.append(pre[-1] + v)
    out = []
    for k in range(n):
        lo, hi = max(0, k - h), min(n, k + h + 1)
        out.append(x[k] * (pre[hi] - pre[lo]) / (hi - lo))
    return out


def _match_peaks(xs, sr):
    """Limit the peakier clip to the other's true peak, so A and B share one peak level after the cap."""
    for _ in range(4):
        pk = [_true_peak_db(x) for x in xs]
        lo = min(pk)
        if max(pk) - lo <= 0.1:
            break
        xs = [_limit(x, sr, A.undb(lo - 0.05)) if p - lo > 0.1 else x for x, p in zip(xs, pk)]
    return xs


def review_blind(a):
    if not a.pairs or not a.out:
        raise Fail("review --blind needs --pairs REAL,MADE ... and --out DIR")
    pairs = [pr.split(",") for pr in a.pairs]
    if any(len(pr) != 2 for pr in pairs):
        raise Fail("each --pairs item is REAL,MADE")
    rng = random.Random("blind:%s" % a.seed)
    n = len(pairs)
    first = [True] * (n // 2) + [False] * (n // 2) + ([rng.random() < 0.5] if n % 2 else [])
    rng.shuffle(first)
    d = Path(a.out)
    d.mkdir(parents=True, exist_ok=True)
    key, clean = [], []
    for t, ((real, made), real_first) in enumerate(zip(pairs, first), 1):
        clips = []
        for f in (real, made):
            au = A.read_audio(f)
            clips.append((_cut(au.mono(), au.sr), au.sr))
        sr = clips[0][1]
        xs = [c if s == sr else resample_linear(c, s / sr) for c, s in clips]
        if not a.no_match:
            for i in range(13):  # loudness, then peaks; limiting moves loudness, so go round, ending on loudness
                loud = [A.win_db(x, sr, win_s=0.4) for x in xs]
                xs = [[v * A.undb(-L) for v in x] for x, L in zip(xs, loud)]
                pk = [_true_peak_db(x) for x in xs]
                if max(pk) - min(pk) <= 0.2 or i == 12:
                    break
                xs = _match_peaks(xs, sr)  # else only the peakier clip sits on the cap: a tell
        cap = max(_true_peak_db(x) for x in xs)
        ceil = -1.5 - random.Random("ceil:%s:%d" % (a.seed, t)).uniform(0, 3)  # no fixed -1.5 dB to spot in a file
        g = A.undb(ceil - cap)  # one gain for both, so the match holds and nothing passes -1 dBTP
        xs = [[v * g for v in x] for x in xs]
        order = xs if real_first else xs[::-1]
        for letter, x in zip("AB", order):
            A.write_wav(d / ("t%02d_%s.wav" % (t, letter)), A.Audio(sr, [x]), bits=24)
        la, lb = (A.win_db(x, sr, win_s=0.4) for x in order)
        pa, pb = (_true_peak_db(x) for x in order)
        flags = []
        if abs(la - lb) > 0.5:
            flags.append("LOUDNESS")
        if max(pa, pb) > -1.0:
            flags.append("PEAK")
        if abs(pa - pb) > 1.0:
            flags.append("PEAK_GAP")  # dense sounds keep their crest: a limiter only turns them down
        clean.append({"trial": t, "loud_a_db": round(la, 2), "loud_b_db": round(lb, 2), "diff_lu": round(abs(la - lb), 2),
                      "true_peak_a_db": round(pa, 2), "true_peak_b_db": round(pb, 2),
                      "seconds_a": round(len(order[0]) / sr, 3), "seconds_b": round(len(order[1]) / sr, 3), "flags": flags})
        key.append({"trial": t, "real": "A" if real_first else "B", "real_file": real, "made_file": made})
    (d / "key.json").write_bytes(json.dumps({"seed": a.seed, "question": "which one is the real recording?", "trials": key}, indent=1).encode())
    ok = not any(set(c["flags"]) - {"PEAK_GAP"} for c in clean)  # a crest gap is the sound itself; reported, not failed
    (d / "clean.json").write_bytes(json.dumps({"clean": ok, "trials": clean}, indent=1).encode())
    return {"ok": True, "out": str(d), "trials": n, "clean": ok, "flagged": [c["trial"] for c in clean if set(c["flags"]) - {"PEAK_GAP"}],
            "peak_gap": [c["trial"] for c in clean if "PEAK_GAP" in c["flags"]],
            "note": "play tNN_A then tNN_B; answer which is real; do not open key.json until scored"}


def binom_tail(hits, n):
    """One-sided p: the chance of hits or more right out of n by guessing."""
    return sum(math.comb(n, k) for k in range(hits, n + 1)) / 2 ** n


def review_score(folder, answers):
    kf = Path(folder) / "key.json"
    if not kf.is_file():
        raise Fail("review --score: no key.json in %s" % folder)
    key = json.loads(kf.read_text(encoding="utf-8"))["trials"]
    ans = re.sub(r"[\s,;]", "", (answers or "").upper())
    bad = sorted(set(ans) - set("AB"))
    if bad:
        raise Fail("review --score: answers take A or B only, got %s" % ", ".join(repr(b) for b in bad))
    if len(ans) != len(key):
        raise Fail("review --score: %d answers for %d trials" % (len(ans), len(key)))
    hits = sum(1 for k, x in zip(key, ans) if k["real"] == x)
    p = binom_tail(hits, len(key))
    return {"ok": True, "hits": hits, "n": len(key), "p": round(p, 4),
            "reading": "told apart (p < 0.05)" if p < 0.05 else "not told apart at this n"}


# ---- documents ----

def _cols(rows, fmt):
    if fmt == "csv":
        b = io.StringIO()
        csv.writer(b, lineterminator="\n").writerows(rows)
        return b.getvalue()
    head, body = rows[0], rows[1:]
    lines = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    lines += ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in body]
    return "\n".join(lines) + "\n"


def credits_for(d):
    owed, disclose, rows = [], [], []
    for s in d["sounds"]:
        for t in s.get("takes", []):
            for src in sources_of(t):
                lic = LICENCES.get(src.get("licence", "unknown"), LICENCES["unknown"])
                rows.append((s["id"], t["file"], src))
                if lic.get("attribution"):
                    line = '"%s" by %s (%s) %s' % (src.get("title") or t["file"], src.get("author") or "UNKNOWN", src.get("licence"), src.get("url") or "")
                    if line not in owed:
                        owed.append(line.strip())
                if src.get("ai_generated") and src.get("model") not in disclose:
                    disclose.append(src.get("model"))
    return owed, disclose, rows


def cmd_doc(a):
    d = load_list(a.list)
    fps = d.get("frame_rate") or 24
    if a.kind == "cue":
        rows = [["Cue", "Time", "Frame", "Sound", "Role", "Sync", "Kind", "Length s", "File", "Status"]]
        for s in sorted(d["sounds"], key=lambda s: s.get("at_s", 1e9)):
            at = s.get("at_s")
            pick = next((t for t in s.get("takes", []) if t.get("picked")), (s.get("takes") or [{}])[0])
            rows.append([s["id"], "" if at is None else "%.3f" % at, "" if at is None else int(round(at * fps)), s["event"], s.get("role", ""), s.get("sync_class", ""), s["kind"], s["length_s"], pick.get("file", ""), s["status"]])
        text = _cols(rows, a.format)
    elif a.kind == "impl":
        rows = [["Event", "Category", "Trigger", "Kind", "2D/3D", "Variations", "Files", "Pitch range", "Volume range", "No repeat", "Priority", "Max instances", "Distance", "Max voices", "Interval s", "Attack s", "Release s", "Mute paused", "Format", "Load"]]
        for s in d["sounds"]:
            r, pb = s.get("randomize", {}), s.get("playback", {})
            nr = r.get("no_repeat", 1)
            rows.append([s["event"], s.get("category", ""), s.get("trigger", ""), s["kind"], s.get("spatial", ""), s["variations"], len(s.get("takes", [])), r.get("pitch", "+/-1 st (start point)"), r.get("volume_db", r.get("volume", "+/-1.5 dB (start point)")), "yes" if nr is True else nr, s.get("priority", ""), s.get("max_instances", ""),
                         pb.get("distance", ""), pb.get("max_voices", ""), pb.get("interval_s", ""), pb.get("attack_s", ""), pb.get("release_s", ""), "yes" if pb.get("mute_paused") else "", s["format"], s.get("load", "")])
        text = _cols(rows, a.format)
    else:
        owed, disclose, rows = credits_for(d)
        lines = ["# Sound credits and licences: %s" % d.get("project", ""), "", "Generated from the sound list on %s." % today(), "", "## Attribution owed", ""]
        lines += ["- " + x for x in owed] or ["None."]
        lines += ["", "## AI tools used to make shipped sound", ""]
        lines += ["- " + str(x) for x in disclose] or ["None recorded."]
        lines += ["", "## Every file", "", "| Sound | File | Type | Source | Licence |", "|---|---|---|---|---|"]
        for sid, f, src in rows:
            lines.append("| %s | %s | %s | %s | %s |" % (sid, f, src.get("type", "?"), src.get("model") or src.get("recipe") or src.get("library") or src.get("title") or "?", src.get("licence", "unknown")))
        text = "\n".join(lines) + "\n"
    if a.out:
        Path(a.out).write_text(text, encoding="utf-8")
        return {"ok": True, "out": a.out}
    print(text, end="")
    return None


def cmd_ship(a):
    d = load_list(a.list)
    root = Path(a.list).resolve().parent
    block, warn, disclose = [], [], set()
    commercial = d.get("commercial")
    sell_pack = a.sell_as_pack
    files = 0
    owed, models, _ = credits_for(d)
    for s in d["sounds"]:
        takes = s.get("takes", [])
        if a.picked_only:
            picked = [t for t in takes if t.get("picked")]
            takes = picked or takes
        if s["status"] != "rejected" and not takes:
            warn.append("%s: no file yet" % s["id"])
        for t in takes:
            files += 1
            f = root / t["file"]
            if not f.exists():
                block.append("%s: file missing: %s" % (s["id"], t["file"]))
            elif t.get("sha256") and sha(f) != t["sha256"]:
                block.append("%s: %s changed after it was registered; provenance no longer matches" % (s["id"], t["file"]))
            for src in sources_of(t):
                name = src.get("licence", "unknown")
                lic = LICENCES.get(name, LICENCES["unknown"])
                who = "%s (%s, %s)" % (t["file"], s["id"], name)
                if name == "unknown" or name not in LICENCES:
                    block.append("%s: no known licence; find the source or replace the file" % who)
                elif commercial and lic.get("commercial") is False:
                    block.append("%s: not allowed in a commercial project: %s" % (who, lic["note"]))
                elif commercial and lic.get("commercial") is None:
                    block.append("%s: unclear, read the terms first: %s" % (who, lic["note"]))
                elif lic.get("note") and name not in ("cc-by", "cc-by-sa"):
                    warn.append("%s: %s" % (who, lic["note"]))
                if sell_pack and lic.get("resale") is not True:
                    block.append("%s: not cleared for sale as a sound pack" % who)
                if lic.get("edit") is False and t.get("processing"):
                    block.append("%s: edited, but the licence forbids derivatives" % who)
                if src.get("ai_generated"):
                    disclose.add(s["id"])
                    if not src.get("model"):
                        warn.append("%s: AI-made, but no model is recorded; a store or client may ask which one" % who)
    verdict = "BLOCKED" if block else ("CHECK" if warn else "CLEAR")
    res = {"ok": True, "answer": verdict, "files": files, "commercial": commercial, "blockers": sorted(set(block)), "warnings": sorted(set(warn)), "attribution_owed": owed, "ai_models": [m for m in models if m]}
    if disclose:
        res["disclosure"] = {"sounds": sorted(disclose), "steam": "Pre-Generated AI disclosure, content survey", "itch": "tag generative AI in the AI Disclosure section; a sound pack sold as a game asset must disclose too"}
    res["note"] = "a provenance record, not legal advice; store and licence wording changes, see references/rights.md"
    return res


def cmd_budget(a):
    d = load_list(a.list)
    root = Path(a.list).resolve().parent
    cats = {}
    savings = []
    for s in d["sounds"]:
        cat = (s.get("category") or s["kind"]).split("/")[0]
        c = cats.setdefault(cat, {"files": 0, "disk_kb": 0, "pcm_kb": 0})
        for t in s.get("takes", []):
            f = root / t["file"]
            if not f.exists():
                continue
            c["files"] += 1
            c["disk_kb"] += f.stat().st_size // 1024
            au = A.read_audio(f)
            c["pcm_kb"] += au.n * len(au.channels) * 2 // 1024
            m = A.measure(au)
            if len(au.channels) == 2 and all(abs(x - y) < 1e-4 for x, y in zip(au.channels[0][::50], au.channels[1][::50])):
                savings.append("%s: stereo with identical channels, make it mono" % t["file"])
            spare = m.get("end_silence_s", 0) + m.get("lead_silence_s", 0)
            if spare > 0.1:
                savings.append("%s: %.2f s of removable silence" % (t["file"], spare))
    for c in cats.values():
        c["adpcm_kb_est"] = c["pcm_kb"] * 2 // 7
    return {"ok": True, "categories": cats, "savings": savings[:20], "note": "estimates: ADPCM is about 3.5:1 of 16-bit PCM; compare with a real engine import before quoting"}


def cmd_voices(a):
    if not Path(a.log).is_file():
        raise Fail("no log at %s; it is a CSV of play calls with the columns t,id or t,id,dur" % a.log)
    return VO.report(load_list(a.list).get("sounds"), VO.read_log(a.log), a.pool, a.steal, a.protect)


def build_parser():
    p = argparse.ArgumentParser(prog="sfx.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=VERSION)
    sub = p.add_subparsers(dest="cmd", required=True)

    about = dict(re.findall(r"(?m)^  ([a-z][a-z-]+) +(\S.*)$", __doc__))

    def add(name, fn):
        c = sub.add_parser(name, description=about.get(name))
        c.set_defaults(fn=fn)
        return c

    def ov(c):
        c.add_argument("--override-licence", action="store_true", help="edit despite a no-derivatives licence; say why to the user")

    c = add("doctor", cmd_doctor)
    c.add_argument("--host")
    c = add("init", cmd_init)
    c.add_argument("list")
    c.add_argument("--project", required=True)
    c.add_argument("--use", required=True, choices=("game", "film", "video", "app", "library", "other"))
    c.add_argument("--commercial", required=True, choices=("yes", "no"))
    c.add_argument("--frame-rate", type=float, default=None)
    c.add_argument("--style")
    c.add_argument("--force", action="store_true")
    c = add("add", cmd_add)
    c.add_argument("list")
    c.add_argument("id")
    c.add_argument("--event", required=True)
    c.add_argument("--kind", required=True, choices=KINDS)
    c.add_argument("--length", type=float, required=True)
    c.add_argument("--variations", type=int, default=1)
    c.add_argument("--route", default="undecided")
    c.add_argument("--format", default="wav")
    c.add_argument("--category")
    c.add_argument("--brief")
    c.add_argument("--layers", help="comma-separated roles: transient,body,tail")
    c.add_argument("--loudness")
    c.add_argument("--sync-point", type=float, dest="sync_point")
    c.add_argument("--at", type=float)
    c.add_argument("--trigger")
    c.add_argument("--priority")
    c.add_argument("--max-instances", type=int, dest="max_instances")
    c.add_argument("--spatial", choices=("2D", "3D"))
    c.add_argument("--gain", type=float, help="dB applied by place")
    c.add_argument("--sync-class", dest="sync_class", choices=("tight", "loose", "bed"))
    c.add_argument("--role", choices=("hard", "background", "foley", "design", "ui"))
    c.add_argument("--pitch-range", dest="pitch_range", help="per-play pitch ratio low-high, e.g. 0.9-1.1")
    c.add_argument("--volume-range-db", dest="volume_range_db", help="per-play gain dB low-high, write --volume-range-db=-2-0 (a leading minus needs =)")
    c.add_argument("--no-repeat", dest="no_repeat", action="store_true", help="never play the same take twice in a row")
    c.add_argument("--dist", help="3D min-max distance in engine units, e.g. 0-30")
    c.add_argument("--max-voices", type=int, dest="max_voices", help="voice cap for the event")
    c.add_argument("--interval", help="sustainer replay interval s low-high, e.g. 0.2-0.7")
    c.add_argument("--attack", type=float, help="fade in seconds")
    c.add_argument("--release", type=float, help="fade out seconds")
    c.add_argument("--mute-paused", dest="mute_paused", action="store_true")
    add("validate", cmd_validate).add_argument("list")
    add("status", cmd_status).add_argument("list")
    c = add("plan", cmd_plan)
    c.add_argument("--axis", action="append", default=[], help="name=count, repeat per axis")
    c.add_argument("--variations", type=int, default=3)
    c.add_argument("--budget", type=int)
    c = add("synth", cmd_synth)
    c.add_argument("recipe", nargs="?")
    c.add_argument("--ask", help="plain words; prints the recipe and params that fit, or ok false and exit 2 (then use gen)")
    c.add_argument("--out", help="a .wav file for one take, or a folder")
    c.add_argument("--name")
    c.add_argument("--takes", type=int, default=1)
    c.add_argument("--seed", type=int, default=1)
    c.add_argument("--sr", type=int, default=44100)
    c.add_argument("--param", action="append", help="name=value for the recipe")
    c.add_argument("--mp4", help="also write an H.264+AAC MP4: the waveform with a playhead synced to the sound (needs ffmpeg)")
    c.add_argument("--rng", choices=("python", "splitmix"), help="python (default) or splitmix: portable SplitMix64, same as procwright")
    c.add_argument("--twice", action="store_true", help="render twice and check the takes are identical; writes nothing")
    c.add_argument("--range", type=int, metavar="N", help="expressive range over seeds 1..N; writes nothing")
    for k, h in (("hs", "sea: significant wave height m"), ("tp", "sea: peak period s"), ("wind", "sea: wind U10 m/s"), ("foam", "sea: whitecap cover 0..1"), ("seconds", "length s")):
        c.add_argument("--" + k, type=float, help=h)
    c = add("melody", cmd_melody)
    c.add_argument("--notes", type=int, choices=ME.COUNTS, help="length of a seeded tune (default 6)")
    c.add_argument("--play", help="your own tune instead, 3 to 16 notes, pitch:beats, e.g. 'A4:1 E4 G4:2'")
    c.add_argument("--instrument", default="ocarina", choices=sorted(ME.INSTRUMENTS))
    c.add_argument("--effect", choices=ME.EFFECTS, help="default follows the instrument")
    c.add_argument("--mood", default="mystic", choices=sorted(ME.MOODS), help="the five playable notes and the mode")
    c.add_argument("--tonic", default="D4")
    c.add_argument("--bpm", type=float, default=96.0)
    c.add_argument("--meter", type=int, default=4, choices=(3, 4), help="beats in a bar")
    c.add_argument("--bloom-bars", type=int, default=1, dest="bloom_bars", help="bars from the last note to the music")
    c.add_argument("--tail-bars", type=float, default=1.0, dest="tail_bars", help="how far the effect rings on into the music")
    c.add_argument("--seed", type=int, default=1)
    c.add_argument("--sr", type=int, default=44100)
    c.add_argument("--samples", action="store_true", help="also one WAV per playable note, for the player's own input")
    c.add_argument("--name")
    c.add_argument("--out", help="folder")
    c.add_argument("--mp4", help="also a waveform-playhead MP4 of tune and effect (needs ffmpeg)")
    c.add_argument("--check", nargs="+", metavar="FILE", help="melody.json files of one game: which tunes set each other off (exit 3)")
    c = add("patch", cmd_patch)
    c.add_argument("action", choices=("render", "validate", "check", "randomize", "starters"))
    c.add_argument("patch", nargs="?")
    c.add_argument("--out")
    c.add_argument("--seed", type=int)
    c.add_argument("--amount", type=float, default=0.3, help="randomize: 0..1 of the way to a random point in each range")
    c.add_argument("--sr", type=int)
    c.add_argument("--mp4", help="render: also write a waveform-playhead MP4 (needs ffmpeg)")
    c = add("fit", cmd_fit)
    c.add_argument("file")
    c.add_argument("--out")
    c.add_argument("--name")
    c.add_argument("--render", help="also render the fitted patch to this WAV")
    c.add_argument("--quick", action="store_true", help="one layer, no refinement")
    c.add_argument("--floor", action="store_true", help="render seeds 11 and 12, report their distance as the floor and the excess above it")
    ov(c)
    c = add("daw", cmd_daw)
    c.add_argument("action", choices=("detect", "export", "open", "bext"))
    c.add_argument("files", nargs="*")
    c.add_argument("--to", choices=("audacity", "lmms", "ardour", "all"), default="all")
    c.add_argument("--out")
    c.add_argument("--gap", type=float, default=0.5)
    c.add_argument("--description")
    c = add("gen", cmd_gen)
    c.add_argument("prompt", nargs="?", help="with --from it may be left out: the source's own prompt is used")
    c.add_argument("--from", dest="source", metavar="FILE", help="start from this sound: variations of a take, or a drawn or mouthed sketch that gives timing and pitch curve")
    c.add_argument("--change", type=float, help="with --from: 0.3 close to the source, 0.5 (default), 0.7 loose; above 0.8 little of it is left")
    c.add_argument("--seconds", type=float, help="default 3, or the source's length")
    c.add_argument("--takes", type=int, default=4)
    c.add_argument("--seed", type=int, default=1)
    c.add_argument("--out", default="takes")
    c.add_argument("--name", default="take")
    c.add_argument("--model", help="part of a checkpoint name")
    c.add_argument("--host")
    c.add_argument("--timeout", type=float, default=900)
    c.add_argument("--workflow-out", help="write the workflow here when no host can run it")
    ov(c)
    c = add("library", cmd_library)
    c.add_argument("files", nargs="+")
    c.add_argument("--licence", required=True)
    c.add_argument("--type", default="library", choices=("library", "recording", "generated", "other"))
    c.add_argument("--library")
    c.add_argument("--title")
    c.add_argument("--author")
    c.add_argument("--url")
    c.add_argument("--ai", choices=("yes", "no"), help="default: yes for --type generated, no for the rest")
    c.add_argument("--model", help="model or service that made the file")
    c.add_argument("--prompt")
    c.add_argument("--seed", type=int)
    c = add("register", cmd_register)
    c.add_argument("list")
    c.add_argument("id")
    c.add_argument("files", nargs="+")
    c = add("check", cmd_check)
    c.add_argument("files", nargs="*")
    c.add_argument("--list")
    c.add_argument("--id")
    c.add_argument("--seconds", type=float, help="expected sound length")
    c.add_argument("--loop", action="store_true")
    c.add_argument("--waive", help="comma-separated flags this brief allows, such as CLICK for crackle")
    c.add_argument("--mono", action="store_true", help="fold to mono and flag a loss over 3 dB; on by default for 3D sounds in a list")
    c.add_argument("--tone-match", help="a neighbouring recording: flag a fill whose bands do not match it")
    c.add_argument("--noise", action="store_true", help="noise-based sound: flag a repeating noise buffer (NOISE_PERIOD)")
    c.add_argument("--key", help="the music's key ('A minor', 'Eb major', 'E minor pentatonic') or notes 'A,C,E': flag a steady pitch off it (OFF_KEY)")
    c.add_argument("--json", action="store_true")
    c = add("tone", cmd_tone)
    c.add_argument("input")
    c.add_argument("--out", help="write a fill made from the stretch")
    c.add_argument("--seconds", type=float, help="fill length; a short stretch is crossfaded to reach it")
    c.add_argument("--min-seconds", type=float, default=5.0, help="flag a shorter stretch")
    c.add_argument("--override-licence", action="store_true")
    c = add("pop", cmd_pop)
    c.add_argument("input")
    c.add_argument("--out")
    c.add_argument("--fps", type=float, default=24.0)
    c.add_argument("--level", type=float, default=-20.0, help="pop level in dBFS")
    c.add_argument("--verify", action="store_true", help="measure existing pops, frames off the 2 s mark")
    c.add_argument("--tolerance", type=float, default=0.5, help="frames")
    c = add("set", cmd_set)
    c.add_argument("files", nargs="+")
    c.add_argument("--force", action="store_true", help="the set spans a force axis: flag FORCE_GAIN_ONLY when the louder takes are not brighter")
    add("timing", cmd_timing).add_argument("file")
    c = add("find", cmd_find)
    c.add_argument("query", help="the sound to match: a take, a sketch or a vocal imitation")
    c.add_argument("library", nargs="+", help="folders (searched with subfolders) or files")
    c.add_argument("--top", type=int, default=10)
    c.add_argument("--segments", action="store_true", help="split long files at their onsets and rank each take inside")
    c.add_argument("--segment-over", type=float, default=2.0, help="seconds: only files longer than this are split")
    c.add_argument("--segment-max", type=float, default=4.0, help="seconds: longest segment kept")
    c.add_argument("--env-weight", type=float, default=1.0, help="weight of the envelope gap against the spectrum gap")
    c.add_argument("--flat", action="store_true", help="do not search subfolders")
    c.add_argument("--max-files", type=int, default=5000)
    c = add("compare", cmd_compare)
    c.add_argument("ref")
    c.add_argument("test")
    c.add_argument("--floor", type=float, default=50.0, help="dB under the reference's loudest band cell that still counts")
    c.add_argument("--seconds", type=float, default=30.0, help="compare at most this much from the start")
    c.add_argument("--model-floor", metavar="TEST2", help="a second render of TEST with another seed: report the floor and judge the excess")
    c = add("onsets", cmd_onsets)
    c.add_argument("file")
    c.add_argument("--truth", help="truth.json from mixtest")
    c.add_argument("--tol-ms", type=float, default=30.0)
    c.add_argument("--merge-ms", type=float, default=100.0)
    c.add_argument("--rise-db", type=float, default=10.0, help="dB the level must jump over its local median; 10 from known-placement mixes, see references/thresholds.md")
    c = add("mixtest", cmd_mixtest)
    c.add_argument("--hits", required=True, help="a folder of one-shot WAVs, or one WAV")
    c.add_argument("--bed", required=True)
    c.add_argument("--snr", default="-9,-3,3,9", help="dB values, cycled over the hits")
    c.add_argument("--count", type=int, default=40)
    c.add_argument("--gap", type=float, default=0.6, help="seconds between hits, at least half the longest hit")
    c.add_argument("--seed", type=int, default=1)
    c.add_argument("--out", required=True)
    c = add("degrade", cmd_degrade)
    c.add_argument("input")
    c.add_argument("out")
    c.add_argument("--fault", required=True, choices=("click", "dc", "clip", "cut-head", "cut-tail", "seam", "noise", "pad"))
    c.add_argument("--amount", type=float)
    c.add_argument("--at", type=float)
    c.add_argument("--seed", type=int, default=1)
    c = add("edit", cmd_edit)
    c.add_argument("input")
    c.add_argument("out")
    c.add_argument("--op", required=True, choices=("tidy", "trim", "fade", "gain", "peak", "pitch", "stretch", "reverse", "convolve", "dc", "compress", "softclip") + EQ_OPS)
    c.add_argument("--hz", type=float, help="highpass, lowpass, bell: corner or centre frequency")
    c.add_argument("--q", type=float, help="filter Q (default 0.707 for pass filters, 1 for bell; higher is narrower)")
    c.add_argument("--stages", type=int, default=1, help="highpass, lowpass: filters in series, 12 dB per octave each (1 to 4)")
    c.add_argument("--ratio", type=float, default=6.0, help="compress: ratio above --value dB (default -6)")
    c.add_argument("--knee", type=float, default=0.0, help="compress: soft knee width in dB (0 = hard knee)")
    c.add_argument("--makeup", type=float, default=0.0, help="compress: make-up gain in dB after compression")
    c.add_argument("--value", type=float)
    c.add_argument("--start", type=float)
    c.add_argument("--end", type=float)
    c.add_argument("--fade-in", type=float, default=2.0, dest="fade_in")
    c.add_argument("--fade-out", type=float, default=20.0, dest="fade_out")
    c.add_argument("--ir")
    c.add_argument("--wet-db", type=float, default=0.0, dest="wet_db", help="convolve: wet level in dB against the dry RMS before the --value mix (default 0 = matched)")
    ov(c)
    c = add("layer", cmd_layer)
    c.add_argument("files", nargs="+")
    c.add_argument("--out", required=True)
    c.add_argument("--gains")
    c.add_argument("--offsets")
    c.add_argument("--align", default="peak", choices=("peak", "start"))
    c.add_argument("--recipe", choices=("bigger", "pitch", "offset"), help="build the layers from one file")
    ov(c)
    c = add("vary", cmd_vary)
    c.add_argument("files", nargs="+")
    c.add_argument("--out", required=True)
    c.add_argument("--name", default="var")
    c.add_argument("--count", type=int, default=6)
    c.add_argument("--pitch", type=float, default=1.0)
    c.add_argument("--gain", type=float, default=1.5)
    c.add_argument("--seed", type=int, default=1)
    ov(c)
    c = add("sequence", cmd_sequence)
    c.add_argument("files", nargs="+")
    c.add_argument("--out", required=True)
    c.add_argument("--count", type=int, default=8)
    c.add_argument("--gap", type=float, default=0.55)
    c.add_argument("--jitter", type=float, default=0.08)
    c.add_argument("--limp", type=float, default=1.03, help="factor for every second gap, 0.5 to 2: 1.03 makes it 3 percent longer, because feet differ")
    c.add_argument("--gain", type=float, default=2.0)
    c.add_argument("--breaks", help="comma-separated cut times; timing restarts after each")
    c.add_argument("--walkers", type=int, default=1, help="3+ = group bed: each walker gets its own phase and pace")
    c.add_argument("--seed", type=int, default=1)
    ov(c)
    c = add("loop", cmd_loop)
    c.add_argument("input")
    c.add_argument("out")
    c.add_argument("--crossfade", type=float, default=1.0)
    c.add_argument("--law", choices=["auto", "power", "gain"], default="auto", help="crossfade law: power for uncorrelated beds, gain for a hum or one take against itself; auto sets it from the head-tail correlation")
    ov(c)
    c = add("record-sheet", cmd_record_sheet)
    c.add_argument("list")
    c.add_argument("--out")
    c.add_argument("--all", action="store_true", help="every sound, not only those with a record route")
    c = add("avsync", cmd_avsync)
    c.add_argument("--video", required=True)
    c.add_argument("--audio", help="a separate mix; default is the video's own audio track")
    c.add_argument("--fps", type=float, default=25.0, help="rate the picture is read at")
    c.add_argument("--tol", type=float, default=1.0, help="match tolerance and lag limit, in frames")
    c.add_argument("--max-lag", type=float, default=0.5, dest="max_lag", help="largest offset in seconds counted toward the lag")
    c.add_argument("--json", action="store_true", help="accepted for symmetry; output is always JSON")
    c = add("scene", cmd_scene)
    c.add_argument("--plan", required=True, help="scene.json: duration, room, sources with file, keys [t, az, el, dist], gain_db; events with name, files, rate_per_min; listener (a camera track) with sources at pos [x, y, z]")
    c.add_argument("--out", required=True)
    c.add_argument("--report", help="also write the report JSON here")
    c.add_argument("--sr", type=int, default=48000)
    c.add_argument("--width", type=float, default=0.7, help="side level of the reverb return above 1 kHz; 0 is a mono tail")
    ov(c)
    c = add("place", cmd_place)
    c.add_argument("list")
    c.add_argument("--out")
    c.add_argument("--sr", type=int, default=48000)
    c = add("finish", cmd_finish)
    c.add_argument("input")
    c.add_argument("out")
    c.add_argument("--dest", required=True)
    c.add_argument("--ceiling", type=float)
    c.add_argument("--format")
    c.add_argument("--sr", type=int)
    c.add_argument("--bits", type=int, default=24, choices=(16, 24))
    c.add_argument("--keep-ends", action="store_true", dest="keep_ends", help="skip trim and fades, as for a loop")
    ov(c)
    c = add("level", cmd_level)
    c.add_argument("files", nargs="+")
    c.add_argument("--out", required=True, help="folder for the levelled WAVs")
    c.add_argument("--target", type=float, default=-18.0, help="loudness target, dB of the loudest 50 ms window RMS")
    c.add_argument("--strength", type=float, default=0.75, help="0..1 of the way to target; 1 flattens every sound")
    c.add_argument("--ceiling", type=float, default=-1.0, help="peak ceiling dBFS no gain may pass")
    c.add_argument("--offset", action="append", help="PATTERN=dB on file names, e.g. hover_*=-6; first match wins")
    ov(c)
    c = add("name", cmd_name)
    c.add_argument("--check", nargs="+")
    c.add_argument("--style", default="ucs", choices=("ucs", "short"))
    c.add_argument("--fx")
    c.add_argument("--catid")
    c.add_argument("--creator")
    c.add_argument("--source")
    c.add_argument("--user")
    c.add_argument("--index", type=int)
    c = add("sheet", cmd_sheet)
    c.add_argument("files", nargs="+")
    c.add_argument("--out", required=True)
    c.add_argument("--width", type=int, default=900)
    c = add("review", cmd_review)
    c.add_argument("files", nargs="*")
    c.add_argument("--out")
    c.add_argument("--blind", action="store_true", help="blind A/B kit from --pairs REAL,MADE into --out DIR, with key.json and clean.json")
    c.add_argument("--pairs", nargs="+", metavar="REAL,MADE")
    c.add_argument("--seed", type=int, default=1)
    c.add_argument("--no-match", action="store_true", help="blind: skip loudness matching (to test the clean report)")
    c.add_argument("--score", metavar="DIR", help="score answers against DIR/key.json: hits, n, one-sided binomial p")
    c.add_argument("--answers", help="one letter per trial, e.g. ABBA")
    c.add_argument("--gap", type=float, default=0.6)
    c.add_argument("--match", action="store_true", help="match peaks for a fair listen")
    c = add("doc", cmd_doc)
    c.add_argument("list")
    c.add_argument("--kind", required=True, choices=("cue", "impl", "credits"))
    c.add_argument("--format", default="md", choices=("md", "csv"))
    c.add_argument("--out")
    c = add("ship", cmd_ship)
    c.add_argument("list")
    c.add_argument("--picked-only", action="store_true")
    c.add_argument("--sell-as-pack", action="store_true")
    add("budget", cmd_budget).add_argument("list")
    c = add("voices", cmd_voices)
    c.add_argument("list")
    c.add_argument("--log", required=True, help="CSV of play calls: t (seconds), id, and dur when a call does not last length_s")
    c.add_argument("--pool", type=int, required=True, help="voices the engine plays at once")
    c.add_argument("--steal", default="oldest", choices=("oldest", "newest"), help="between equal priorities: stop the oldest voice, or refuse the new call")
    c.add_argument("--protect", type=float, default=80, help="flag any loss at or above this priority")
    return p


def main(argv=None):
    a = build_parser().parse_args(argv)
    try:
        res = a.fn(a)
    except (Fail, A.AudioError, ValueError) as e:
        print(json.dumps({"ok": False, "error": str(e)}))
        return 1
    if res is not None:
        print(json.dumps(res, ensure_ascii=True))
        if not res.get("ok", True):
            return res.get("exit", 1)
    return 0


if __name__ == "__main__":
    sys.exit(main())
