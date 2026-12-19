"""Final-render a list of shots, one fresh Blender per shot, resumable and logged.

    python blender/tools/render_queue.py "projects/backyard pool/v3" tarp wood gravel --out "projects/backyard pool/work/v3"
    python blender/tools/render_queue.py "projects/backyard pool/v3" --all --status

Defaults: 1080 px, 38 samples, motion blur. Frames that already exist are skipped (--resume), so
stopping and re-running continues. The last frame of an interrupted shot can be half-written: the
queue deletes any unreadable PNG before resuming. --status only reports progress per shot.
Logs go to <out>/render-logs/<shot>.log; one line per shot to stdout.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image

REPO = Path(__file__).resolve().parents[2]
BLENDER = os.environ.get("BLENDER", "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe")


def drop_broken(folder):
    for p in sorted(folder.glob("*.png"))[-3:]:
        try:
            Image.open(p).load()
        except Exception:
            print("removing unreadable", p.name)
            p.unlink()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project")
    p.add_argument("shots", nargs="*")
    p.add_argument("--all", action="store_true", help="every shot in the project's episode.json")
    p.add_argument("--out", help="default <project>/work")
    p.add_argument("--width", type=int, default=1080)
    p.add_argument("--samples", type=int, default=38)
    p.add_argument("--no-blur", action="store_true")
    p.add_argument("--status", action="store_true")
    o = p.parse_args(argv)
    project = (REPO / o.project).resolve()
    manifest = json.loads((project / "blender/episode.json").read_text())
    frames = {s["id"]: s["frames"] for s in manifest["shots"]}
    labels = {s["id"]: s["label"][0] for s in manifest["shots"]}
    shots = list(frames) if o.all else o.shots
    out = Path(o.out).resolve() if o.out else project / "work"
    logs = out / "render-logs"
    logs.mkdir(parents=True, exist_ok=True)
    for shot in shots:
        sid = next((k for k, v in labels.items() if shot in (k, v)), shot)
        folder = out / "renders" / labels.get(sid, shot)
        have = len(list(folder.glob("[0-9][0-9][0-9][0-9].png"))) if folder.exists() else 0
        need = frames.get(sid, 0)
        if o.status or have >= need:
            print(f"{shot:12} {have:4}/{need} {'done' if have >= need else ''}", flush=True)
            continue
        if folder.exists():
            drop_broken(folder)
        t0 = time.time()
        cmd = [BLENDER, "--factory-startup", "-b", "--python-exit-code", "1", "-P", str(REPO / "blender/render_project.py"),
               "--", str(project), shot, "--anim", "--resume", "--width", str(o.width), "--samples", str(o.samples),
               "--out", str(out)] + ([] if o.no_blur else ["--blur"])
        with open(logs / f"{shot}.log", "w") as log:
            code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT).returncode
        have = len(list(folder.glob("[0-9][0-9][0-9][0-9].png")))
        print(f"{shot:12} {have:4}/{need} exit={code} {time.time() - t0:5.0f}s", flush=True)
        if code:
            sys.exit(f"{shot} failed: see {logs / (shot + '.log')}")


if __name__ == "__main__":
    main()
