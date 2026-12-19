# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0", "imageio-ffmpeg==0.8.2"]
# ///
"""Assemble the full 88.5 s Concrete Boat episode: frames, captions, audio.

Shot order and lengths come from episode.json. Unbuilt shots read
work/episode/renders/<label>/0001.png..; the pilot shots read the pilot
renders exactly as finish.py maps them (finish.SHOTS). Captions reuse
the shared caption renderer with the full-length cue sheet.

  --check          report missing frames per shot, encode nothing
  --allow-missing  substitute a dark slate (shot label) for missing frames
  --clean          only the clean (caption-free) master
"""
from pathlib import Path
import argparse
import json
import os
import sys
import tempfile
import wave

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import finish
from engine import editorial

POOL = finish.POOL
ROOT = finish.ROOT
AUDIO = finish.AUDIO
EPISODE = json.loads((POOL / 'episode.json').read_text())
FPS = EPISODE["fps"]
CUES = json.loads((AUDIO / 'cues-full.json').read_text())
TRACK = AUDIO / 'concrete-boat.wav'
FFMPEG = finish.FFMPEG

# Pilot frame mapping is owned by finish.py: label -> (first, last) file numbers.
PILOT = {name: (first, last) for name, first, last in finish.SHOTS}
# finish.py tags excerpt frames 57 <= f < 251 (zero-based, from the start of
# 00-Floor) as illustrative scale. Expressed per shot in zero-based local frames.
ILLUSTRATIVE = {'hydrostatic_valve': (57, 251)}
CLICK = 2235  # global zero-based frame of the valve click ("it clicks open").


def plan(renders, pilot):
    overrides = {}
    for shot in EPISODE['shots']:
        if shot['built']:
            files = overrides[shot['id']] = []
            for name in shot['label']:
                first, last = PILOT[name]
                files.extend(pilot / name / f'{i:04}.png' for i in range(first, last + 1))
    return editorial.plan(EPISODE, renders, overrides)


def active_word(frame):
    return editorial.active_word(frame, CUES, FPS)


def illustrative_ranges(shots):
    ranges = []
    for shot, start, _ in shots:
        if shot['id'] in ILLUSTRATIVE:
            a, b = ILLUSTRATIVE[shot['id']]
            ranges.append((start + a, start + b))
    return ranges


def runs(numbers):
    """Compress sorted ints into 'a-b' spans."""
    spans, first, prev = [], None, None
    for n in numbers:
        if first is None:
            first = prev = n
        elif n == prev + 1:
            prev = n
        else:
            spans.append((first, prev))
            first = prev = n
    if first is not None:
        spans.append((first, prev))
    return ', '.join(f'{a}' if a == b else f'{a}-{b}' for a, b in spans)


def check(shots):
    total = 0
    for shot, start, files in shots:
        missing = [i + 1 for i, p in enumerate(files) if not p.is_file()]
        total += len(missing)
        label = '+'.join(shot['label'])
        src = files[0].parent
        state = 'OK' if not missing else (f'MISSING ALL {len(files)}' if len(missing) == len(files)
                                          else f'MISSING {len(missing)}/{len(files)} local {runs(missing)}')
        print(f"{label:<22} global {start:4}-{start + len(files) - 1:4}  {state}  [{src.relative_to(ROOT) if src.is_relative_to(ROOT) else src}]")
    print(f'{total} of {sum(len(f) for _, _, f in shots)} frames missing')
    return total


def slate(shot, size, path):
    w, h = size
    q = lambda x: round(x * w / 1080)
    img = Image.new('RGB', size, (16, 20, 28))
    d = ImageDraw.Draw(img)
    d.rectangle((q(60), q(300), w - q(60), q(1100)), outline=(70, 80, 96), width=q(4))
    label = '+'.join(shot['label'])
    d.text((w // 2, q(520)), label, font=editorial.face(q(64), 800), fill='#EFF5FF', anchor='mm')
    d.text((w // 2, q(640)), 'NOT RENDERED', font=editorial.face(q(44), 700), fill='#FFBB4C', anchor='mm')
    s, e = shot['global_frames']
    d.text((w // 2, q(760)), f"global {s}-{e - 1}  ·  {shot['frames']} frames", font=editorial.face(q(34), 500),
           fill='#9AA6B8', anchor='mm')
    img.save(path, compress_level=1)


def encode(shots, count, destination, clean, allow_missing):
    assert count == 2655 and active_word(CLICK) == (65, 1), active_word(CLICK)
    assert CUES[65]['text'].split()[1] == 'clicks'
    with wave.open(str(TRACK)) as track:
        assert track.getnframes() == count * 1600 and track.getframerate() == 48000 and track.getnchannels() == 2
    present = [p for _, _, files in shots for p in files if p.is_file()]
    if not present:
        raise FileNotFoundError('no rendered frames at all')
    with Image.open(present[0]) as f:
        width, height = f.size
    if (width, height) != (EPISODE['width'], EPISODE['height']):
        raise ValueError('Render the master frames at 1080 × 1920.')
    illus = illustrative_ranges(shots)
    destination.mkdir(parents=True, exist_ok=True)
    stems = ['Concrete-Boat-Full-clean'] if clean else ['Concrete-Boat-Full', 'Concrete-Boat-Full-clean']
    scratch = ROOT / 'work' / 'episode'
    scratch.mkdir(parents=True, exist_ok=True)
    slated = 0
    with tempfile.TemporaryDirectory(prefix='edit-', dir=scratch) as td:
        work = Path(td)
        plates, typeset = work / 'plates', work / 'type'
        plates.mkdir()
        typeset.mkdir()
        overlays, slates = {}, {}
        frame = 0
        for shot, start, files in shots:
            assert frame == start
            for path in files:
                target = plates / f'{frame:04d}.png'
                if path.is_file():
                    with Image.open(path) as f:
                        if f.size != (width, height):
                            raise ValueError(f'Inconsistent size for {path}')
                        f.verify()
                    editorial.link_or_copy(path, target)
                elif allow_missing:
                    if shot['id'] not in slates:
                        slates[shot['id']] = work / f"slate-{shot['id']}.png"
                        slate(shot, (width, height), slates[shot['id']])
                    editorial.link_or_copy(slates[shot['id']], target)
                    slated += 1
                else:
                    raise FileNotFoundError(f'missing {path} (run --check, or --allow-missing)')
                if not clean:
                    cid, word = active_word(frame)
                    key = (cid, word, any(a <= frame < b for a, b in illus))
                    if key not in overlays:
                        overlay = work / f'caption-{len(overlays)}.png'
                        editorial.caption_layer(*key, width, CUES).save(overlay, compress_level=3)
                        overlays[key] = overlay
                    editorial.link_or_copy(overlays[key], typeset / f'{frame:04d}.png')
                frame += 1
        assert frame == count
        for stem in stems:
            captions = stem == 'Concrete-Boat-Full'
            editorial.mux(FFMPEG, plates, TRACK, work / 'video.mp4', fps=FPS,
                          title='Concrete Boat | How a backyard pool is engineered',
                          typeset=typeset if captions else None)
            mp4 = destination / (stem + '.mp4')
            os.replace(work / 'video.mp4', mp4)
            print(f'{mp4} • {count} frames • {count / FPS:g} seconds' + (f' • {slated} SLATE frames' if slated else ''))
    (destination / 'Concrete-Boat-Full.srt').write_text(''.join(
        f"{i + 1}\n{editorial.timecode(cue['starts'][0])} --> {editorial.timecode(cue['end'])}\n{cue['text']}\n\n"
        for i, cue in enumerate(CUES)), encoding='utf8')
    if slated:
        print(f'WARNING: {slated} frames are placeholder slates; this is a pipeline test, not a deliverable.')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--renders', type=Path, default=ROOT / 'work' / 'episode' / 'renders')
    ap.add_argument('--pilot', type=Path, default=ROOT / 'work' / 'pilot')
    ap.add_argument('--out', type=Path, default=ROOT / 'output' / 'ConcreteBoat')
    ap.add_argument('--clean', action='store_true', help='write only the caption-free master')
    ap.add_argument('--check', action='store_true', help='only report missing frames per shot')
    ap.add_argument('--allow-missing', action='store_true', help='use a labelled slate for missing frames')
    a = ap.parse_args()
    shots, count = plan(a.renders, a.pilot)
    if a.check:
        sys.exit(1 if check(shots) else 0)
    encode(shots, count, a.out, a.clean, a.allow_missing)
