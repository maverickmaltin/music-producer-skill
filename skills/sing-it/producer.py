#!/usr/bin/env python3
"""The Music Producer tool, for the music-producer skills.

Plain Python 3.9 or newer, with nothing to install. The cover, the finishing and the video use
ffmpeg (free).

  producer.py doctor                          what this computer has: ffmpeg, MP3, fonts
  producer.py genres [trap]                   the genres: the sound, the tempo, the voice
  producer.py new "Title" --genre pop         a folder for the song (it becomes the one you're on)
  producer.py new "Title" --diss "Jake"       ...a diss track about Jake
  producer.py check                           checks lyrics.txt (format, flow, length) and the sound
  producer.py make [--beat] [--cheap]         the request for the music model, and the free copy-paste page
  producer.py add FILE|URL|--latest           adds a take you made (an MP3 from Higgsfield, ElevenMusic, Suno)
  producer.py cover [--look diss] [--art X]   the cover art, 3000x3000
  producer.py finish [--take 2]               the finished song: mastered MP3 with the cover, and a video
  producer.py status                          the song you're on, and what's next
  producer.py list                            every song

Add --song FOLDER to any command to work on another song.
"""

import argparse
import datetime
import glob
import html
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODEL = "elevenlabs_music_v2_5"
MODEL_CHEAP = "elevenlabs_music_v2"
PRICE = {MODEL: 0.1453, MODEL_CHEAP: 0.064}   # Higgsfield credits a second, December 2026
LYRIC_MAX = 120                                # seconds: the longest song with your own lyrics on Higgsfield
LINES_MAX = 31                                 # lines of your own lyrics Higgsfield's music models take, the
                                               # [section] tags counted and blank lines not: 32 fails, at any
                                               # length, with just "Something went wrong" (tested December 2026)
STYLE_WARN = 450
LYRICS_WARN = 3000
COVER = 3000
AUDIO_EXT = (".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".aiff", ".aif", ".caf", ".webm")
PHOTO_EXT = (".png", ".jpg", ".jpeg", ".webp", ".heic", ".heif", ".gif", ".bmp", ".tif", ".tiff", ".avif")
NO_FFMPEG = ("The cover, the finishing and the video need ffmpeg, a free audio and video tool, and it isn't on "
             "this computer. Mac with Homebrew: brew install ffmpeg. Windows: winget install --id Gyan.FFmpeg. "
             "Linux: sudo apt install ffmpeg. Then run doctor again.")


# ---------------------------------------------------------------- small helpers

def out(tag, msg=""):
    print(f"{tag:<10} {msg}".rstrip())


def die(msg):
    print(f"STOP       {msg}")
    sys.exit(1)


def read_json(path):
    path = Path(path)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        die(f"There's no {path.name} in {path.parent}.")
    except json.JSONDecodeError as e:
        die(f"{path.name} isn't valid JSON (line {e.lineno}, column {e.colno}): {e.msg}.")


def dumps(o, ind=0):
    """JSON with two-space indents that keeps short lists on one line."""
    sp = "  " * ind
    if isinstance(o, dict):
        if not o:
            return "{}"
        return "{\n" + ",\n".join(f"{sp}  {json.dumps(str(k), ensure_ascii=False)}: {dumps(v, ind + 1)}"
                                  for k, v in o.items()) + "\n" + sp + "}"
    if isinstance(o, list):
        if not o:
            return "[]"
        flat = json.dumps(o, ensure_ascii=False)
        if all(not isinstance(x, (dict, list)) for x in o) and len(flat) <= 72:
            return flat
        return "[\n" + ",\n".join(f"{sp}  {dumps(x, ind + 1)}" for x in o) + "\n" + sp + "]"
    return json.dumps(o, ensure_ascii=False)


def write_json(path, data):
    Path(path).write_text(dumps(data) + "\n", encoding="utf-8")


def ascii_id(s):
    s = re.sub(r"['\u2019]", "", unicodedata.normalize("NFKD", str(s))).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def slugify(s):
    return ascii_id(s)[:48].strip("-") or "song"


def safe_name(s):
    s = re.sub(r'[\\/:*?"<>|\x00-\x1f]', "", str(s)).strip().strip(".")
    return s[:80] or "song"


def mmss(t):
    m, s = divmod(int(round(max(0.0, t))), 60)
    return f"{m}:{s:02d}"


def parse_len(v):
    """'1:30', '90', '90s' or 90 -> seconds."""
    if v is None or v == "":
        return None
    if isinstance(v, (int, float)):
        return float(v)
    m = re.fullmatch(r"\s*(\d+):(\d{1,2})\s*", str(v))
    if m:
        return int(m.group(1)) * 60 + int(m.group(2))
    m = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*s?\s*", str(v))
    if m:
        return float(m.group(1))
    die(f'"{v}" isn\'t a length. Write it like 1:30 or 90.')


def q(expr):
    s = str(expr)
    return f"'{s}'" if any(ch in s for ch in ",;[]") else s


def col(c, alpha=None):
    c = str(c or "#FFFFFF").strip()
    v = "0x" + c.lstrip("#").upper() if c.startswith("#") else c
    return f"{v}@{alpha}" if alpha is not None else v


def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    t = 0.0 if t < 0 else 1.0 if t > 1 else t
    return tuple(int(a[i] + (b[i] - a[i]) * t + 0.5) for i in range(len(a)))


def grad(stops, t):
    if t <= stops[0][0]:
        return stops[0][1]
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            return mix(c0, c1, (t - t0) / max(1e-6, t1 - t0))
    return stops[-1][1]


def luminance(h):
    r, g, b = (v / 255.0 for v in rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def rel(base, p):
    try:
        return Path(p).resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return str(p)


_GENRES = None


def genres():
    global _GENRES
    if _GENRES is None:
        _GENRES = read_json(HERE / "genres.json")
    return _GENRES


def find_genre(name):
    """The genre id for a name or an alias, or None."""
    if not name:
        return None
    g = genres()
    k = str(name).strip().lower()
    if k in g:
        return k
    kid = ascii_id(k)
    for gid, G in g.items():
        if kid == gid or k == G["name"].lower() or k in [a.lower() for a in G.get("aliases", [])]:
            return gid
    for gid, G in g.items():
        if kid and (kid in gid or gid in kid):
            return gid
    return None


# ---------------------------------------------------------------- where songs live

def music_home():
    env = os.environ.get("MUSIC_HOME")
    if env:
        return Path(env).expanduser()
    if (Path.home() / "Music").is_dir():
        return Path.home() / "Music" / "Music Producer"
    return Path.home() / "Music Producer"


def set_current(folder):
    h = music_home()
    h.mkdir(parents=True, exist_ok=True)
    (h / ".current").write_text(str(Path(folder).resolve()), encoding="utf-8")


def resolve_song(args, must=True):
    if getattr(args, "song", None):
        p = Path(args.song).expanduser().resolve()
        if p.is_file():
            p = p.parent
        if not (p / "song.json").exists():
            die(f"There's no song in {p} (no song.json).")
        return p
    if (Path.cwd() / "song.json").exists():
        return Path.cwd()
    cur = music_home() / ".current"
    if cur.exists():
        p = Path(cur.read_text(encoding="utf-8").strip())
        if (p / "song.json").exists():
            return p
    if must:
        die('There\'s no song yet. Start one: producer.py new "Your Title" --genre pop')
    return None


SONG_KEYS = {"title": "", "artist": "", "genre": "pop", "bpm": None, "key": None, "sound": "", "voice": "",
             "mood": "", "language": "English", "clean": True, "length": "", "diss": None, "look": "",
             "color": "", "cover_art": "", "takes": [], "pick": 0}


def load_song(args):
    d = resolve_song(args)
    raw = read_json(d / "song.json")
    if not isinstance(raw, dict):
        die("song.json should be an object: {\"title\": ..., \"genre\": ...}.")
    s = dict(SONG_KEYS)
    s.update(raw)
    s["takes"] = [t for t in (s.get("takes") or []) if isinstance(t, dict) and t.get("file")]
    gid = find_genre(s.get("genre")) or "pop"
    G = dict(genres()[gid])
    G["id"] = gid
    if not s.get("bpm"):
        s["bpm"] = G["bpm"]
    try:
        s["bpm"] = int(round(float(s["bpm"])))
    except (TypeError, ValueError):
        die(f'"bpm" in song.json should be a number, like {G["bpm"]}.')
    if not 40 <= s["bpm"] <= 220:
        die(f'"bpm" is {s["bpm"]}: songs sit between about 60 and 200.')
    if s.get("key") is None:
        s["key"] = G.get("key", "")
    return d, s, G


def save_song(d, s):
    keep = {k: s[k] for k in SONG_KEYS if k in s}
    raw = read_json(d / "song.json")
    for k, v in raw.items():          # keys we don't know stay as they are
        if k not in keep:
            keep[k] = v
    write_json(d / "song.json", keep)


def fresh_work(d, name=".producer-work"):
    w = d / name
    if w.exists():
        shutil.rmtree(w, ignore_errors=True)
    w.mkdir(parents=True)
    return w


# ---------------------------------------------------------------- ffmpeg

_FF = None


def ffmpeg(required=True):
    global _FF
    if _FF:
        return _FF
    cands = [os.environ.get("PRODUCER_FFMPEG"), shutil.which("ffmpeg")]
    try:
        import imageio_ffmpeg  # optional: pip install imageio-ffmpeg
        cands.append(imageio_ffmpeg.get_ffmpeg_exe())
    except Exception:
        pass
    cands += ["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg"]
    cands += sorted(glob.glob(str(Path.home() / ".nvm/versions/node/*/bin/ffmpeg")), reverse=True)
    for c in cands:
        if c and Path(c).is_file() and os.access(c, os.X_OK):
            _FF = c
            return c
    if required:
        die(NO_FFMPEG)
    return None


def run_ff(args, what, cwd=None):
    cmd = [ffmpeg(), "-hide_banner", "-loglevel", "error", "-y"] + [str(a) for a in args]
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        tail = "\n".join(r.stderr.strip().splitlines()[-6:])
        die(f"ffmpeg couldn't {what}.\n{tail}")
    return r


def ff_log(args):
    """Runs ffmpeg for its measurements and returns what it printed."""
    cmd = [ffmpeg(), "-hide_banner", "-nostats"] + [str(a) for a in args]
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace").stderr


def probe(path):
    s = ff_log(["-i", str(path)])
    info = {"duration": 0.0, "audio": False, "video": False, "width": 0, "height": 0}
    m = re.search(r"Duration: (\d+):(\d+):(\d+(?:\.\d+)?)", s)
    if m:
        info["duration"] = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    for line in s.splitlines():
        if "Stream #" not in line:
            continue
        if "Audio:" in line:
            info["audio"] = True
        elif "Video:" in line and "attached pic" not in line and not info["video"]:
            m2 = re.search(r"[ ,](\d{2,5})x(\d{2,5})(?=[ ,\[]|$)", line)
            if m2:
                info["video"] = True
                info["width"], info["height"] = int(m2.group(1)), int(m2.group(2))
    return info


def loudness(path):
    """Integrated loudness (LUFS) and true peak (dBTP) of a sound."""
    s = ff_log(["-i", str(path), "-vn", "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"])
    i = re.findall(r"I:\s+(-?[\d.]+|-inf) LUFS", s)
    p = re.findall(r"Peak:\s+(-?[\d.]+|-inf) dBFS", s)
    lufs = float(i[-1]) if i and i[-1] != "-inf" else None
    peak = float(p[-1]) if p and p[-1] != "-inf" else None
    return lufs, peak


def ff_features():
    ff = ffmpeg(required=False)
    if not ff:
        return None
    v = subprocess.run([ff, "-hide_banner", "-version"], capture_output=True, text=True, errors="replace").stdout
    f = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True, errors="replace").stdout
    e = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True, errors="replace").stdout
    m = re.search(r"ffmpeg version (\S+)", v)
    return {"path": ff, "version": m.group(1) if m else "?", "mp3": "libmp3lame" in e, "x264": "libx264" in e,
            "drawtext": " drawtext " in f, "loudnorm": " loudnorm " in f, "showwaves": " showwaves " in f}


# ---------------------------------------------------------------- pictures

def image_size(path):
    """Width and height of a PNG, JPEG, GIF or WebP, read from the file itself."""
    try:
        with open(path, "rb") as f:
            d = f.read(4 * 1024 * 1024)
    except OSError:
        return None
    if d[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", d[16:24])
    if d[:6] in (b"GIF87a", b"GIF89a"):
        return struct.unpack("<HH", d[6:10])
    if d[:4] == b"RIFF" and d[8:12] == b"WEBP":
        kind = d[12:16]
        if kind == b"VP8X":
            return 1 + int.from_bytes(d[24:27], "little"), 1 + int.from_bytes(d[27:30], "little")
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", d[26:30])
            return w & 0x3FFF, h & 0x3FFF
        if kind == b"VP8L":
            b = int.from_bytes(d[21:25], "little")
            return (b & 0x3FFF) + 1, ((b >> 14) & 0x3FFF) + 1
        return None
    if d[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(d):
            if d[i] != 0xFF:
                i += 1
                continue
            mk = d[i + 1]
            if mk in (0xD8, 0x01) or 0xD0 <= mk <= 0xD7 or mk == 0xFF:
                i += 1 if mk == 0xFF else 2
                continue
            seg = struct.unpack(">H", d[i + 2:i + 4])[0]
            if 0xC0 <= mk <= 0xCF and mk not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", d[i + 5:i + 9])
                return w, h
            i += 2 + seg
    return None


def convert_photo(src, dst, max_side=3000):
    """Copies a picture to dst as a JPEG no bigger than max_side (HEIC from an iPhone too, on a Mac)."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    size = image_size(src)
    if src.suffix.lower() in (".jpg", ".jpeg") and size and max(size) <= max_side:
        shutil.copyfile(src, dst)
        return
    if shutil.which("sips"):
        r = subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "92", "-Z", str(max_side),
                            str(src), "--out", str(dst)], capture_output=True, text=True)
        if r.returncode == 0 and dst.exists() and dst.stat().st_size > 0:
            return
    if ffmpeg(required=False):
        r = subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-frames:v", "1",
                            "-vf", f"scale='min({max_side},iw)':'min({max_side},ih)':force_original_aspect_ratio=decrease",
                            "-q:v", "2", str(dst)], capture_output=True, text=True, errors="replace")
        if r.returncode == 0 and dst.exists() and dst.stat().st_size > 0:
            return
    die(f"Couldn't read the picture {src.name}. Save it as a JPG or PNG and try again.")


def pam(path, w, h, fn, alpha=False):
    """A picture drawn by fn(x, y) -> (r, g, b[, a]), x and y from 0 to 1, saved as a PAM file ffmpeg reads."""
    buf = bytearray()
    xs = [(i + 0.5) / w for i in range(w)]
    for j in range(h):
        y = (j + 0.5) / h
        for x in xs:
            buf.extend(fn(x, y))
    kind = "RGB_ALPHA" if alpha else "RGB"
    head = f"P7\nWIDTH {w}\nHEIGHT {h}\nDEPTH {4 if alpha else 3}\nMAXVAL 255\nTUPLTYPE {kind}\nENDHDR\n"
    Path(path).write_bytes(head.encode("ascii") + bytes(buf))


# ---------------------------------------------------------------- fonts

_WIN = os.environ.get("WINDIR", "C:/Windows").replace("\\", "/") + "/Fonts/"
_MAC = "/System/Library/Fonts/Supplemental/"
FONT_FILES = {
    "impact": [_MAC + "Impact.ttf", _WIN + "impact.ttf"],
    "condensed": [_MAC + "DIN Condensed Bold.ttf", _MAC + "Arial Narrow Bold.ttf", _WIN + "ARIALNB.TTF", _WIN + "arialnb.ttf"],
    "serif": [_MAC + "Georgia Bold.ttf", _MAC + "Times New Roman Bold.ttf", _WIN + "georgiab.ttf", _WIN + "timesbd.ttf"],
    "sans": [_MAC + "Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf", _WIN + "arialbd.ttf"],
    "black": [_MAC + "Arial Black.ttf", _WIN + "ariblk.ttf"],
    "light": [_MAC + "Arial.ttf", "/Library/Fonts/Arial.ttf", _WIN + "arial.ttf"],
}
FONT_NAMES = {  # looked for anywhere in the usual font folders (Linux, and fonts you've installed)
    "impact": ["Impact.ttf", "Anton-Regular.ttf", "LiberationSansNarrow-Bold.ttf", "DejaVuSansCondensed-Bold.ttf"],
    "condensed": ["LiberationSansNarrow-Bold.ttf", "DejaVuSansCondensed-Bold.ttf"],
    "serif": ["LiberationSerif-Bold.ttf", "DejaVuSerif-Bold.ttf"],
    "sans": ["LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "black": ["LiberationSans-Bold.ttf", "DejaVuSans-Bold.ttf"],
    "light": ["LiberationSans-Regular.ttf", "DejaVuSans.ttf"],
}
FONT_NEXT = {"impact": "condensed", "condensed": "sans", "serif": "sans", "black": "sans", "light": "sans", "sans": None}
_FONT_INDEX = None
_FONT_FOUND = {}


def _font_index():
    global _FONT_INDEX
    if _FONT_INDEX is None:
        _FONT_INDEX = {}
        roots = ["/usr/share/fonts", "/usr/local/share/fonts", str(Path.home() / ".fonts"),
                 str(Path.home() / ".local/share/fonts"), str(Path.home() / "Library/Fonts"), "/Library/Fonts"]
        for root in roots:
            for dp, _dn, fn in os.walk(root):
                for f in fn:
                    if f.lower().endswith((".ttf", ".otf")):
                        _FONT_INDEX.setdefault(f.lower(), os.path.join(dp, f))
    return _FONT_INDEX


def find_font(kind, quiet=False):
    if kind in _FONT_FOUND:
        return _FONT_FOUND[kind]
    k = kind
    while k:
        for p in FONT_FILES.get(k, []):
            if Path(p).is_file():
                _FONT_FOUND[kind] = Path(p)
                return Path(p)
        idx = _font_index()
        for n in FONT_NAMES.get(k, []):
            if n.lower() in idx:
                _FONT_FOUND[kind] = Path(idx[n.lower()])
                return _FONT_FOUND[kind]
        k = FONT_NEXT.get(k)
    idx = _font_index()
    if idx:
        p = Path(sorted(idx.values())[0])
        _FONT_FOUND[kind] = p
        return p
    if quiet:
        return None
    die("There are no fonts this tool can use (.ttf). Install one (on Linux: sudo apt install fonts-liberation).")


def fonts():
    return {k: find_font(k) for k in ("impact", "condensed", "serif", "sans", "black", "light")}


class TTF:
    """Just enough of a TrueType font to measure text, so titles fit exactly."""

    def __init__(self, path):
        self.upm, self.adv, self.cmap, self.ok = 1000, [], {}, False
        try:
            self._load(Path(path).read_bytes())
            self.ok = bool(self.adv and self.cmap)
        except Exception:
            self.ok = False

    def _load(self, d):
        base = struct.unpack(">I", d[12:16])[0] if d[:4] == b"ttcf" else 0
        n = struct.unpack(">H", d[base + 4:base + 6])[0]
        t = {}
        for i in range(n):
            r = base + 12 + 16 * i
            t[d[r:r + 4].decode("latin-1")] = struct.unpack(">II", d[r + 8:r + 16])
        ho = t["head"][0]
        self.upm = struct.unpack(">H", d[ho + 18:ho + 20])[0] or 1000
        hh = t["hhea"][0]
        nh = struct.unpack(">H", d[hh + 34:hh + 36])[0]
        mo = t["hmtx"][0]
        self.adv = [struct.unpack(">H", d[mo + 4 * i:mo + 4 * i + 2])[0] for i in range(nh)]
        co = t["cmap"][0]
        nsub = struct.unpack(">H", d[co + 2:co + 4])[0]
        best = None
        for i in range(nsub):
            pid, eid, off = struct.unpack(">HHI", d[co + 4 + 8 * i:co + 12 + 8 * i])
            fmt = struct.unpack(">H", d[co + off:co + off + 2])[0]
            score = {(3, 10): 4, (0, 4): 4, (3, 1): 3, (0, 3): 3}.get((pid, eid), 1 if pid == 0 else 0)
            if fmt in (4, 12) and (best is None or score > best[0]):
                best = (score, co + off, fmt)
        if not best:
            return
        _s, so, fmt = best
        if fmt == 4:
            segx2 = struct.unpack(">H", d[so + 6:so + 8])[0]
            seg = segx2 // 2
            ends = struct.unpack(f">{seg}H", d[so + 14:so + 14 + segx2])
            starts = struct.unpack(f">{seg}H", d[so + 16 + segx2:so + 16 + 2 * segx2])
            deltas = struct.unpack(f">{seg}h", d[so + 16 + 2 * segx2:so + 16 + 3 * segx2])
            rpos = so + 16 + 3 * segx2
            ros = struct.unpack(f">{seg}H", d[rpos:rpos + segx2])
            for k in range(seg):
                s, e, dl, ro = starts[k], ends[k], deltas[k], ros[k]
                if s == 0xFFFF:
                    continue
                for c in range(s, min(e, 0x2FFF) + 1):
                    if ro == 0:
                        g = (c + dl) & 0xFFFF
                    else:
                        gp = rpos + 2 * k + ro + 2 * (c - s)
                        g = struct.unpack(">H", d[gp:gp + 2])[0]
                        if g:
                            g = (g + dl) & 0xFFFF
                    if g:
                        self.cmap[c] = g
        else:
            ng = struct.unpack(">I", d[so + 12:so + 16])[0]
            for k in range(ng):
                s, e, g0 = struct.unpack(">III", d[so + 16 + 12 * k:so + 28 + 12 * k])
                for c in range(s, min(e, 0x2FFF) + 1):
                    self.cmap[c] = g0 + (c - s)

    def width(self, text, size):
        if not self.ok:
            return len(text) * size * 0.56
        tot = 0.0
        for ch in text:
            g = self.cmap.get(ord(ch))
            if g is None:
                tot += self.upm * 0.5
            else:
                tot += self.adv[g] if g < len(self.adv) else self.adv[-1]
        return tot * size / self.upm


_TTFS = {}


def ttf(path):
    key = str(path)
    if key not in _TTFS:
        _TTFS[key] = TTF(path)
    return _TTFS[key]


def fit(font, lines, max_w, max_size, min_size=10):
    w1 = max((ttf(font).width(l, 100) for l in lines if l), default=0) / 100
    if w1 <= 0:
        return int(max_size)
    return int(max(min_size, min(max_size, max_w / (w1 * 1.03))))


def split_title(title, font, max_w, max_size, max_lines=2):
    """The title on one line if it's big enough there, or on 2 or 3 balanced lines."""
    from itertools import combinations
    ws = title.split()
    best = ([title], fit(font, [title], max_w, max_size))
    if len(ws) < 2 or best[1] >= max_size * 0.72:
        return best
    for n in range(2, min(max_lines, len(ws)) + 1):
        for cuts in combinations(range(1, len(ws)), n - 1):
            edges = (0,) + cuts + (len(ws),)
            lines = [" ".join(ws[edges[i]:edges[i + 1]]) for i in range(n)]
            size = fit(font, lines, max_w, max_size)
            if size > best[1] * 1.15:
                best = (lines, size)
    return best


def spaced(s):
    """Wide letter spacing for small labels."""
    return "   ".join(" ".join(list(w)) for w in str(s).split())


class Ink:
    """Writes the text and fonts drawtext reads into the work folder, so no path needs escaping."""

    def __init__(self, work):
        self.work = Path(work)
        self.n = 0
        self.fonts = {}
        (self.work / "f").mkdir(parents=True, exist_ok=True)

    def font(self, path):
        key = str(path)
        if key not in self.fonts:
            name = f"f/{len(self.fonts) + 1}{Path(key).suffix.lower() or '.ttf'}"
            shutil.copyfile(key, self.work / name)
            self.fonts[key] = name
        return self.fonts[key]

    def draw(self, text, font, size, color, x, y, shadow=0, shadowcolor="black@0.6", sx=None, sy=None,
             border=0, bordercolor=None):
        self.n += 1
        tf = f"t{self.n:03d}.txt"
        (self.work / tf).write_text(str(text), encoding="utf-8")
        parts = [f"fontfile={self.font(font)}", f"textfile={tf}", "expansion=none", f"fontsize={int(size)}",
                 f"fontcolor={color}", f"x={q(x)}", f"y={q(y)}"]
        if shadow or sx is not None or sy is not None:
            parts += [f"shadowcolor={shadowcolor}", f"shadowx={sx if sx is not None else shadow}",
                      f"shadowy={sy if sy is not None else shadow}"]
        if border:
            parts += [f"borderw={int(border)}", f"bordercolor={bordercolor or color}"]
        return "drawtext=" + ":".join(parts)


# ---------------------------------------------------------------- lyrics

SYL_FIX = {"the": 1, "every": 2, "everything": 3, "everyone": 3, "everybody": 4, "different": 3, "fire": 1,
           "hour": 1, "our": 1, "people": 2, "little": 2, "business": 2, "family": 3, "chocolate": 2, "camera": 3,
           "evening": 2, "being": 2, "seeing": 2, "going": 2, "doing": 2, "lion": 2, "quiet": 2, "science": 2,
           "really": 2, "idea": 3, "area": 3, "real": 1, "create": 2, "poem": 2, "poet": 2, "cruel": 2, "fuel": 2,
           "iron": 2, "flower": 2, "power": 2, "tower": 2, "shower": 2, "okay": 2, "ok": 2, "tv": 2, "dj": 2,
           "wanted": 2, "needed": 2, "started": 2, "ended": 2, "decided": 3, "beautiful": 3, "maybe": 2,
           "anyone": 3, "someone": 2, "somewhere": 2, "something": 2, "sometimes": 2, "whatever": 3, "forever": 3}


def syllables(word):
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    if w in SYL_FIX:
        return SYL_FIX[w]
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|[^laeiouytd]ed|[^laeiouy]e)$", "", w)
    w = re.sub(r"^y", "", w)
    return max(1, len(re.findall(r"[aeiouy]{1,2}", w)))


def sung_part(line):
    """The line without its (backing vocals)."""
    return re.sub(r"\([^)]*\)", " ", line)


def line_syl(line):
    return sum(syllables(w) for w in re.findall(r"[A-Za-z][A-Za-z'\u2019]*", sung_part(line)))


TAG_RE = re.compile(r"^\s*\[([^\]]+)\]\s*$")
KINDS = [("pre-chorus", "pre"), ("prechorus", "pre"), ("pre chorus", "pre"), ("post-chorus", "post"),
         ("postchorus", "post"), ("post chorus", "post"), ("chorus", "chorus"), ("hook", "chorus"),
         ("refrain", "chorus"), ("intro", "intro"), ("verse", "verse"), ("rap", "verse"), ("bridge", "bridge"),
         ("breakdown", "inst"), ("interlude", "inst"), ("instrumental", "inst"), ("solo", "inst"),
         ("break", "inst"), ("drop", "inst"), ("build", "inst"), ("outro", "outro"), ("end", "outro"),
         ("fade", "outro"), ("spoken", "spoken"), ("skit", "spoken")]
HEADER_RE = re.compile(r"^\s*(intro|verse|pre-?\s?chorus|chorus|hook|bridge|outro|refrain)\b[\s\d:.\-]*$", re.I)
ADLIB_ONLY = re.compile(r"^\s*\([^)]*\)\s*$")
DIRECTION = re.compile(r"\((?:\s*)(spoken|whisper\w*|laugh\w*|sigh\w*|pause|beat drops?|instrumental|music|"
                       r"guitar solo|applause|crowd\w*|scream\w*|yell\w*|repeat\w*|chorus|verse|x\s*\d+|\d+\s*x)\s*\)", re.I)
REPEAT = re.compile(r"(\(\s*(x\s*\d|\u00d7\s*\d|\d\s*x)\s*\)|\bx\s*[2-9]\s*$|\brepeat\b)", re.I)
SWEARS = re.compile(r"\b(f+u+c*k+\w*|sh[i1]t\w*|bitch\w*|assholes?|dickheads?|puss(?:y|ies)|bastards?|cunts?|"
                    r"whores?|sluts?|motherf\w*|godd[a@]mn\w*)\b", re.I)
ARTISTS = ["drake", "kendrick lamar", "kendrick", "eminem", "taylor swift", "beyonce", "kanye", "travis scott",
           "billie eilish", "ariana grande", "the weeknd", "weeknd", "ed sheeran", "bad bunny", "bts", "adele",
           "rihanna", "lady gaga", "bruno mars", "post malone", "doja cat", "nicki minaj", "cardi b",
           "olivia rodrigo", "sabrina carpenter", "morgan wallen", "luke combs", "dolly parton", "elvis",
           "the beatles", "beatles", "michael jackson", "frank sinatra", "metallica", "nirvana",
           "daft punk", "skrillex", "calvin harris", "david guetta", "avicii", "lil wayne", "jay-z", "jay z",
           "50 cent", "tupac", "2pac", "biggie", "notorious b.i.g.", "snoop dogg", "dr. dre", "dr dre", "ice cube",
           "j. cole", "j cole", "young thug", "lil baby", "21 savage", "megan thee stallion", "sza",
           "frank ocean", "harry styles", "one direction", "justin bieber", "shakira", "karol g", "peso pluma",
           "blink-182", "blink 182", "green day", "linkin park", "abba", "bee gees", "madonna",
           "whitney houston", "mariah carey", "celine dion", "chappell roan", "charli xcx", "coldplay",
           "imagine dragons", "arctic monkeys", "playboi carti", "central cee", "stormzy", "skepta",
           "burna boy", "wizkid", "rema", "tyla", "blackpink", "newjeans", "stray kids", "pavarotti",
           "andrea bocelli", "michael buble", "louis armstrong", "bob marley", "johnny cash", "mozart", "beethoven"]
ARTIST_RE = re.compile(r"\b(" + "|".join(re.escape(a) for a in sorted(ARTISTS, key=len, reverse=True)) + r")\b", re.I)
STYLE_OF = re.compile(r"\b(in the style of|sounds? like|inspired by|a la|\u00e0 la|type beat)\b", re.I)
OFF_LIMITS = re.compile(r"\b(fat|fatter|fattest|fatty|chubby|obese|overweight|weight|skinny|ugly|acne|pimples?|"
                        r"zits?|bald|balding|cancer|chemo|rehab|therapy|therapist|depressed|depression|suicid\w*|"
                        r"divorced?|funeral|pregnant|miscarriage|evicted|unemployed|jobless|bankrupt|debt|arrested|"
                        r"jail|prison)\b", re.I)
STOP = set("this that with from they them their there have been were what when your yours about into than then "
           "just like only also very much more most some once ever even still over under after before because "
           "always never would could should their thing things time times year years".split())


def kind_of(tag):
    t = re.sub(r"[\d#:.()\-]+$", "", tag.strip().lower()).strip()
    t = re.split(r"[:(\[,]", t)[0].strip()
    for word, kind in KINDS:
        if t == word or t.startswith(word + " ") or t.startswith(word):
            return kind
    return "unknown"


def parse_lyrics(text):
    """Sections from lyrics.txt: [{"tag", "kind", "at", "lines": [(line number, text)]}]."""
    secs = []
    cur = None
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip()
        if not line.strip():
            continue
        m = TAG_RE.match(line)
        if m:
            cur = {"tag": m.group(1).strip(), "kind": kind_of(m.group(1)), "at": n, "lines": []}
            secs.append(cur)
            continue
        if HEADER_RE.match(line):     # a section name without its brackets: still a new section
            tag = line.strip().rstrip(":").strip()
            cur = {"tag": tag, "kind": kind_of(tag), "at": n, "lines": [], "bare": True}
            secs.append(cur)
            continue
        if cur is None:
            cur = {"tag": None, "kind": "none", "at": n, "lines": []}
            secs.append(cur)
        cur["lines"].append((n, line.strip()))
    return secs


def sung_lines(sec):
    return [(n, l) for n, l in sec["lines"] if not ADLIB_ONLY.match(l)]


def line_bars(G):
    return {"rap": 1.0, "sung": 2.0, "mixed": 1.5}.get(G.get("flow"), 2.0)


def estimate(secs, G, bpm):
    """About how long the song runs, in seconds, at this tempo."""
    bar = 240.0 / bpm
    lb = line_bars(G)
    bars = 0.0 if (secs and secs[0]["kind"] == "intro" and not sung_lines(secs[0])) else 2.0
    for s in secs:
        n = len(sung_lines(s))
        if n == 0 and s["kind"] in ("inst", "intro", "outro"):
            bars += 4
        elif s["kind"] == "spoken":
            bars += n
        else:
            bars += n * lb
        bars += 0.5
    bars += 2
    return bars * bar


def norm_line(l):
    return re.sub(r"[^a-z ]", "", sung_part(l).lower()).split()


def lyric_issues(text, s, G):
    """(fixes, warns, notes, info) for lyrics.txt."""
    fix, warn, note = [], [], []
    secs = parse_lyrics(text)
    lines = [(n, l) for sec in secs for n, l in sec["lines"]]
    sung = [(n, l) for sec in secs for n, l in sung_lines(sec)]
    info = {"secs": secs, "lines": len(sung), "chars": len(text.strip())}
    if not sung:
        fix.append("There are no lyrics yet: write them under the [section] tags in lyrics.txt.")
        return fix, warn, note, info
    if secs and secs[0]["kind"] == "none":
        fix.append(f"Lines {secs[0]['at']} on come before any section tag: put one above them, like [Verse 1].")
    for sec in secs:
        if sec["tag"] is not None and sec["kind"] == "unknown":
            note.append(f'Line {sec["at"]}: [{sec["tag"]}] isn\'t a usual section name, and the music apps may sing it. '
                        "Use Intro, Verse 1, Pre-Chorus, Chorus, Hook, Bridge or Outro.")
    for sec in secs:
        if sec.get("bare"):
            fix.append(f'Line {sec["at"]} "{sec["tag"]}" looks like a section name: put it in square brackets, '
                       f'like [{sec["tag"]}], or it gets sung.')
    for n, l in lines:
        q_ = l if len(l) < 60 else l[:57] + "..."
        if REPEAT.search(l):
            fix.append(f'Line {n} "{q_}": the music apps don\'t repeat lines for you. Write the repeat out in full.')
            continue
        if DIRECTION.search(l):
            warn.append(f'Line {n} "{q_}": a direction in brackets can get sung as a backing vocal. Cut it, '
                        "or put a section tag like [Spoken] above the line.")
        if re.search(r"\d", l):
            fix.append(f'Line {n} "{q_}": write numbers as words ("twenty-one", "nine to five"), so they\'re sung right.')
        if "*" in l:
            fix.append(f'Line {n} "{q_}": no asterisks. The apps sing what\'s between them, or skip it.')
        elif re.search(r"[&%$@#+=_~/\\|<>{}^]", l):
            fix.append(f'Line {n} "{q_}": write symbols as words ("and", "percent", "dollars").')
        if re.search(r"https?://|www\.", l):
            fix.append(f"Line {n}: no links in lyrics.")
        if any(unicodedata.category(ch) == "So" for ch in l):
            fix.append(f'Line {n} "{q_}": no emoji. Say it in words.')
        if ARTIST_RE.search(sung_part(l)):
            warn.append(f'Line {n} "{q_}" names a real artist ({ARTIST_RE.search(sung_part(l)).group(1)}). Music apps '
                        "may refuse lyrics that name real artists. Say it another way.")
    # flow: lines much longer or shorter than the lines around them
    flow = []
    rap = G.get("flow") == "rap"
    longest = 20 if rap else 15
    for sec in secs:
        sl = sung_lines(sec)
        counts = [line_syl(l) for _n, l in sl]
        if len(sl) >= 3:
            med = sorted(counts)[len(counts) // 2]
            for (n, l), c in zip(sl, counts):
                if c >= med * 1.5 and c - med >= 6:
                    flow.append(f"Line {n} has {c} syllables, when the lines around it have about {med}: "
                                "it'll be rushed. Trim it, or split it in two.")
                elif med >= 9 and c <= med * 0.45 and med - c >= 6:
                    note.append(f"Line {n} has {c} syllables, the lines around it about {med}: fine for a punch, "
                                "but it may get stretched.")
        for (n, l), c in zip(sl, counts):
            if c > longest and not any(f.startswith(f"Line {n} ") for f in flow):
                flow.append(f"Line {n} has {c} syllables: long for one {'bar of rap' if rap else 'sung line'} "
                            f"(about {longest - 6} to {longest - 2} sit best). Trim it or split it.")
    warn += flow[:6]
    if len(flow) > 6:
        warn.append(f"...and {len(flow) - 6} more lines like that.")
    # sections that are empty, and choruses that should be written out
    first_chorus = None
    for sec in secs:
        n = len(sung_lines(sec))
        if sec["kind"] == "chorus":
            if n and first_chorus is None:
                first_chorus = sec
            elif not n and first_chorus is not None:
                fix.append(f"Line {sec['at']}: [{sec['tag']}] is empty. Write the chorus out again in full: "
                           "the music apps don't repeat it for you.")
            elif n and first_chorus is not None:
                a = [norm_line(l) for _n, l in sung_lines(first_chorus)]
                b = [norm_line(l) for _n, l in sung_lines(sec)]
                if a != b:
                    note.append(f"Line {sec['at']}: this [{sec['tag']}] isn't the same as the first one. Fine if "
                                "that's on purpose; repeating it exactly is what makes it stick.")
        elif not n and sec["kind"] in ("verse", "pre", "bridge", "post", "spoken", "none"):
            fix.append(f"Line {sec['at']}: [{sec['tag']}] has no lines. Write them, or take the tag out.")
    kinds = {sec["kind"] for sec in secs if sung_lines(sec)}
    if "chorus" not in kinds:
        warn.append("There's no [Chorus] (or [Hook]). A song people remember needs one, with the title in it.")
    elif s.get("title"):
        tw = [w for w in re.findall(r"[a-z']+", s["title"].lower()) if len(w) > 2]
        ctext = " ".join(" ".join(norm_line(l)) for sec in secs if sec["kind"] == "chorus" for _n, l in sec["lines"])
        if tw and sum(1 for w in tw if w.replace("'", "") in ctext.replace("'", "")) < max(1, len(tw) // 2):
            note.append(f'The title "{s["title"]}" isn\'t in the chorus. Hits usually put it there.')
    # diss tracks: the name, and the three things
    d = s.get("diss") or {}
    if d.get("name"):
        low = text.lower()
        names = [x.split()[0].lower() for x in (d["name"], d.get("say") or "") if x.strip()]
        if not any(x in low for x in names):
            fix.append(f'{d["name"]} isn\'t named in the lyrics. Say their name, in the chorus at least.')
        elif "chorus" in kinds and not any(any(x in " ".join(l.lower() for _n, l in sec["lines"]) for x in names)
                                           for sec in secs if sec["kind"] == "chorus"):
            warn.append(f"{d['name']} isn't named in the chorus. Put the name in the hook, so it's in every chorus.")
        say = (d.get("say") or "").strip()
        if say and say.lower() != d["name"].strip().lower():
            real = d["name"].split()[0]
            n_real = len(re.findall(r"\b" + re.escape(real.lower()) + r"\b", low))
            if n_real:
                warn.append(f'The lyrics spell it "{real}" {n_real} time{"s" if n_real > 1 else ""}, but song.json says '
                            f'it\'s sung "{say}". Write "{say}" every time: the music model sings what it reads. (The '
                            "lyric sheet people get spells it for real.)")
        facts = [f for f in (d.get("facts") or []) if str(f).strip()]
        if not facts:
            warn.append('The three things aren\'t in song.json yet ("diss": {"facts": [...]}), so I can\'t check '
                        "they're all in the lyrics.")
        for i, f in enumerate(facts, 1):
            ws = [w for w in re.findall(r"[a-z]+", str(f).lower()) if len(w) >= 4 and w not in STOP]
            if ws and not any(w[:5] in low for w in ws):
                warn.append(f'Thing {i} ("{f}"): none of "{", ".join(ws[:4])}" is in the lyrics yet. Make sure it\'s in there.')
        for i, f in enumerate(facts, 1):
            hit = OFF_LIMITS.search(str(f))
            if hit:
                warn.append(f'Thing {i} ("{f}") sounds off limits ("{hit.group(0)}"). Diss tracks stay off looks, '
                            "weight, health, money and family trouble: swap it for something they'd laugh at too, in "
                            "song.json and the lyrics.")
        hits = [f'line {n} ("{h.group(0)}")' for sec in secs for n, l in sec["lines"] for h in [OFF_LIMITS.search(l)] if h]
        if hits:
            warn.append(f"Off-limits words for a diss track: {', '.join(hits[:4])}{' and more' if len(hits) > 4 else ''}."
                        " If it's about them, swap it: no looks, weight, health, money or family trouble.")
    if s.get("clean", True):
        bad = sorted({m.group(1).lower() for m in SWEARS.finditer(text)})
        if bad:
            warn.append(f"Swear words in a clean song ({', '.join(bad)}). Swap them, or set \"clean\": false in "
                        "song.json if it's meant to be explicit.")
    if info["chars"] > LYRICS_WARN:
        warn.append(f"The lyrics are {info['chars']:,} characters. Some apps cap them at about 3,000, and it's a lot "
                    "for a two-minute song.")
    info["model_lines"] = model_lines(text)
    if info["model_lines"] > LINES_MAX:
        warn.append(too_many_lines(info["model_lines"]) + " Suno takes it as it is.")
    return fix, warn, note, info


def lyrics_for_model(text):
    """The lyrics as the music model gets them: tags and lines, one blank line between sections."""
    out_ = []
    for sec in parse_lyrics(text):
        if out_:
            out_.append("")
        if sec["tag"]:
            out_.append(f"[{sec['tag']}]")
        out_ += [l for _n, l in sec["lines"]]
    return "\n".join(out_).strip()


def model_lines(text):
    """The lines Higgsfield counts: the lyrics and the [section] tags, not the blank lines."""
    return sum(1 for l in lyrics_for_model(text).splitlines() if l.strip())


def too_many_lines(n):
    return (f"For Higgsfield it's {n} lines with the [section] tags, and its music models take at most {LINES_MAX} "
            f"(blank lines don't count): more fails with just \"Something went wrong\". Cut {n - LINES_MAX}: shorter "
            "verses, a chorus fewer, or no intro or outro.")


def lyric_sheet(text):
    """The lyrics for people to read: section names as plain headings."""
    out_ = []
    for sec in parse_lyrics(text):
        if out_:
            out_.append("")
        if sec["tag"]:
            out_.append(sec["tag"].upper())
        out_ += [l for _n, l in sec["lines"]]
    return "\n".join(out_).strip()


def real_spelling(text, s):
    """The lyric sheet people read spells the friend's name for real, not the way it's sung."""
    d = s.get("diss") or {}
    say, name = (d.get("say") or "").strip(), (d.get("name") or "").strip()
    if not say or not name or say.lower() == name.lower():
        return text
    return re.sub(re.escape(say), lambda m: name.upper() if m.group(0).isupper() else name, text, flags=re.I)


def read_lyrics(d):
    p = d / "lyrics.txt"
    return p.read_text(encoding="utf-8") if p.exists() else ""


# ---------------------------------------------------------------- the sound

def build_style(s, G, instrumental=False):
    sound = (s.get("sound") or G["sound"]).strip().rstrip(".")
    key = (s.get("key") or "").strip()
    first = f"{sound}, {s['bpm']} BPM" + (f", {key}" if key else "") + "."
    parts = [first]
    if instrumental:
        parts.append("Instrumental, no vocals.")
    else:
        voice = (s.get("voice") or G["voice"]).strip().rstrip(".")
        lang = (s.get("language") or "English").strip()
        if lang and lang.lower() != "english" and lang.lower() not in voice.lower():
            voice += f", singing in {lang}"
        parts.append(voice[:1].upper() + voice[1:] + ".")
    mood = (s.get("mood") or "").strip().rstrip(".")
    if mood:
        parts.append(mood[:1].upper() + mood[1:] + ".")
    return " ".join(parts)


def style_issues(style):
    fix, warn = [], []
    m = ARTIST_RE.search(style)
    if m:
        fix.append(f'The sound names a real artist ("{m.group(1)}"). Music apps refuse that: describe the sound '
                   "instead (the instruments, the tempo, the kind of voice).")
    elif STYLE_OF.search(style):
        warn.append(f'"{STYLE_OF.search(style).group(1)}" in the sound: if it names an artist or a song, the apps '
                    "refuse it. Describe the sound instead.")
    if len(style) > STYLE_WARN:
        warn.append(f"The sound is {len(style)} characters. Keep it under about {STYLE_WARN}, so every app takes it whole.")
    return fix, warn


# ---------------------------------------------------------------- commands: doctor, genres, new

def cmd_doctor(args):
    out("PYTHON", sys.version.split()[0])
    ff = ff_features()
    ok = True
    if not ff:
        out("FFMPEG", "missing")
        out("NOTE", "Writing the lyrics, the checks and the copy-paste page all work without it. " + NO_FFMPEG)
        ok = False
    else:
        out("FFMPEG", f"{ff['version']} ({ff['path']})")
        missing = [k for k in ("drawtext", "loudnorm", "showwaves", "x264") if not ff[k]]
        out("MP3", "yes" if ff["mp3"] else "no MP3 encoder in this ffmpeg, so finished songs are saved as M4A")
        if missing:
            out("WARN", f"This ffmpeg has no {', '.join(missing)}. Install the full one: " + NO_FFMPEG.split(". ", 1)[1])
            ok = False
    fk = {}
    for k in ("impact", "condensed", "serif", "sans", "black", "light"):
        fk[k] = find_font(k, quiet=True)
    if not any(fk.values()):
        out("FONTS", "none found (the cover needs one: on Linux, sudo apt install fonts-liberation)")
        ok = False
    else:
        out("FONTS", ", ".join(f"{k} {p.name}" for k, p in fk.items() if p))
    home = music_home()
    n = len([p for p in home.glob("*/song.json")]) if home.exists() else 0
    out("SONGS", f"{home} ({n} song{'s' if n != 1 else ''})")
    out("READY" if ok else "NOT YET", "everything's here" if ok else "see above")


def cmd_genres(args):
    g = genres()
    if args.genre:
        gid = find_genre(args.genre)
        if not gid:
            die(f'There\'s no genre called "{args.genre}". Run genres to see them all.')
        G = g[gid]
        out("GENRE", f"{G['name']} ({gid})")
        out("TEMPO", f"{G['bpm']} BPM, {G['key']}")
        out("FLOW", {"rap": "rapped: about a line a bar", "sung": "sung: about a line every two bars",
                     "mixed": "half sung, half rapped"}[G["flow"]])
        out("SOUND", G["sound"])
        out("VOICE", G["voice"])
        out("COVER", f"the {G['look']} look")
        out("TIPS", G["tips"])
        if G.get("aliases"):
            out("ALSO", ", ".join(G["aliases"]))
        return
    for gid, G in g.items():
        print(f"{gid:<11} {G['name']}, {G['bpm']} BPM, {G['flow']}: {G['sound']}")
    out("NOTE", "None of these? Pick the closest and describe the sound in song.json (\"sound\").")


def skeleton(G, diss=False):
    """The section tags for the genre's shape. Each shape fits Higgsfield's 31 lines with its tags: rap 2, 8, 4,
    8, 4 (26 lines); sung 4, 2, 4, 4, 4, 2, 4 (24); mixed 2, 4, 4, 4, 4, 2, 4 (24)."""
    flow = G.get("flow", "sung")
    if flow == "rap":
        tags = ["Intro", "Verse 1", "Chorus", "Verse 2", "Chorus"]
    elif flow == "mixed":
        tags = ["Intro", "Verse 1", "Chorus", "Verse 2", "Chorus", "Bridge", "Chorus"]
    else:
        tags = ["Verse 1", "Pre-Chorus", "Chorus", "Verse 2", "Chorus", "Bridge", "Chorus"]
    return "\n\n".join(f"[{t}]" for t in tags) + "\n"


def cmd_new(args):
    title = " ".join(args.title.split()).strip()
    if not title:
        die('Give the song a title: new "Your Title"')
    gid = None
    if args.genre:
        gid = find_genre(args.genre)
    folder = Path(args.folder).expanduser().resolve() if args.folder else music_home() / slugify(title)
    if (folder / "song.json").exists():
        set_current(folder)
        d, s, G = load_song(argparse.Namespace(song=str(folder)))
        out("OPENED", f"{s['title']} ({G['name']}, {s['bpm']} BPM)  {folder}")
        if args.genre and gid != G["id"]:
            out("NOTE", f'It\'s already {G["name"]}. To change it, set "genre" in song.json.')
        for flag, key, have in (("--artist", "artist", s.get("artist")), ("--bpm", "bpm", s.get("bpm")),
                                ("--diss", "diss", (s.get("diss") or {}).get("name"))):
            val = getattr(args, key, None)
            if val and str(val).strip() != str(have or "").strip():
                out("NOTE", f'{flag} {val} wasn\'t used: this song already exists. To change it, set "{key}" in song.json.')
        return
    folder.mkdir(parents=True, exist_ok=True)
    diss = args.diss.strip() if args.diss else ""
    if not gid:
        if args.genre:
            base = "hip-hop" if re.search(r"rap|hip", args.genre, re.I) else "pop"
            out("NOTE", f'"{args.genre}" isn\'t one of the genres, so it starts from {genres()[base]["name"]}: '
                        'describe the sound in song.json ("sound") and the voice ("voice").')
            gid = base
        else:
            gid = "trap" if diss else "pop"
    G = genres()[gid]
    s = dict(SONG_KEYS)
    s.update({"title": title, "artist": (args.artist or "").strip(), "genre": gid, "bpm": args.bpm or G["bpm"],
              "key": G.get("key", ""), "takes": []})
    if diss:
        s["diss"] = {"name": diss, "facts": [], "say": ""}
        s["look"] = "diss"
        s["mood"] = "Playful roast, cocky and funny, every line a punchline"
    write_json(folder / "song.json", s)
    if not (folder / "lyrics.txt").exists():
        (folder / "lyrics.txt").write_text(skeleton(G, bool(diss)), encoding="utf-8")
    set_current(folder)
    what = f"a diss track about {diss}, " if diss else ""
    out("NEW", f"{title} ({what}{G['name']}, {s['bpm']} BPM)")
    out("FOLDER", str(folder))
    if diss:
        out("NEXT", 'put the three things in song.json ("diss" -> "facts"), write lyrics.txt, then check')
    else:
        out("NEXT", "write the lyrics into lyrics.txt (under the [section] tags), then check. Just a beat? make --beat")


# ---------------------------------------------------------------- commands: check

def cmd_check(args):
    d, s, G = load_song(args)
    text = read_lyrics(d)
    style = build_style(s, G)
    diss = s.get("diss") or {}
    what = f", a diss track about {diss['name']}" if diss.get("name") else ""
    out("SONG", f"{s['title']} ({G['name']}, {s['bpm']} BPM{what})")
    fixes, warns, notes, info = lyric_issues(text, s, G)
    sf, sw = style_issues(style)
    fixes += sf
    warns += sw
    if info["lines"]:
        parts = []
        for sec in info["secs"]:
            n = len(sung_lines(sec))
            parts.append(f"{sec['tag'] or '(no tag)'} {n}")
        out("SECTIONS", " · ".join(parts) + f"  ({info['lines']} lines)")
        est = estimate(info["secs"], G, s["bpm"])
        how = {"rap": "a line a bar", "sung": "a line every two bars", "mixed": "a line every bar and a half"}[G["flow"]]
        if est > LYRIC_MAX - 3:
            fits = (f"Longer than Higgsfield's {mmss(LYRIC_MAX)} for your own lyrics: for Higgsfield, cut about "
                    f"{max(1, math.ceil((est - LYRIC_MAX + 6) / (240.0 / s['bpm'] * line_bars(G))))} lines. "
                    "ElevenMusic and Suno take it as it is.")
        elif info["model_lines"] > LINES_MAX:
            fits = f"Short enough for Higgsfield's {mmss(LYRIC_MAX)}, but over its {LINES_MAX} lines (below)."
        else:
            fits = f"Fits Higgsfield's {mmss(LYRIC_MAX)} and {LINES_MAX} lines for your own lyrics."
        out("LENGTH", f"about {mmss(est)} at {s['bpm']} BPM ({how}). {fits}")
        if est < 35:
            notes.append("It's under 40 seconds: more like a jingle. Fine if that's the idea.")
    out("SOUND", f"{style} ({len(style)} characters)")
    for f in fixes:
        out("FIX", f)
    for w in warns:
        out("WARN", w)
    for n in notes:
        out("NOTE", n)
    if not fixes and not warns:
        out("LOOKS GOOD")
        out("NEXT", "make (the request for the music model, and the free copy-paste page)")
    else:
        bits = []
        if fixes:
            bits.append(f"{len(fixes)} to fix")
        if warns:
            bits.append(f"{len(warns)} to look at")
        out("RESULT", ", ".join(bits))
        out("NEXT", "fix lyrics.txt (or song.json), then check again")


# ---------------------------------------------------------------- commands: make

def ceil5(x):
    return int(math.ceil(x / 5.0) * 5)


def credits(model, secs):
    return PRICE[model] * secs


MAKE_CSS = """
:root{color-scheme:dark}
body{margin:0;background:#0d0d10;color:#eee;font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Arial,sans-serif}
main{max-width:880px;margin:0 auto;padding:34px 20px 70px}
h1{font-size:32px;line-height:1.15;margin:0 0 6px}
.sub{color:#a0a0ad;margin:0 0 26px}
.field{background:#17171d;border:1px solid #2a2a34;border-radius:14px;padding:14px 16px;margin:0 0 14px}
.field h2{font-size:13px;letter-spacing:.12em;text-transform:uppercase;color:#a0a0ad;margin:0 0 8px;
  display:flex;justify-content:space-between;align-items:center;gap:12px}
.field pre{white-space:pre-wrap;margin:0;font:15px/1.55 ui-monospace,Menlo,Consolas,monospace;color:#f4f4f4;
  max-height:440px;overflow:auto}
button{background:#fff;color:#000;border:0;border-radius:9px;padding:8px 16px;font:700 14px/1 inherit;cursor:pointer}
button.done{background:#3ddc84}
h3.where{font-size:20px;margin:34px 0 12px}
.apps{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:14px}
.app{background:#17171d;border:1px solid #2a2a34;border-radius:14px;padding:16px 18px}
.app h4{margin:0;font-size:18px}
.tag{display:inline-block;margin:4px 0 6px;font-size:12px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:#3ddc84}
.tag.paid{color:#ffb347}
.app ol{padding-left:20px;margin:6px 0 0}
.app li{margin:0 0 6px}
a{color:#7cc4ff}
.after{margin-top:22px;background:#15261a;border:1px solid #2c5a37;border-radius:14px;padding:16px 18px}
.fine{color:#77778a;font-size:13px;margin-top:18px}
"""

MAKE_JS = """
document.querySelectorAll('button[data-copy]').forEach(function(b){
  b.addEventListener('click', function(){
    var t = document.getElementById(b.dataset.copy).innerText;
    function ok(){ b.textContent = 'Copied'; b.classList.add('done');
      setTimeout(function(){ b.textContent = 'Copy'; b.classList.remove('done'); }, 1800); }
    if (navigator.clipboard && window.isSecureContext) { navigator.clipboard.writeText(t).then(ok, fallback); }
    else { fallback(); }
    function fallback(){ var a = document.createElement('textarea'); a.value = t; document.body.appendChild(a);
      a.select(); try { document.execCommand('copy'); ok(); } catch (e) {} document.body.removeChild(a); }
  });
});
"""


def write_make_page(d, s, G, style, lyrics, beat, secs, model, too_many=0):
    e = html.escape
    title = s["title"]
    cr = credits(model, secs)
    if beat:
        sub = f"A {G['name']} beat, about {mmss(secs)}, no vocals."
        fields = [("Title", "t", title), ("Sound (the style)", "s", style)]
        el_steps = ["Open <a href=\"https://elevenmusic.io/studio\">elevenmusic.io/studio</a> and sign in (it's free).",
                    "Start a new song, ask for an instrumental (no vocals), and paste the sound in.",
                    "Make it, play the versions, and download the one you like."]
        suno_steps = ["Open <a href=\"https://suno.com/create\">suno.com/create</a> and sign in (it's free).",
                      "Switch to Custom (or Advanced), turn on <b>Instrumental</b>, paste the sound into <b>Styles</b> "
                      "and the title into <b>Title</b>.",
                      "Press Create: it makes two versions. Free accounts get very few downloads, so download only the keeper."]
    else:
        sub = f"{G['name']}, {s['bpm']} BPM, about {mmss(secs)}" + (
            f", a diss track about {s['diss']['name']}" if (s.get("diss") or {}).get("name") else "") + "."
        fields = [("Title", "t", title), ("Sound (the style)", "s", style), ("Lyrics", "l", lyrics)]
        el_steps = ["Open <a href=\"https://elevenmusic.io/studio\">elevenmusic.io/studio</a> and sign in (it's free).",
                    "Start a new song and paste the sound in. If there's a place for your own lyrics, paste them "
                    "there too. If it only takes a description, use Suno for your exact words.",
                    "Make it, play the versions, and download the one you like."]
        suno_steps = ["Open <a href=\"https://suno.com/create\">suno.com/create</a> and sign in (it's free).",
                      "Switch to Custom (or Advanced). Paste the lyrics into <b>Lyrics</b>, the sound into "
                      "<b>Styles</b>, and the title into <b>Title</b>.",
                      "Press Create: it makes two versions. Free accounts get very few downloads, so download only the "
                      "keeper (or share the song's link)."]
    body = [f"<h1>{e(title)}</h1>", f'<p class="sub">{e(sub)}</p>']
    for label, fid, val in fields:
        body.append(f'<div class="field"><h2>{e(label)} <button data-copy="{fid}">Copy</button></h2>'
                    f'<pre id="{fid}">{e(val)}</pre></div>')
    body.append('<h3 class="where">Make it in one of these</h3><div class="apps">')
    body.append('<div class="app"><h4>Suno</h4><span class="tag">Free: about 10 songs a day</span>'
                "<ol>" + "".join(f"<li>{x}</li>" for x in suno_steps) + "</ol></div>")
    body.append('<div class="app"><h4>ElevenMusic</h4><span class="tag">Free: about 25 songs and 5 downloads a day</span>'
                "<ol>" + "".join(f"<li>{x}</li>" for x in el_steps) + "</ol></div>")
    if too_many:
        body.append('<div class="app"><h4>Higgsfield</h4><span class="tag paid">Too many lines</span>'
                    f"<ol><li>These lyrics are {too_many} lines with the section names, and Higgsfield takes up to "
                    f"{LINES_MAX}.</li><li>Tell Claude: <b>cut it to {LINES_MAX} lines for Higgsfield</b>.</li>"
                    "<li>Or make this one free in Suno.</li></ol></div></div>")
    else:
        body.append('<div class="app"><h4>Higgsfield</h4>'
                    f'<span class="tag paid">Credits: about {max(1, round(cr))}</span>'
                    "<ol><li>Tell Claude: <b>make it with Higgsfield</b>.</li>"
                    "<li>It checks the exact price first and asks before it spends anything.</li>"
                    "<li>The song comes straight back into this folder.</li></ol></div></div>")
    body.append('<div class="after"><b>When it\'s made:</b> download it (MP3 or WAV) and tell Claude <b>it\'s in my '
                "Downloads</b>. It masters it to streaming loudness, puts the cover and the lyrics inside, and makes a "
                "video of it you can send in any group chat.</div>")
    body.append('<p class="fine">Free limits as of December 2026: they change. Songs from the free plans are for '
                "personal use, or need a credit to the app (ElevenMusic: \"Made with ElevenMusic\"). Never name a real "
                "artist or song in the sound: the apps refuse it.</p>")
    page = ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            f"<title>Make {e(title)}</title><style>{MAKE_CSS}</style></head><body><main>"
            + "\n".join(body) + f"</main><script>{MAKE_JS}</script></body></html>\n")
    (d / "make.html").write_text(page, encoding="utf-8")


def cmd_make(args):
    d, s, G = load_song(args)
    model = MODEL_CHEAP if args.cheap else MODEL
    beat = bool(args.beat)
    style = build_style(s, G, instrumental=beat)
    sf, sw = style_issues(style)
    for f in sf:
        out("FIX", f)
    if beat:
        secs = parse_len(args.length) or parse_len(s.get("length")) or G.get("beat_len", 90)
        secs = int(max(10, min(600, round(secs))))
        params = {"model": model, "prompt": style, "duration": secs, "force_instrumental": True}
        lyrics = ""
    else:
        text = read_lyrics(d)
        fixes, warns, _notes, info = lyric_issues(text, s, G)
        if not info["lines"]:
            die("There are no lyrics in lyrics.txt yet. Write them (or for just a beat: make --beat).")
        if fixes:
            out("WARN", f"{len(fixes)} thing{'s' if len(fixes) > 1 else ''} in the lyrics to fix first (run check). "
                        "Made anyway, so you can see it.")
        est = estimate(info["secs"], G, s["bpm"])
        if args.length:
            secs = int(max(15, min(LYRIC_MAX, round(parse_len(args.length)))))
        else:
            secs = int(max(30, min(LYRIC_MAX, ceil5(est + 4))))
        if est > LYRIC_MAX - 3:
            out("NOTE", f"The lyrics run about {mmss(est)}, and Higgsfield takes up to {mmss(LYRIC_MAX)} with your own "
                        "lyrics, so the end would be cut. Shorten them for Higgsfield. The free apps take it as it is.")
        lyrics = lyrics_for_model(text)
        params = {"model": model, "prompt": style, "duration": secs, "lyrics": lyrics}
    too_many = 0 if beat else info["model_lines"]
    too_many = too_many if too_many > LINES_MAX else 0
    write_json(d / "make.json", {"higgsfield": None if too_many else params,
                                 "copy": {"title": s["title"], "style": style, "lyrics": lyrics},
                                 "made": datetime.date.today().isoformat()})
    write_make_page(d, s, G, style, lyrics, beat, secs, model, too_many)
    cr = credits(model, secs)
    what = "a beat with no vocals" if beat else "with your lyrics"
    if too_many:
        out("FIX", too_many_lines(too_many) + " So there's no Higgsfield request in make.json yet: cut them, run "
                   "check, then make again.")
    else:
        out("HIGGSFIELD", f"{model}, {secs} s, {what}: about {cr:.0f} credits (at December 2026 prices)")
        if model == MODEL:
            out("", f"a cheaper draft: make --cheap uses {MODEL_CHEAP}, about {credits(MODEL_CHEAP, secs):.0f} credits "
                    f"(v2.5 {'sounds' if beat else 'sings'} better)")
        out("PARAMS", f'{d / "make.json"} ("higgsfield"): price them with estimate_audio_cost, then generate_audio')
    out("FREE", f"make.html: copy the title{' and the sound' if beat else ', the sound and the lyrics'} into "
                "Suno or ElevenMusic")
    out("OPEN IT", (d / "make.html").as_uri())
    if too_many:
        out("NEXT", f"for Higgsfield, cut the lyrics to {LINES_MAX} lines with their tags, then make again. Or make it "
                    "free in Suno from make.html, as it is")
    else:
        out("NEXT", "ask before spending any credits. When the song's made: add it (add URL, or add --latest from Downloads)")


# ---------------------------------------------------------------- commands: add

CTYPE_EXT = {"audio/mpeg": ".mp3", "audio/mp3": ".mp3", "audio/wav": ".wav", "audio/x-wav": ".wav",
             "audio/wave": ".wav", "audio/mp4": ".m4a", "audio/x-m4a": ".m4a", "audio/aac": ".aac",
             "audio/flac": ".flac", "audio/ogg": ".ogg", "audio/webm": ".webm"}


def download(url, base):
    req = urllib.request.Request(url, headers={"User-Agent": "music-producer-skill/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
            ext = Path(urllib.parse.urlparse(r.geturl()).path).suffix.lower()
            if ext not in AUDIO_EXT:
                ext = CTYPE_EXT.get(ctype, ".mp3")
            if ctype and not (ctype.startswith("audio/") or ctype in ("application/octet-stream", "binary/octet-stream",
                                                                       "video/mp4", "video/webm")):
                die(f"That link isn't a sound file (it's {ctype}). Use the link to the MP3 or WAV itself.")
            dst = base.with_suffix(ext)
            size = 0
            with open(dst, "wb") as f:
                while True:
                    chunk = r.read(1 << 16)
                    if not chunk:
                        break
                    size += len(chunk)
                    if size > 300 * 1024 * 1024:
                        f.close()
                        dst.unlink()
                        die("That file is over 300 MB: not a song.")
                    f.write(chunk)
    except (urllib.error.URLError, OSError) as e:
        die(f"Couldn't download it ({e}). Download it yourself and run add with the file.")
    return dst


def newest_audio(hours=6):
    best = None
    cutoff = time.time() - hours * 3600
    for folder in (Path.home() / "Downloads", Path.home() / "Desktop"):
        if not folder.is_dir():
            continue
        for p in folder.iterdir():
            try:
                if p.is_file() and p.suffix.lower() in AUDIO_EXT and p.stat().st_mtime >= cutoff:
                    if best is None or p.stat().st_mtime > best.stat().st_mtime:
                        best = p
            except OSError:
                continue
    return best


def cmd_add(args):
    d, s, G = load_song(args)
    takes = d / "takes"
    takes.mkdir(exist_ok=True)
    n = 1 + max([int(m.group(1)) for t in s["takes"] for m in [re.search(r"take-(\d+)", t["file"])] if m] + [0])
    src = args.file
    if args.latest:
        p = newest_audio()
        if not p:
            die("There's no song in Downloads (or on the Desktop) from the last few hours. Download it, or give "
                "the file: add ~/Downloads/my-song.mp3")
        ago = int((time.time() - p.stat().st_mtime) / 60)
        out("FOUND", f"{p}  ({'just now' if ago < 1 else str(ago) + ' min ago'})")
        src = str(p)
    if not src:
        die("Which file? add ~/Downloads/song.mp3, add https://link-to-the.mp3, or add --latest")
    if re.match(r"https?://", src):
        dst = download(src, takes / f"take-{n}")
    else:
        p = Path(src).expanduser()
        if not p.is_file():
            die(f"There's no file {p}.")
        if p.suffix.lower() not in AUDIO_EXT + (".mp4", ".mov", ".m4v"):
            die(f"{p.name} isn't a sound file. Use an MP3, WAV, M4A or FLAC.")
        if p.resolve().parent == takes.resolve() and re.match(r"take-\d+", p.stem):
            dst = p
        else:
            dst = takes / f"take-{n}{p.suffix.lower()}"
            shutil.copyfile(p, dst)
    info = probe(dst)
    if not info["audio"] or info["duration"] < 1:
        dst.unlink(missing_ok=True) if dst.parent == takes else None
        die("That file has no sound in it.")
    kind = "beat" if args.beat else "song"
    s["takes"].append({"file": rel(d, dst), "from": (args.from_ or "").strip(), "kind": kind,
                       "added": datetime.date.today().isoformat(), "length": round(info["duration"], 1)})
    s["pick"] = len(s["takes"])
    save_song(d, s)
    lufs, peak = loudness(dst)
    lo = f", {lufs:.1f} LUFS" if lufs is not None else ""
    src_txt = f", from {args.from_}" if args.from_ else ""
    out(f"TAKE {s['pick']}", f"{rel(d, dst)}  ({mmss(info['duration'])}{src_txt}{lo}): the one finish uses")
    if kind == "song":
        text = read_lyrics(d)
        _f, _w, _n, li = lyric_issues(text, s, G)
        if li["lines"]:
            est = estimate(li["secs"], G, s["bpm"])
            if info["duration"] < est * 0.6:
                out("WARN", f"It's {mmss(info['duration'])}, and the lyrics need about {mmss(est)}: it may have "
                            "skipped some. Listen for that.")
    out("OPEN IT", dst.resolve().as_uri())
    out("NEXT", "listen to it. Good? finish. Not quite? make another take and add it: finish --take N picks one")


# ---------------------------------------------------------------- covers

LOOKS = {
    "diss": "red and black, the name huge, and a warning sticker: made for diss tracks",
    "mixtape": "gritty black and white with big condensed type: rap, rock, punk",
    "neon": "dark, with glowing type and a neon frame: EDM, synth-pop, reggaeton, K-pop",
    "retro": "an 80s sunset with a striped sun and a grid: synth-pop, disco, country, soul",
    "minimal": "one bold colour and clean type: anything, especially folk, jazz, Broadway",
    "soft": "a pastel gradient and an elegant serif: pop, R&B, ballads, love songs",
}
MINIMAL_COLORS = ["#E63946", "#1D3557", "#2A9D8F", "#F4A261", "#6D28D9", "#0F766E", "#F2CC8F", "#111111",
                  "#FF5DA2", "#3A86FF"]
SOFT_PAIRS = [("#FBC2EB", "#A6C1EE"), ("#FFD1BA", "#FF8FA3"), ("#C2E9FB", "#8FB8F7"), ("#FDE2E4", "#B9A1D9"),
              ("#FFE29F", "#FF9A8B")]
GRAIN = {"diss": 10, "mixtape": 24, "neon": 5, "retro": 7, "minimal": 0, "soft": 4}


def pick(seq, key):
    return seq[zlib.crc32(key.encode("utf-8")) % len(seq)]


def palette(look, s):
    c = (s.get("color") or "").strip()
    if c and not re.fullmatch(r"#?[0-9A-Fa-f]{6}", c):
        die(f'"{c}" isn\'t a colour. Use a hex colour like #E63946.')
    if c and not c.startswith("#"):
        c = "#" + c
    key = s["title"]
    if look == "diss":
        return {"base": c or "#C8121C", "accent": "#FFD400"}
    if look == "mixtape":
        return {"base": "#141414", "accent": c or "#E3242B"}
    if look == "neon":
        return {"base": "#1A0536", "accent": c or "#FF2E9A", "accent2": "#3BE8FF"}
    if look == "retro":
        return {"base": "#140A33", "accent": c or "#FF3EA5", "accent2": "#FFE66D"}
    if look == "soft":
        a, b = pick(SOFT_PAIRS, key)
        a, b = (c, mix_hex(c, "#FFFFFF", 0.45)) if c else (a, b)
        return {"base": a, "base2": b, "accent": "#FFFFFF", "ink": mix_hex(b, "#1A0B2E", 0.72)}
    base = c or pick(MINIMAL_COLORS, key)
    ink_ = "#111111" if luminance(base) > 0.55 else "#FFFFFF"
    return {"base": base, "accent": ink_}


def mix_hex(a, b, t):
    return "#" + "".join(f"{v:02X}" for v in mix(rgb(a), rgb(b), t))


def bg_maker(look, pal):
    if look == "diss":
        a, b = rgb(pal["base"]), rgb("#140102")

        def f(x, y):
            dd = min(1.0, math.hypot(x - 0.5, (y - 0.44) * 1.05) / 0.8)
            return mix(a, b, dd ** 1.3)
        return f, 600
    if look == "mixtape":
        a, b = rgb("#2E2E2E"), rgb("#060606")

        def f(x, y):
            return mix(a, b, min(1.0, math.hypot(x - 0.42, y - 0.38) / 0.85))
        return f, 400
    if look == "neon":
        stops = [(0.0, rgb("#1A0536")), (0.55, rgb("#2B0A57")), (1.0, rgb("#05061A"))]
        black = (0, 0, 0)

        def f(x, y):
            c = grad(stops, y)
            dd = min(1.0, math.hypot(x - 0.5, y - 0.5) / 0.75)
            return mix(c, black, 0.6 * dd * dd)
        return f, 400
    if look == "retro":
        hz = 0.68
        sky = [(0.0, rgb("#120830")), (0.32, rgb("#43176A")), (0.56, rgb("#B8327C")), (hz, rgb("#FF8A4C"))]
        ground_top, ground_bot, line = rgb("#2A0C45"), rgb("#07020F"), rgb(pal["accent"])
        cx, cy, r = 0.5, 0.5, 0.25
        top, bot = rgb(pal["accent2"]), rgb("#FF4F8B")
        hl = [hz + (1 - hz) * (i / 9.0) ** 1.7 for i in range(1, 10)]

        def f(x, y):
            if y < hz:
                c = grad(sky, y)
                dx, dy = x - cx, y - cy
                if dx * dx + dy * dy < r * r:
                    if y > cy:
                        k = (y - cy) / r
                        period = 0.052
                        if ((y - cy) % period) / period < 0.1 + 0.55 * k:
                            return c
                    return mix(top, bot, (y - (cy - r)) / (2 * r))
                return c
            t = (y - hz) / (1 - hz)
            c = mix(ground_top, ground_bot, t)
            for hy in hl:
                if abs(y - hy) < 0.0016 + 0.0035 * ((hy - hz) / (1 - hz)):
                    return mix(c, line, 0.85)
            u = (x - 0.5) / max(t, 0.01)
            k = u / 0.17
            if abs(k - round(k)) * 0.17 * t < 0.0014 + 0.0028 * t:
                return mix(c, line, 0.8)
            return c
        return f, 900
    if look == "soft":
        a, b = rgb(pal["base"]), rgb(pal["base2"])
        white = (255, 255, 255)

        def f(x, y):
            c = mix(a, b, x * 0.4 + y * 0.6)
            return mix(c, white, 0.22 * max(0.0, 1 - math.hypot(x - 0.3, y - 0.25) / 0.6))
        return f, 400
    base = rgb(pal["base"])
    black = (0, 0, 0)

    def f(x, y):
        return mix(base, black, 0.16 * min(1.0, math.hypot(x - 0.5, y - 0.5) / 0.7) ** 2)
    return f, 300


def duotone(c0, c1):
    a, b = rgb(c0), rgb(c1)
    return ("normalize=independence=0,format=gray,eq=contrast=1.2,format=rgb24,lutrgb=" +
            ":".join(f"{ch}='{a[i]}+({b[i]}-{a[i]})*val/255'" for i, ch in enumerate("rgb")))


ART_TREAT = {
    "diss": lambda p: duotone("#1A0204", "#FF4436"),
    "mixtape": lambda p: "normalize=independence=0,format=gray,eq=contrast=1.45:brightness=-0.03,format=rgb24",
    "neon": lambda p: duotone("#0C0326", "#FF4FB4"),
    "retro": lambda p: "curves=preset=vintage,eq=saturation=1.15",
    "minimal": lambda p: "null",
    "soft": lambda p: "eq=brightness=0.04:saturation=0.82",
}


def subtitle(s):
    d = s.get("diss") or {}
    if d.get("name"):
        return f"A diss track for {d['name']}"
    return ""


def cover_text(look, ink, s, pal, F, art):
    """The drawtext and drawbox steps for a look, and the glow steps (neon)."""
    W = COVER
    title = " ".join(s["title"].split())
    artist = (s.get("artist") or "").strip()
    name = ((s.get("diss") or {}).get("name") or "").strip()
    main, glow = [], []
    if look == "diss":
        big = (name or title).upper()
        size = fit(F["impact"], [big], W * 0.86, 1000 if not art else 760)
        has_sub = bool(name and title.upper() != big)
        tl, ts = split_title(title.upper(), F["condensed"], W * 0.8, 210, 2) if has_sub else ([], 0)
        sub_h = len(tl) * ts * 1.04
        if not art:
            y_big = W * 0.40 - size * 0.55
            y_top = W * 0.085
        else:   # the name and the title sit low, under the face
            y_big = W * 0.93 - sub_h - (40 if has_sub else 0) - size * 1.0
            y_top = y_big - 100
        top = "A DISS TRACK FOR" if name else "A DISS TRACK"
        main.append(ink.draw(spaced(top), F["sans"], 66, col(pal["accent"]), "(w-text_w)/2", int(y_top),
                             sx=0, sy=4 if art else 0, shadowcolor="black@0.5"))
        main.append(ink.draw(big, F["impact"], size, "white", "(w-text_w)/2", int(y_big), sx=0, sy=18,
                             shadowcolor="black@0.45"))
        y = y_big + size * 1.0 + 40
        for k, ln in enumerate(tl):
            main.append(ink.draw(ln, F["condensed"], ts, "white", "(w-text_w)/2", int(y + k * ts * 1.04)))
        # the warning sticker: bottom left, or top right over a picture
        if not art:
            bw, bh = int(W * 0.34), int(W * 0.125)
            bx, by = int(W * 0.065), int(W * 0.815)
        else:
            bw, bh = int(W * 0.3), int(W * 0.11)
            bx, by = W - int(W * 0.06) - bw, int(W * 0.06)
        main.append(f"drawbox=x={bx}:y={by}:w={bw}:h={bh}:color=white:t=fill")
        main.append(f"drawbox=x={bx}:y={by}:w={bw}:h={bh}:color=black:t=12")
        s1 = fit(F["impact"], ["WARNING"], bw * 0.8, bh * 0.5)
        s2 = fit(F["sans"], ["CONTAINS FACTS"], bw * 0.84, bh * 0.25)
        main.append(ink.draw("WARNING", F["impact"], s1, "black", f"{bx}+({bw}-text_w)/2", int(by + bh * 0.1)))
        main.append(ink.draw("CONTAINS FACTS", F["sans"], s2, "black", f"{bx}+({bw}-text_w)/2", int(by + bh * 0.66)))
        if artist and not art:
            main.append(ink.draw(spaced(("BY " + artist).upper()), F["sans"], 54, col("#FFFFFF", 0.9),
                                 f"w-text_w-{int(W * 0.065)}", int(W * 0.9)))
        elif artist:
            main.append(ink.draw(spaced(("BY " + artist).upper()), F["sans"], 54, col("#FFFFFF", 0.92),
                                 int(W * 0.06), int(W * 0.075), sx=0, sy=4, shadowcolor="black@0.5"))
        return main, glow
    if look == "mixtape":
        tl, ts = split_title(title.upper(), F["impact"], W * 0.86, 640 if not art else 470, 3)
        block = len(tl) * ts * 1.0
        y0 = W * 0.925 - block
        for k, ln in enumerate(tl):
            main.append(ink.draw(ln, F["impact"], ts, "white", int(W * 0.07), int(y0 + k * ts * 1.0)))
        top_y = int(W * 0.07)
        if artist:
            main.append(ink.draw(spaced(artist.upper()), F["sans"], 70, "white", int(W * 0.07), top_y))
            top_y += 110
        main.append(f"drawbox=x={int(W * 0.07)}:y={top_y}:w={int(W * 0.14)}:h=24:color={col(pal['accent'])}:t=fill")
        sub = subtitle(s)
        if sub:
            main.append(ink.draw(spaced(sub.upper()), F["sans"], 60, col(pal["accent"]), int(W * 0.07), top_y + 64))
        return main, glow
    if look == "neon":
        tl, ts = split_title(title.upper(), F["black"], W * 0.72, 400 if not art else 320, 3 if not art else 2)
        gap = ts * 1.12
        block = len(tl) * gap
        y0 = (W * 0.47 - block / 2) if not art else (W * 0.86 - block)
        for k, ln in enumerate(tl):
            y = int(y0 + k * gap)
            glow.append(ink.draw(ln, F["black"], ts, col(pal["accent"]), "(w-text_w)/2", y, border=int(ts * 0.09)))
            main.append(ink.draw(ln, F["black"], ts, col("#FFFFFF"), "(w-text_w)/2", y))
        ya = int(y0 + block + 50)
        line = " \u00b7 ".join(x for x in [artist.upper(), subtitle(s).upper()] if x)
        if line and not art:
            main.append(ink.draw(spaced(line), F["sans"], 66, col(pal["accent2"]), "(w-text_w)/2", ya))
        elif line:
            main.append(ink.draw(spaced(line), F["sans"], 60, col(pal["accent2"]), "(w-text_w)/2", int(W * 0.07)))
        m = int(W * 0.05)
        for layer, t in ((glow, 46), (main, 12)):
            layer.append(f"drawbox=x={m}:y={m}:w={W - 2 * m}:h={W - 2 * m}:color={col(pal['accent'])}:t={t}")
        return main, glow
    if look == "retro":
        tl, ts = split_title(title.upper(), F["black"], W * 0.84, 360, 2)
        gap = ts * 1.08
        block = len(tl) * gap
        y0 = (W * 0.69 - block - 20) if not art else (W * 0.9 - block)
        for k, ln in enumerate(tl):
            main.append(ink.draw(ln, F["black"], ts, "white", "(w-text_w)/2", int(y0 + k * gap), sx=0,
                                 sy=max(8, int(ts * 0.06)), shadowcolor=col(pal["accent"])))
        line = " \u00b7 ".join(x for x in [artist.upper(), subtitle(s).upper()] if x)
        if line:
            main.append(ink.draw(spaced(line), F["sans"], 62, col(pal["accent2"]), "(w-text_w)/2", int(W * 0.075)))
        return main, glow
    if look == "soft":
        tl, ts = split_title(title, F["serif"], W * 0.8, 380, 3)
        gap = ts * 1.14
        block = len(tl) * gap
        y0 = (W * 0.46 - block / 2) if not art else (W * 0.84 - block)
        ink_ = "#FFFFFF" if art else pal["ink"]
        for k, ln in enumerate(tl):
            main.append(ink.draw(ln, F["serif"], ts, col(ink_), "(w-text_w)/2", int(y0 + k * gap), sx=0, sy=10,
                                 shadowcolor="black@0.25" if art else "white@0.35"))
        line = " \u00b7 ".join(x for x in [artist.upper(), subtitle(s).upper()] if x)
        if line:
            main.append(ink.draw(spaced(line), F["sans"], 60, col(ink_, 0.85), "(w-text_w)/2",
                                 int(y0 + block + 40)))
        return main, glow
    # minimal
    if art:
        band = int(W * 0.2)
        main.append(f"drawbox=x=0:y={W - band}:w={W}:h={band}:color=white:t=fill")
        tl, ts = split_title(title, F["sans"], W * 0.84, 190, 1)
        main.append(ink.draw(tl[0], F["sans"], ts, col("#111111"), int(W * 0.06), int(W - band + band * 0.2)))
        line = " · ".join(x for x in [artist, subtitle(s)] if x)
        if line:
            main.append(ink.draw(line, F["light"], 80, col("#555555"), int(W * 0.06), int(W - band * 0.38)))
        return main, glow
    tl, ts = split_title(title, F["sans"], W * 0.74, 300, 3)
    gap = ts * 1.12
    block = len(tl) * gap
    y0 = W * 0.5 - block / 2
    ink_ = pal["accent"]
    for k, ln in enumerate(tl):
        main.append(ink.draw(ln, F["sans"], ts, col(ink_), "(w-text_w)/2", int(y0 + k * gap)))
    line = " · ".join(x for x in [artist, subtitle(s)] if x)
    if line:
        main.append(ink.draw(line, F["light"], 92, col(ink_, 0.75), "(w-text_w)/2", int(y0 + block + 30)))
    return main, glow


def render_cover(d, s, look, art=None):
    """cover/cover.jpg, 3000x3000."""
    ffmpeg()
    W = COVER
    F = fonts()
    pal = palette(look, s)
    work = fresh_work(d, ".producer-cover")
    ink = Ink(work)
    inputs, fc = [], []
    if art:
        inputs += ["-i", str(Path(art).resolve())]
        fc.append(f"[0:v]scale={W}:{W}:force_original_aspect_ratio=increase,crop={W}:{W},setsar=1,"
                  f"{ART_TREAT[look](pal)},format=rgba[bg0]")
        if look != "minimal":
            pam(work / "scrim.pam", 8, 256,
                lambda x, y: (0, 0, 0, int(255 * 0.88 * max(0.0, min(1.0, (y - 0.38) / 0.62)) ** 1.5)), alpha=True)
            pam(work / "top.pam", 8, 64,
                lambda x, y: (0, 0, 0, int(255 * 0.55 * max(0.0, 1 - y / 0.9) ** 2)), alpha=True)
            inputs += ["-i", "scrim.pam", "-i", "top.pam"]
            fc.append(f"[1:v]scale={W}:{W}:flags=bicubic,format=rgba[sc]")
            fc.append(f"[2:v]scale={W}:{int(W * 0.3)}:flags=bicubic,format=rgba[tp]")
            fc.append("[bg0][sc]overlay=0:0[bg1]")
            fc.append("[bg1][tp]overlay=0:0[bg]")
        else:
            fc.append("[bg0]null[bg]")
    else:
        fn, res = bg_maker(look, pal)
        pam(work / "bg.pam", res, res, fn)
        inputs += ["-i", "bg.pam"]
        fc.append(f"[0:v]scale={W}:{W}:flags=bicubic,format=rgba[bg]")
    main, glow = cover_text(look, ink, s, pal, F, bool(art))
    last = "bg"
    if glow:
        fc.append(f"color=c=black@0.0:s={W}x{W},format=rgba,{','.join(glow)},gblur=sigma=34,split[g1][g2]")
        fc.append(f"[{last}][g1]overlay=0:0[gl1]")
        fc.append("[gl1][g2]overlay=0:0[gl]")
        last = "gl"
    chain = ",".join(main) if main else "null"
    grain = GRAIN.get(look, 0)
    post = f",format=yuv444p,noise=alls={grain}:allf=u" if grain else ""
    fc.append(f"[{last}]{chain}{post},format=yuvj444p[v]")
    dst = d / "cover"
    dst.mkdir(exist_ok=True)
    run_ff(inputs + ["-filter_complex", ";".join(fc), "-map", "[v]", "-frames:v", "1", "-q:v", "2",
                     str((dst / "cover.jpg").resolve())], "make the cover", cwd=work)
    shutil.rmtree(work, ignore_errors=True)
    return dst / "cover.jpg"


def cmd_cover(args):
    d, s, G = load_song(args)
    ffmpeg()
    look = (args.look or s.get("look") or ("diss" if (s.get("diss") or {}).get("name") else G.get("look"))
            or "minimal").lower()
    if look not in LOOKS:
        die(f'There\'s no look called "{look}". The looks: ' + "; ".join(f"{k} ({v})" for k, v in LOOKS.items()))
    if args.color:
        s["color"] = args.color
    if args.art:
        if args.art.lower() == "none":
            s["cover_art"] = ""
        else:
            src = Path(args.art).expanduser()
            if not src.is_file():
                die(f"There's no picture {src}.")
            if src.suffix.lower() not in PHOTO_EXT:
                die(f"{src.name} isn't a picture. Use a JPG, PNG or HEIC.")
            dst = d / "cover" / "art.jpg"
            convert_photo(src, dst)
            s["cover_art"] = rel(d, dst)
    art = d / s["cover_art"] if s.get("cover_art") else None
    if art is not None and not art.is_file():
        out("NOTE", f'The cover picture {s["cover_art"]} is gone, so this one has no picture.')
        art = None
    if art is not None:
        size = image_size(art)
        if size and min(size) < 1400:
            out("NOTE", f"The picture is {size[0]}x{size[1]}, so on a 3000x3000 cover it's soft. Fine on a phone; "
                        "for streaming, use one at least 3000 pixels wide.")
    s["look"] = look
    save_song(d, s)
    p = render_cover(d, s, look, art)
    pic = ""
    if art is not None:
        pic = ", with your picture" if args.art else ", with the picture from before: --art none drops it"
    out("COVER", f"{p}  (3000x3000, the {look} look{pic})")
    out("OPEN IT", p.resolve().as_uri())
    others = [k for k in LOOKS if k != look]
    fin = d / "finished"
    again = (" Already finished? finish again, and the MP3 and the video get this cover."
             if fin.is_dir() and any(fin.iterdir()) else "")
    out("NEXT", f"look at it: the title spelled right and nothing important covered. Another look: cover --look "
                f"{others[0]} (or {', '.join(others[1:])}).{again}")


# ---------------------------------------------------------------- finishing

def silence_bounds(path):
    s = ff_log(["-i", str(path), "-vn", "-af", "silencedetect=n=-50dB:d=0.25", "-f", "null", "-"])
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", s)]
    ends = [float(x) for x in re.findall(r"silence_end: (-?[\d.]+)", s)]
    return starts, ends


def end_level(path, at):
    s = ff_log(["-ss", f"{max(0.0, at - 0.8):.3f}", "-t", "0.7", "-i", str(path), "-vn", "-af", "volumedetect",
                "-f", "null", "-"])
    m = re.search(r"mean_volume: (-?[\d.]+) dB", s)
    return float(m.group(1)) if m else -90.0


def master(src, dst, target, work):
    """Trims the silence, fades an abrupt end, and brings it to target LUFS with peaks under -1 dB."""
    D = probe(src)["duration"]
    starts, ends = silence_bounds(src)
    lead = ends[0] if starts and starts[0] <= 0.05 and ends else 0.0
    tail = None
    if starts and (len(starts) > len(ends) or (ends and ends[-1] >= D - 0.06)):
        tail = starts[-1]
    a = max(0.0, lead - 0.05)
    b = min(D, tail + 0.3) if tail and tail > a + 1 else D
    if b - a < 1:
        die("That take is silent (or nearly). Listen to it, and add the right file.")
    L = b - a
    abrupt = L > 20 and end_level(src, b) > -32
    chain = [f"atrim={a:.3f}:{b:.3f}", "asetpts=PTS-STARTPTS", "afade=t=in:d=0.02"]
    if abrupt:
        chain.append(f"afade=t=out:st={L - 2.5:.3f}:d=2.5")
    else:
        chain.append(f"afade=t=out:st={max(0.0, L - 0.05):.3f}:d=0.05")
    base = ",".join(chain)
    ln = f"loudnorm=I={target}:TP=-1.0:LRA=11"
    m1 = ff_log(["-i", str(src), "-vn", "-af", f"{base},{ln}:print_format=json", "-f", "null", "-"])
    js = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", m1, re.S)
    if js:
        mv = json.loads(js.group(0))
        try:
            ok = float(mv["input_i"]) > -70
        except ValueError:
            ok = False
    else:
        ok = False
    if ok:
        ln2 = (f"{ln}:measured_I={mv['input_i']}:measured_TP={mv['input_tp']}:measured_LRA={mv['input_lra']}:"
               f"measured_thresh={mv['input_thresh']}:offset={mv['target_offset']}:linear=true")
    else:
        ln2 = ln
    run_ff(["-i", str(src), "-vn", "-af", f"{base},{ln2},aresample=44100", "-ac", "2", "-c:a", "pcm_s24le",
            str(dst)], "master the song", cwd=work)
    return {"from": D, "to": probe(dst)["duration"], "lead": a, "cut_tail": D - b, "faded": abrupt}


LANG_CODES = {"english": "eng", "spanish": "spa", "french": "fra", "german": "deu", "portuguese": "por",
              "italian": "ita", "korean": "kor", "japanese": "jpn", "chinese": "zho", "hindi": "hin",
              "dutch": "nld", "arabic": "ara", "tagalog": "tgl", "polish": "pol", "swedish": "swe"}


def _id3_desc(body):
    """The description of a TXXX frame, lowercased."""
    enc, rest = body[:1], body[1:]
    if enc in (b"\x01", b"\x02"):
        for k in range(0, len(rest) - 1, 2):
            if rest[k:k + 2] == b"\x00\x00":
                try:
                    return rest[:k].decode("utf-16" if enc == b"\x01" else "utf-16-be").lower()
                except UnicodeDecodeError:
                    return ""
        return ""
    return rest.split(b"\x00", 1)[0].decode("latin-1").lower()


def id3_text(path, lyrics, comment, lang="eng"):
    """Writes the lyrics (USLT) and the comment (COMM) into the MP3's ID3 tag as real frames, the ones
    Apple Music and other players read. ffmpeg 6 saves both as TXXX frames, which players ignore."""
    d = Path(path).read_bytes()
    if d[:3] != b"ID3" or d[3] != 3 or d[5] & 0xC0:
        return False
    size = 0
    for b in d[6:10]:
        size = (size << 7) | (b & 0x7F)
    end = 10 + size
    frames, i = [], 10
    while i + 10 <= end and d[i:i + 1] not in (b"\x00", b""):
        fid = d[i:i + 4]
        n = struct.unpack(">I", d[i + 4:i + 8])[0]
        body = d[i + 10:i + 10 + n]
        if not (fid in (b"USLT", b"COMM") or (fid == b"TXXX" and _id3_desc(body) in ("uslt", "lyrics", "comment"))):
            frames.append(d[i:i + 10 + n])
        i += 10 + n

    def frame(fid, body):
        return fid + struct.pack(">I", len(body)) + b"\x00\x00" + body

    lb = lang.encode("ascii", "ignore")[:3].ljust(3, b"X")
    empty = "".encode("utf-16") + b"\x00\x00"
    if comment:
        frames.append(frame(b"COMM", b"\x01" + lb + empty + comment.encode("utf-16")))
    if lyrics:
        frames.append(frame(b"USLT", b"\x01" + lb + empty + lyrics.encode("utf-16")))
    blob = b"".join(frames) + b"\x00" * 512
    n = len(blob)
    head = b"ID3\x03\x00\x00" + bytes([(n >> 21) & 0x7F, (n >> 14) & 0x7F, (n >> 7) & 0x7F, n & 0x7F])
    tmp = Path(str(path) + ".part")
    tmp.write_bytes(head + blob + d[end:])
    os.replace(tmp, path)
    return True


def credit_line(take):
    src = (take.get("from") or "").lower()
    if "higgs" in src:
        return "Made with Claude. Music by ElevenLabs Music on Higgsfield."
    if "elevenmusic" in src or "eleven" in src:
        return "Made with Claude. Made with ElevenMusic."
    if "suno" in src:
        return "Made with Claude. Made with Suno."
    return "Made with Claude."


def make_video(d, s, G, master_wav, cover_jpg, dest, work, length):
    """A 1080x1920 video: the cover, the title, the sound wave and a progress bar."""
    W, H = 1080, 1920
    F = fonts()
    ink = Ink(work)
    title = " ".join(s["title"].split())
    tl, ts = split_title(title, F["sans"], 940, 92, 2)
    draws = []
    y = 1196
    for k, ln in enumerate(tl):
        draws.append(ink.draw(ln, F["sans"], ts, "white", "(w-text_w)/2", int(y + k * ts * 1.14)))
    y += len(tl) * ts * 1.14 + 8
    line = " · ".join(x for x in [(s.get("artist") or "").strip(), subtitle(s)] if x)
    if line:
        ls = fit(F["light"], [line], 940, 44)
        draws.append(ink.draw(line, F["light"], ls, col("#FFFFFF", 0.82), "(w-text_w)/2", int(y)))
    draws.append(f"drawbox=x=70:y=1716:w=940:h=10:color=white@0.25:t=fill")
    draws.append(ink.draw(spaced("MADE WITH AI"), F["light"], 24, col("#FFFFFF", 0.5), "(w-text_w)/2", 1836))
    fc = [f"[0:v]split[c1][c2]",
          f"[c1]scale=4:4:flags=area,scale={W}:{H}:flags=bilinear,eq=brightness=-0.14:saturation=1.15,"
          f"vignette=PI/4.5,format=rgba[bg]",
          f"[c2]scale=880:880,format=rgba[cv]",
          f"color=c=black@0.0:s={W}x{H},format=rgba,drawbox=x=104:y=262:w=880:h=880:color=black@0.6:t=fill,"
          f"gblur=sigma=26[sh]",
          "[bg][sh]overlay=0:0[b1]", "[b1][cv]overlay=100:240[b2]",
          f"[b2]{','.join(draws)},format=rgb24[v]"]
    run_ff(["-i", str(Path(cover_jpg).resolve()), "-filter_complex", ";".join(fc), "-map", "[v]", "-frames:v", "1",
            "base.png"], "draw the video", cwd=work)
    fc2 = ["[1:a]aformat=channel_layouts=mono,showwaves=s=940x220:mode=cline:rate=30:colors=white:scale=sqrt,"
           "format=rgba,colorchannelmixer=aa=0.92[wv]",
           "[0:v][wv]overlay=70:1452[v1]",
           f"color=c=black@0.0:s=940x10:r=30,format=rgba[track]",
           f"color=c=white:s=940x10:r=30,format=rgba[fill]",
           f"[track][fill]overlay=x='-940+940*t/{length:.3f}':y=0[pb]",
           "[v1][pb]overlay=70:1716,format=yuv420p[v]"]
    ff = ff_features()
    venc = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"] if ff and ff["x264"] else ["-c:v", "mpeg4", "-q:v", "3"]
    run_ff(["-loop", "1", "-framerate", "30", "-i", "base.png", "-i", str(Path(master_wav).resolve()),
            "-filter_complex", ";".join(fc2), "-map", "[v]", "-map", "1:a", "-t", f"{length:.3f}"] + venc +
           ["-r", "30", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
            str(Path(dest).resolve())], "make the video", cwd=work)


def cmd_finish(args):
    d, s, G = load_song(args)
    ff = ff_features() or die(NO_FFMPEG)
    if not s["takes"]:
        die("There's no take yet. Make the song (make), then add the MP3: add --latest, or add the file or link.")
    if args.take:
        if not 1 <= args.take <= len(s["takes"]):
            die(f"There's no take {args.take}: there {'is' if len(s['takes']) == 1 else 'are'} {len(s['takes'])}.")
        idx = args.take
    else:
        idx = s.get("pick") or len(s["takes"])
        idx = idx if 1 <= idx <= len(s["takes"]) else len(s["takes"])
    take = s["takes"][idx - 1]
    src = d / take["file"]
    if not src.is_file():
        die(f"The take {take['file']} is gone. Add it again.")
    s["pick"] = idx
    save_song(d, s)
    work = fresh_work(d)
    target = args.lufs
    m = master(src, work / "master.wav", target, work)
    lufs, peak = loudness(work / "master.wav")
    trims = []
    if m["lead"] > 0.1:
        trims.append(f"cut {m['lead']:.1f} s of silence at the start")
    if m["cut_tail"] > 0.3:
        trims.append(f"{m['cut_tail']:.1f} s at the end")
    if m["faded"]:
        trims.append("faded out the abrupt ending")
    loud = f"{lufs:.1f} LUFS" if lufs is not None else "?"
    pk = f", peaks {peak:.1f} dB" if peak is not None else ""
    out("MASTERED", f"take {idx}: {mmss(m['from'])} -> {mmss(m['to'])}" + (f" ({', '.join(trims)})" if trims else "")
        + f", {loud}{pk}")
    if take.get("kind") != "beat":
        _f, _w, _n, li = lyric_issues(read_lyrics(d), s, G)
        if li["lines"]:
            est = estimate(li["secs"], G, s["bpm"])
            if m["to"] < est * 0.6:
                out("WARN", f"Take {idx} is {mmss(m['to'])}, and the lyrics need about {mmss(est)}: it may be a preview "
                            "or cut short. Listen before you send it.")
    # the cover
    cover = d / "cover" / "cover.jpg"
    if not cover.is_file():
        look = s.get("look") or ("diss" if (s.get("diss") or {}).get("name") else G.get("look", "minimal"))
        art = d / s["cover_art"] if s.get("cover_art") and (d / s["cover_art"]).is_file() else None
        cover = render_cover(d, s, look, art)
        out("COVER", f"made one in the {look} look (cover --look to change it): {rel(d, cover)}")
    run_ff(["-i", str(cover.resolve()), "-vf", "scale=1400:1400", "-q:v", "2", "embed.jpg"], "shrink the cover",
           cwd=work)
    fin = d / "finished"
    fin.mkdir(exist_ok=True)
    name = safe_name(s["title"]) + (" (Beat)" if take.get("kind") == "beat" else "")
    text = read_lyrics(d)
    sheet = real_spelling(lyric_sheet(text), s) if take.get("kind") != "beat" else ""
    year = str(datetime.date.today().year)
    tags = ["-metadata", f"title={s['title']}" + (" (Beat)" if take.get("kind") == "beat" else ""),
            "-metadata", f"album={s['title']}", "-metadata", f"genre={G['name']}", "-metadata", f"date={year}"]
    if (s.get("artist") or "").strip():
        tags += ["-metadata", f"artist={s['artist'].strip()}", "-metadata", f"album_artist={s['artist'].strip()}"]
    credit = credit_line(take)
    if ff["mp3"]:
        song_file = fin / f"{name}.mp3"
        run_ff(["-i", "master.wav", "-i", "embed.jpg", "-map", "0:a", "-map", "1:v", "-c:a", "libmp3lame",
                "-b:a", "320k", "-c:v", "copy", "-id3v2_version", "3", "-metadata:s:v", "title=Album cover",
                "-metadata:s:v", "comment=Cover (front)"] + tags + [str(song_file.resolve())], "save the MP3", cwd=work)
        lang = LANG_CODES.get((s.get("language") or "english").strip().lower(), "eng")
        if not id3_text(song_file, sheet, credit, lang):
            out("NOTE", "Couldn't put the lyrics inside the MP3 (they're in the lyrics file next to it).")
            sheet_inside = False
        else:
            sheet_inside = bool(sheet)
        kind_txt = "320 kbps MP3"
    else:
        song_file = fin / f"{name}.m4a"
        extra = ["-metadata", f"comment={credit}"] + (["-metadata", f"lyrics={sheet}"] if sheet else [])
        run_ff(["-i", "master.wav", "-i", "embed.jpg", "-map", "0:a", "-map", "1:v", "-c:a", "aac", "-b:a", "256k",
                "-c:v", "copy", "-disposition:v", "attached_pic"] + tags + extra + [str(song_file.resolve())],
               "save the M4A", cwd=work)
        sheet_inside = bool(sheet)
        kind_txt = "256 kbps M4A"
    size = song_file.stat().st_size / 1e6
    inside = "the cover and the lyrics inside" if sheet_inside else "the cover inside"
    out("SONG", f"{song_file}  ({kind_txt}, {size:.1f} MB, {inside})")
    if sheet:
        lp = fin / f"{name} - lyrics.txt"
        lp.write_text(f"{s['title']}\n\n{sheet}\n", encoding="utf-8")
        out("LYRICS", str(lp))
    if not args.no_video:
        vid = fin / f"{name}.mp4"
        make_video(d, s, G, work / "master.wav", cover, vid, work, m["to"])
        out("VIDEO", f"{vid}  (1080x1920, {mmss(m['to'])}: plays right in a group chat, Stories or TikTok)")
    if args.wav:
        wv = fin / f"{name}.wav"
        shutil.copyfile(work / "master.wav", wv)
        out("WAV", f"{wv}  (24-bit, for uploading to a distributor)")
    shutil.rmtree(work, ignore_errors=True)
    out("OPEN IT", fin.resolve().as_uri())
    tip = ("send the video: it plays right in iMessage, WhatsApp and Instagram. The MP3 goes in any music app"
           if not args.no_video else "the MP3 goes in any music app, or send it in a chat")
    out("NEXT", tip)


# ---------------------------------------------------------------- status, list

def cmd_status(args):
    d, s, G = load_song(args)
    diss = s.get("diss") or {}
    out("SONG", f"{s['title']}  ({d})")
    out("SOUND", f"{G['name']}, {s['bpm']} BPM" + (f"; a diss track about {diss['name']}" if diss.get("name") else ""))
    text = read_lyrics(d)
    fixes, warns, _n, info = lyric_issues(text, s, G)
    if info["lines"]:
        est = estimate(info["secs"], G, s["bpm"])
        state = "LOOKS GOOD" if not fixes and not warns else f"{len(fixes)} to fix, {len(warns)} to look at"
        out("LYRICS", f"{info['lines']} lines, about {mmss(est)} ({state})")
    else:
        out("LYRICS", "none yet")
    cover = d / "cover" / "cover.jpg"
    out("COVER", f"cover/cover.jpg ({s.get('look') or 'default'} look)" if cover.exists() else "not made yet")
    if s["takes"]:
        parts = []
        for i, t in enumerate(s["takes"], 1):
            mark = " <- finish uses this" if i == (s.get("pick") or len(s["takes"])) else ""
            frm = f", {t['from']}" if t.get("from") else ""
            parts.append(f"{i}: {Path(t['file']).name} ({t.get('kind', 'song')}{frm}){mark}")
        out("TAKES", "; ".join(parts))
    else:
        out("TAKES", "none yet")
    fin = sorted((d / "finished").glob("*.mp*")) if (d / "finished").is_dir() else []
    out("FINISHED", ", ".join(p.name for p in fin) if fin else "not yet")
    if not info["lines"] and not s["takes"]:
        nxt = "write the lyrics in lyrics.txt, then check. Or a beat: make --beat"
    elif not s["takes"]:
        nxt = "make: then Higgsfield (credits, after a yes) or the free copy-paste page"
    elif not fin:
        nxt = "finish"
    else:
        nxt = "done: send the video in finished/"
    out("NEXT", nxt)


def cmd_list(args):
    home = music_home()
    songs = sorted(home.glob("*/song.json")) if home.exists() else []
    if not songs:
        out("SONGS", f"none yet in {home}")
        return
    cur = resolve_song(argparse.Namespace(song=None), must=False)
    out("SONGS", str(home))
    for p in songs:
        try:
            s = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        done = "finished" if list((p.parent / "finished").glob("*.mp*")) else (
            f"{len(s.get('takes') or [])} take(s)" if s.get("takes") else "writing")
        star = "*" if cur and p.parent.resolve() == cur.resolve() else " "
        print(f" {star} {p.parent.name:<34} {s.get('title', '')[:34]:<34} {s.get('genre', ''):<10} {done}")


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(prog="producer.py", description="The Music Producer tool.")
    ap.add_argument("--song", help="the song folder (default: the one you're on)")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("doctor", help="what this computer has")
    p = sub.add_parser("genres", help="the genres")
    p.add_argument("genre", nargs="?")
    p = sub.add_parser("new", help="start a song (or open it)")
    p.add_argument("title")
    p.add_argument("--genre", help="trap, pop, country... (genres lists them)")
    p.add_argument("--diss", help="the friend's name: a diss track about them")
    p.add_argument("--artist", help="your artist name, for the cover and the tags")
    p.add_argument("--bpm", type=int, help="the tempo (the genre sets it)")
    p.add_argument("--folder", help="where to keep it (default: a folder in ~/Music/Music Producer)")
    sub.add_parser("check", help="check the lyrics and the sound")
    p = sub.add_parser("make", help="the request for the music model, and the free copy-paste page")
    p.add_argument("--beat", action="store_true", help="just the beat, no vocals")
    p.add_argument("--cheap", action="store_true", help=f"the cheaper model ({MODEL_CHEAP})")
    p.add_argument("--length", help="how long, like 1:30 (a beat), or to override the estimate")
    p = sub.add_parser("add", help="add a take: a file, a link, or the newest song in Downloads")
    p.add_argument("file", nargs="?")
    p.add_argument("--latest", action="store_true", help="the newest song file in Downloads or on the Desktop")
    p.add_argument("--from", dest="from_", help="where it was made: Higgsfield, ElevenMusic, Suno")
    p.add_argument("--beat", action="store_true", help="it's the beat (no vocals)")
    p = sub.add_parser("cover", help="the cover art")
    p.add_argument("--look", help="diss, mixtape, neon, retro, minimal or soft")
    p.add_argument("--art", help="a picture to put on it (or none), remembered for next time")
    p.add_argument("--color", help="a hex colour, like #E63946")
    p = sub.add_parser("finish", help="master it, and make the MP3 and the video")
    p.add_argument("--take", type=int, help="which take (add numbers them)")
    p.add_argument("--lufs", type=float, default=-14.0, help="loudness (default -14, what streaming uses)")
    p.add_argument("--no-video", action="store_true", help="skip the video")
    p.add_argument("--wav", action="store_true", help="also save a 24-bit WAV")
    sub.add_parser("status", help="the song you're on, and what's next")
    sub.add_parser("list", help="every song")
    args = ap.parse_args()
    cmds = {"doctor": cmd_doctor, "genres": cmd_genres, "new": cmd_new, "check": cmd_check, "make": cmd_make,
            "add": cmd_add, "cover": cmd_cover, "finish": cmd_finish, "status": cmd_status, "list": cmd_list}
    if not args.cmd:
        ap.print_help()
        return
    cmds[args.cmd](args)


if __name__ == "__main__":
    main()
