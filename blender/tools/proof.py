"""Render proof stills of one shot and tile them into one stamped contact sheet.

    python blender/tools/proof.py "projects/backyard pool/v3" save 1,45,110,230
    python blender/tools/proof.py "projects/backyard pool" E09 85 --width 540 --samples 16

Prints the sheet path (read that one image instead of each still). Every tile is stamped
"PROOF <width>px · <samples> spp · f<frame>" so proofs are never mistaken for final quality.
Options: --out DIR (default <project>/work/proof, or <project>/../work/<name>/proof), --cols N, --tile H (sheet tile height, px).
"""
import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
BLENDER = os.environ.get("BLENDER", "C:/Program Files/Blender Foundation/Blender 5.3/blender.exe")


def stamp(im, text):
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", max(11, im.width // 22))
    w = d.textlength(text, font=f)
    d.rectangle((0, im.height - f.size - 8, w + 10, im.height), fill=(0, 0, 0))
    d.text((5, im.height - f.size - 5), text, font=f, fill=(255, 210, 60))
    return im


def sheet(paths, labels, cols, tile):
    ims = [Image.open(p).convert("RGB") for p in paths]
    ims = [stamp(im.resize((round(im.width * tile / im.height), tile)), t) for im, t in zip(ims, labels)]
    cols = min(cols, len(ims))
    rows = -(-len(ims) // cols)
    w = max(im.width for im in ims)
    out = Image.new("RGB", (w * cols, tile * rows), "black")
    for i, im in enumerate(ims):
        out.paste(im, ((i % cols) * w, (i // cols) * tile))
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("project")
    p.add_argument("shot")
    p.add_argument("frames", help="comma-separated local frames")
    p.add_argument("--width", type=int, default=360)
    p.add_argument("--samples", type=int, default=10)
    p.add_argument("--out")
    p.add_argument("--cols", type=int, default=8)
    p.add_argument("--tile", type=int, default=640)
    o = p.parse_args(argv)
    project = (REPO / o.project).resolve() if not Path(o.project).is_absolute() else Path(o.project)
    if o.out:
        out = Path(o.out).resolve()
    elif (project / "work").is_dir() or not (project.parent / "work").is_dir():
        out = project / "work" / "proof"
    else:                                   # a sub-episode such as projects/x/v3 -> projects/x/work/v3/proof
        out = project.parent / "work" / project.name / "proof"
    t0 = time.time()
    cmd = [BLENDER, "--factory-startup", "-b", "--python-exit-code", "1", "-P", str(REPO / "blender/render_project.py"),
           "--", str(project), o.shot, "--frames", o.frames, "--width", str(o.width), "--samples", str(o.samples),
           "--out", str(out)]
    run = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    saved = [line.split("Preview ", 1)[1].strip() for line in run.stdout.splitlines() if line.startswith("Preview ")]
    if run.returncode or not saved:
        tail = "\n".join((run.stdout + run.stderr).splitlines()[-30:])
        sys.exit(f"proof failed (exit {run.returncode}):\n{tail}")
    frames = [int(Path(s).stem) for s in saved]
    labels = [f"PROOF {o.width}px · {o.samples} spp · f{f:04}" for f in frames]
    dest = Path(saved[0]).parent.with_name(Path(saved[0]).parent.name + "_sheet.png")
    sheet(saved, labels, o.cols, o.tile).save(dest)
    print(f"{len(saved)} frames in {time.time() - t0:.0f}s")
    print(dest)


if __name__ == "__main__":
    main()
