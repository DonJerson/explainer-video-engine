"""Assemble Concrete Boat V3 (engine.episode.assemble): picture, chips, captions, sound.

    python v3/cut.py --width 540 --review     # animatic: stand-ins tagged, slates for unbuilt shots
    python v3/cut.py --width 1080 --clean     # master + caption-free master + SRT

Picture per scene: work/v3/renders/<scene> (new shot) > STAND_IN below > slate.
Audio: work/v3/mix.wav (soundtrack.py) when newer than the narration, else dry narration.
"""
import argparse
import re
import sys

import script
from script import FPS, OUT, ROOT, SCENES, WORK

sys.path.insert(0, str(ROOT.parents[1] / "blender"))
from engine.episode import assemble  # noqa: E402
from engine.episode.assemble import seq  # noqa: E402
from engine.episode.chips import counter_chip, tag_chip  # noqa: E402
from edit import plan  # noqa: E402

W = ROOT / "work"
EP, PILOT, RAIN = W / "episode/renders", W / "pilot", W / "v2/rain"
EXT = W / "v3/extend"          # V3 re-renders of existing shots (render_all.sh: e09x, night)
CAPTION_CENTER = 1190          # 62 % of 1920: clear of the TikTok / Reels caption and username band

# Existing footage standing in for (or kept as) a scene. 1-based local frames of the source.
STAND_IN = {
    "hook": seq(EP / "E01-hole_hose", 1, 180) + seq(EP / "E02-mud_collapse", 1, 18),
    "mud": seq(EP / "E02-mud_collapse", 19, 165),
    # From 15 so the pour starts on "pour" and the snap (E03 frame 164) lands on "snaps".
    "crack": seq(EP / "E03-plain_concrete", 15, 195),
    "gravel": seq(EP / "E04-rebar_gunite", 1, 50) + seq(PILOT / "00-Floor", 1, 57),
    "cage": seq(EP / "E04-rebar_gunite", 51, 255),
    "sponge": seq(EP / "E05-porous_leak", 1, 189),
    "plaster": seq(EP / "E06-plaster_tile", 1, 210),
    "soup": seq(EP / "E07-green_swamp", 1, 143),
    "circulate": seq(EP / "E08-skimmer_filter", 1, 205) + seq(EP / "E09-return_jets", 1, 85),
    "storm": seq(EXT / "renders/E09-return_jets", 86, 142) + seq(RAIN, 1, 175, "a{:04}.png"),
    "boat": seq(RAIN, 1, 147, "b{:04}.png"),
    "pop": seq(RAIN, 148, 285, "lift{:04}.png"),
    "rewind": seq(RAIN, 285, 148, "lift{:04}.png", 2) + seq(RAIN, 147, 1, "b{:04}.png", 4),
    # Pilot valve opens on its frame 151; 12 held frames + 00-Floor put that on "clicks" (local 163).
    "valve": seq(PILOT / "00-Floor", 1, 1) * 12 + seq(PILOT / "00-Floor", 1, 57) + seq(PILOT / "01-Valve", 58, 270),
    "night": seq(PILOT / "02-Night", 1, 150) + seq(EXT / "night-reveal", 1, 150),
}
KEEP = {"hook", "mud", "plaster", "soup"}   # V1 footage kept as the final picture

# Time-lapse counters (local frames): number runs v over `run`, chip shows over `show`.
COUNTERS = {
    "bake": dict(unit="HOUR", v=(1, 6), run=(14, 64), show=(10, 160)),
    "wood": dict(unit="MONTH", v=(1, 10), run=(72, 132), show=(66, 190)),
    "rust": dict(unit="YEAR", v=(1, 6), run=(45, 100), show=(40, 190)),
    "cure": dict(unit="DAY", v=(1, 7), run=(18, 170), show=(14, 195), meter=("STRENGTH", .1, .7)),
    "chlorine": dict(unit="DAY", v=(0, 9), run=(34, 170), show=(30, 215)),
}
TAGS = {"valve": "SIMPLIFIED"}


def chips(item, local, width):
    if item["id"] in TAGS:
        return tag_chip(width, TAGS[item["id"]])
    spec = COUNTERS.get(item["id"])
    return counter_chip(width, spec, local) if spec else None


def briefs():
    """Scene id -> one-line picture brief from the script document (for slates)."""
    rows = re.findall(r"^\| \d+:\d\d \| (.+?) \| (.+?) \| (.+?) \|$",
                      (ROOT / "docs/concrete-boat-v3.md").read_text(encoding="utf8"), re.M)
    assert len(rows) == len(SCENES), (len(rows), len(SCENES))
    return {s["id"]: re.sub(r"\*\*", "", r[1]) for s, r in zip(SCENES, rows)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--width", type=int, default=540)
    p.add_argument("--review", action="store_true", help="tag stand-ins and allow slates")
    p.add_argument("--clean", action="store_true", help="also write a caption-free master")
    o = p.parse_args()
    edit = plan()
    total = sum(i["length"] for i in edit)
    OUT.mkdir(parents=True, exist_ok=True)
    track = WORK / "mix.wav"
    if not track.exists() or track.stat().st_mtime < (WORK / "voice.json").stat().st_mtime:
        track = WORK / "narration.wav"
        assemble.write_wav(track, assemble.narration(script, edit, total))
    picture = lambda item: assemble.frames_for(WORK, item, STAND_IN, KEEP)  # noqa: E731
    kw = dict(picture=picture, overlays=[chips], review=o.review, caption_center=CAPTION_CENTER, briefs=briefs())
    name = "Concrete-Boat-V3-animatic.mp4" if o.review else "Concrete-Boat-V3.mp4"
    status, cues = assemble.encode(script, edit, o.width, track, OUT / name, **kw)
    if o.clean:
        assemble.encode(script, edit, o.width, track, OUT / "Concrete-Boat-V3-clean.mp4", captions=False,
                        **{k: v for k, v in kw.items()})
    assemble.srt(cues, OUT / "Concrete-Boat-V3.srt")
    for k in ("new", "keep", "stand-in", "slate"):
        print(f"{k:9}", " ".join(i for i, v in status.items() if v == k))
    print("wrote", OUT / name, f"{total} frames, {total / FPS:.2f}s")


if __name__ == "__main__":
    main()
