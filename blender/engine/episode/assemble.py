"""Assemble an episode: per-scene picture, 2D chips, V1-style captions, audio -> H.264 mp4 + SRT.

Picture per scene, first match wins (see frames_for):
  1. WORK/renders/<scene>/####.png with at least `length` frames (a new Blender shot)
  2. stand_in[scene]: a list of existing PNGs (padded with its last frame)
  3. a slate naming the missing shot (review builds)
"""
import json
import subprocess
import wave
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine import editorial

HZ = 48000


def seq(folder, first, last, pattern="{:04}.png", step=1):
    """1-based frame paths; first > last runs backwards (for rewinds)."""
    rng = range(first, last + 1, step) if first <= last else range(first, last - 1, -step)
    return [folder / pattern.format(i) for i in rng]


@lru_cache(None)
def _font(size, bold=True):
    return ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf", size)


def slate(width, height, scene, brief):
    im = Image.new("RGB", (width, height), "#1b2a33")
    d = ImageDraw.Draw(im)
    s = width / 1080
    d.text((60 * s, 380 * s), "NEW SHOT NEEDED", font=_font(round(40 * s)), fill="#ffbc42")
    d.text((60 * s, 440 * s), scene.upper(), font=_font(round(84 * s)), fill="#fff4dc")
    words, line, y = brief.split(), "", 600 * s
    for w in words + [None]:
        if w is None or _font(round(40 * s), False).getlength(line + " " + w) > width - 120 * s:
            d.text((60 * s, y), line.strip(), font=_font(round(40 * s), False), fill="#cfe3ea")
            y, line = y + 56 * s, ""
        if w:
            line += " " + w
    return im


def tag(im, text, color):
    d = ImageDraw.Draw(im)
    s = im.width / 1080
    f = _font(round(30 * s))
    d.rounded_rectangle((30 * s, 30 * s, 30 * s + f.getlength(text) + 40 * s, 86 * s), 12 * s, fill=color)
    d.text((50 * s, 58 * s), text, font=f, fill="black", anchor="lm")


def frames_for(work, item, stand_in, keep=()):
    """(files, kind) with kind in new | keep | stand-in | slate."""
    new = work / "renders" / item["id"]
    files = sorted(new.glob("[0-9][0-9][0-9][0-9].png")) if new.exists() else []
    if len(files) >= item["length"]:
        return files[: item["length"]], "new"
    src = stand_in.get(item["id"])
    if src and all(p.exists() for p in src):
        src = src[: item["length"]]
        return src + [src[-1]] * (item["length"] - len(src)), "keep" if item["id"] in keep else "stand-in"
    return None, "slate"


def caption_cues(script, edit):
    """2-3 word caption chunks (seconds, global), split on authored ' / ' marks and punctuation."""
    cues, seen = [], []
    marks = {v["id"]: [g["marked"] for g in v["segs"]] for v in json.loads((script.WORK / "voice.json").read_text())}
    for item in edit:
        for cue in item["cues"]:
            marked = marks[item["id"]][seen.count(item["id"])]
            seen.append(item["id"])
            merged, words = [], iter(cue["words"])
            for part in marked.split(" / "):
                group, tokens = [], part.split()
                for token in tokens:
                    group.append(next(words))
                    if token[-1] in ",.?!" and token is not tokens[-1]:
                        merged.append(group)
                        group = []
                if group:
                    merged.append(group)
            for group in merged:
                cues.append(dict(text=" ".join(g["word"] for g in group),
                                 starts=[(item["frame"] + g["start"]) / script.FPS for g in group],
                                 end=(item["frame"] + group[-1]["end"]) / script.FPS + .08))
    for a, b in zip(cues, cues[1:]):
        a["end"] = min(max(a["end"], b["starts"][0] - .25 if b["starts"][0] - a["end"] < .5 else a["end"]),
                       b["starts"][0])
    return cues


def narration(script, edit, total):
    """Dry narration only (stereo, 48 kHz) for animatics before a sound mix exists."""
    import soundfile as sf
    track = np.zeros(int(total / script.FPS * HZ) + HZ, np.float32)
    for item in edit:
        for cue in item["cues"]:
            a, hz = sf.read(script.WORK / "voice" / cue["file"], dtype="float32")
            a = np.interp(np.arange(int(len(a) * HZ / hz)) * hz / HZ, np.arange(len(a)), a)
            at = int((item["frame"] + cue["start"]) / script.FPS * HZ)
            track[at: at + len(a)] += a * 0.9
    track = track[: int(total / script.FPS * HZ)]
    return np.repeat(track[:, None], 2, axis=1)


def write_wav(path, stereo):
    with wave.open(str(path), "wb") as f:
        f.setnchannels(2)
        f.setsampwidth(2)
        f.setframerate(HZ)
        f.writeframes((np.clip(stereo, -1, 1) * 32767).astype("<i2").tobytes())


def srt(cues, path):
    rows = [f"{i}\n{editorial.timecode(c['starts'][0])} --> {editorial.timecode(c['end'])}\n{c['text']}\n"
            for i, c in enumerate(cues, 1)]
    path.write_text("\n".join(rows), encoding="utf8")


def _over(im, layer):
    return im if layer is None else Image.alpha_composite(im.convert("RGBA"), layer).convert("RGB")


def encode(script, edit, width, track, dest, picture, overlays=(), review=False, captions=True,
           caption_center=1490, briefs=None):
    """picture(item) -> (files, kind); overlays: callables (item, local_frame_1based, width) -> RGBA layer | None.
    Returns ({scene: kind}, caption cues)."""
    height = round(width * 16 / 9)
    cues = caption_cues(script, edit)
    total = sum(i["length"] for i in edit)
    args = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{width}x{height}", "-r", str(script.FPS), "-i", "-", "-i", str(track),
            "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-crf", "18" if review else "15",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(dest)]
    enc = subprocess.Popen(args, stdin=subprocess.PIPE)
    status, frame = {}, 0
    for item in edit:
        files, kind = picture(item)
        status[item["id"]] = kind
        still = slate(width, height, item["id"], (briefs or {}).get(item["id"], "")) if files is None else None
        for local in range(item["length"]):
            im = still.copy() if still else Image.open(files[local]).convert("RGB").resize((width, height), Image.LANCZOS)
            if review and kind == "stand-in":
                tag(im, "STAND-IN · V1 footage", "#ffbc42")
            for ov in overlays:
                im = _over(im, ov(item, local + 1, width))
            if captions:
                cid, idx = editorial.active_word(frame, cues, script.FPS)
                if cid >= 0:
                    im = _over(im, editorial.caption_layer(cid, idx, False, width, cues, center=caption_center))
            enc.stdin.write(im.tobytes())
            frame += 1
    enc.stdin.close()
    if enc.wait():
        raise SystemExit("ffmpeg failed")
    assert frame == total
    return status, cues
