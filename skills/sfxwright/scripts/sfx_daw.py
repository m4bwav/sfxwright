"""Bridges to open-source audio editors: find them, export takes into their project files, embed provenance.

Stdlib only. Every export is plain text or XML that the app opens itself; nothing here drives a GUI.
- Audacity 3.x: a .lof list (opens each WAV as its own track, at an offset) and a label track .txt.
  Its .aup3 is an undocumented SQLite store, so it is never written.
- LMMS: a .mmp (plain XML) with one AudioFileProcessor track per take.
- Ardour: no session is written (its XML is version-bound); `open` hands the files to Ardour's import instead.
- Any editor: a BWF bext chunk inside the WAV carries the description and provenance.
"""
import os
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

APPS = {
    "audacity": {"exe": ["audacity", "audacity4"], "win": ["Audacity 4/bin/Audacity4.exe", "Audacity/Audacity.exe"], "mac": ["Audacity.app"]},
    "lmms": {"exe": ["lmms"], "win": ["LMMS/lmms.exe"], "mac": ["LMMS.app"]},
    "ardour": {"exe": ["ardour8", "ardour9", "ardour7", "ardour"], "win": ["Ardour 8/bin/ardour.exe", "Ardour8/bin/ardour.exe", "Ardour 9/bin/ardour.exe"], "mac": ["Ardour8.app", "Ardour9.app"]},
}


def find_app(name):
    """Path to the app's executable or bundle, or None."""
    spec = APPS[name]
    env = os.environ.get("SFX_%s" % name.upper())
    if env and Path(env).exists():
        return env
    for exe in spec["exe"]:
        p = shutil.which(exe)
        if p:
            return p
    if sys.platform == "win32":
        roots = [os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        for r in filter(None, roots):
            for rel in spec["win"]:
                p = Path(r) / rel
                if p.exists():
                    return str(p)
            if name == "ardour":
                for d in sorted(Path(r).glob("Ardour*"), reverse=True):
                    p = d / "bin" / "ardour.exe"
                    if p.exists():
                        return str(p)
    elif sys.platform == "darwin":
        for rel in spec["mac"]:
            for root in ("/Applications", str(Path.home() / "Applications")):
                p = Path(root) / rel
                if p.exists():
                    return str(p)
    return None


def detect():
    return {n: find_app(n) for n in APPS}


def _dur(path):
    import sfx_audio as A
    au = A.read_audio(path)
    return au.n / float(au.sr)


def lay_out(files, gap_s=0.5):
    """Place takes end to end with a gap: [(path, start_s, length_s)]."""
    out, t = [], 0.0
    for f in files:
        d = _dur(f)
        out.append((str(Path(f).resolve()), t, d))
        t += d + gap_s
    return out


def audacity_lof(placed, out):
    lines = ['file "%s" offset %.6f' % (p, s) for p, s, _ in placed]
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def audacity_labels(placed, out, notes=None):
    notes = notes or {}
    lines = []
    for p, s, d in placed:
        label = Path(p).stem + (" | " + notes[p] if notes.get(p) else "")
        lines.append("%.6f\t%.6f\t%s" % (s, s + d, label.replace("\t", " ")))
    Path(out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def lmms_project(placed, out, bpm=120):
    """LMMS .mmp: one AudioFileProcessor track per take, a pattern at its start (192 ticks a bar of 4/4)."""
    ticks_per_s = 192.0 / (4 * 60.0 / bpm)
    root = ET.Element("lmms-project", version="1.0", creator="sfxwright", type="song")
    ET.SubElement(root, "head", bpm=str(bpm), timesig_numerator="4", timesig_denominator="4", mastervol="100", masterpitch="0")
    song = ET.SubElement(root, "song")
    tc = ET.SubElement(song, "trackcontainer", type="song")
    for p, s, d in placed:
        tr = ET.SubElement(tc, "track", type="0", name=Path(p).stem, muted="0", solo="0")
        it = ET.SubElement(tr, "instrumenttrack", vol="100", pan="0", basenote="57", pitch="0", pitchrange="1", fxch="0", usemasterpitch="1")
        ins = ET.SubElement(it, "instrument", name="audiofileprocessor")
        ET.SubElement(ins, "audiofileprocessor", src=p.replace("\\", "/"), amp="100", reversed="0", looped="0", sframe="0", eframe="1", stutter="0", interp="1")
        pat = ET.SubElement(tr, "pattern", pos=str(int(round(s * ticks_per_s))), muted="0", steps="16", name=Path(p).stem, type="1")
        ET.SubElement(pat, "note", pos="0", len=str(max(1, int(round(d * ticks_per_s)))), key="57", vol="100", pan="0")
    ET.SubElement(song, "trackcontainer", type="bbtrackcontainer")
    ET.indent(root)
    Path(out).write_bytes(b'<?xml version="1.0"?>\n<!DOCTYPE lmms-project>\n' + ET.tostring(root, encoding="utf-8"))
    return out


def _chunks(data):
    i = 12
    while i + 8 <= len(data):
        cid, size = data[i:i + 4], struct.unpack("<I", data[i + 4:i + 8])[0]
        yield cid, i, size
        i += 8 + size + (size & 1)


def write_bext(path, description, originator="sfxwright", date="", coding_history=""):
    """Put (or replace) a BWF bext chunk before the data chunk. Fields are cut to their fixed widths."""
    data = Path(path).read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise ValueError("%s is not a RIFF WAVE file" % path)
    keep = []
    for cid, i, size in _chunks(data):
        if cid != b"bext":
            keep.append((cid, data[i:i + 8 + size + (size & 1)]))
    d, t = (date or "")[:10], ""

    def fix(s, n):
        return s.encode("ascii", "replace")[:n].ljust(n, b"\0")

    body = fix(description, 256) + fix(originator, 32) + fix("", 32) + fix(d, 10) + fix(t, 8)
    body += struct.pack("<IIH", 0, 0, 1) + b"\0" * 64 + struct.pack("<hhhhh", 0x7FFF, 0x7FFF, 0x7FFF, 0x7FFF, 0x7FFF) + b"\0" * 180
    body += coding_history.encode("ascii", "replace")
    if len(body) & 1:
        body += b"\0"
    bext = b"bext" + struct.pack("<I", len(body)) + body
    parts = []
    for cid, raw in keep:
        if cid == b"data":
            parts.append(bext)
            bext = b""
        parts.append(raw)
    rest = b"WAVE" + b"".join(parts)
    Path(path).write_bytes(b"RIFF" + struct.pack("<I", len(rest)) + rest)
    return path


def read_bext(path):
    data = Path(path).read_bytes()
    for cid, i, size in _chunks(data):
        if cid == b"bext":
            b = data[i + 8:i + 8 + size]
            s = lambda a, z: b[a:z].split(b"\0")[0].decode("ascii", "replace")
            return {"description": s(0, 256), "originator": s(256, 288), "date": s(320, 330), "coding_history": b[602:].split(b"\0")[0].decode("ascii", "replace")}
    return None


def open_in(app, files):
    """Start the app with the files (Audacity opens .lof/.wav, LMMS a .mmp, Ardour imports nothing from argv: it is just started)."""
    exe = find_app(app)
    if not exe:
        raise FileNotFoundError("%s not found; set SFX_%s to its executable" % (app, app.upper()))
    if sys.platform == "darwin" and exe.endswith(".app"):
        cmd = ["open", "-a", exe] + list(files)
    else:
        cmd = [exe] + ([] if app == "ardour" else list(files))
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return cmd
