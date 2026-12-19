# /// script
# requires-python = ">=3.11"
# dependencies = ["pillow==13.0.0", "imageio-ffmpeg==0.8.2"]
# ///
"""Typeset captions at output resolution, then mux the existing episode audio."""
import sys
from pathlib import Path
import argparse
import json
import os
import shutil
import tempfile
import wave

import imageio_ffmpeg
from PIL import Image

POOL = Path(__file__).resolve().parent
ROOT = POOL.parent
AUDIO = POOL / 'assets' / 'audio'
CUES = json.loads((AUDIO / 'cues.json').read_text())
sys.path.insert(0, str(POOL.parents[2] / 'blender'))
from engine.editorial import active_word, caption_layer, link_or_copy, mux, timecode
FPS = 30
SHOTS = [('00-Floor',1,57),('01-Valve',58,270),('02-Night',1,150),('03-Reveal',1,150)]
COUNT = sum(end-start+1 for _, start, end in SHOTS)
CLICK = 150  # Zero-based editorial frame, five seconds from the start of the excerpt.
FFMPEG = os.environ.get('FFMPEG') or shutil.which('ffmpeg') or imageio_ffmpeg.get_ffmpeg_exe()


def sequence(folder):
    return [folder/name/f"{i:04}.png" for name,first,last in SHOTS for i in range(first,last+1)]


def encode(src, destination, clean=False):
    files=sequence(src)
    missing=[p for p in files if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"{len(missing)} frames missing, starting with {missing[0]}")
    assert COUNT==570 and active_word(CLICK, CUES, FPS)==(4,1)
    with wave.open(str(AUDIO/'concrete-boat-excerpt.wav')) as track:
        assert track.getnframes()==COUNT*1600 and track.getframerate()==48000
    with Image.open(files[0]) as f:
        width,height=f.size
    if (width,height)!=(1080,1920):
        raise ValueError('Render the master frames at 1080 × 1920.')
    destination.mkdir(parents=True,exist_ok=True)
    stem='Concrete-Boat-clean' if clean else 'Concrete-Boat'
    mp4=destination/(stem+'.mp4')
    with tempfile.TemporaryDirectory(prefix='edit-',dir=src) as td:
        work=Path(td)
        plates=work/'plates'
        typeset=work/'type'
        plates.mkdir()
        typeset.mkdir()
        overlays={}
        for frame,path in enumerate(files):
            with Image.open(path) as f:
                if f.size!=(width,height):
                    raise ValueError(f'Inconsistent size for {path}')
                f.verify()
            filename=f'{frame:04d}.png'
            link_or_copy(path,plates/filename)
            if not clean:
                cid,word=active_word(frame, CUES, FPS)
                key=(cid,word,57<=frame<251)
                if key not in overlays:
                    layer=caption_layer(*key,width,CUES)
                    overlay=work/f'caption-{len(overlays)}.png'
                    layer.save(overlay,compress_level=3)
                    overlays[key]=overlay
                link_or_copy(overlays[key],typeset/filename)
        mux(FFMPEG, plates, AUDIO / 'concrete-boat-excerpt.wav', work / 'video.mp4',
            fps=FPS, title='Concrete Boat | Why the valve opens',
            typeset=None if clean else typeset)
        os.replace(work/'video.mp4',mp4)
    (destination/'Concrete-Boat.srt').write_text(''.join(
        f"{i+1}\n{timecode(cue['starts'][0])} --> {timecode(cue['end'])}\n{cue['text']}\n\n"
        for i,cue in enumerate(CUES)),encoding='utf8')
    print(f'{mp4} • {COUNT} frames • {COUNT/FPS:g} seconds')


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--src',type=Path,default=ROOT/'work'/'pilot')
    ap.add_argument('--out',type=Path,default=ROOT/'output'/'ConcreteBoat')
    ap.add_argument('--clean',action='store_true',help='omit the graphical captions and scale tag')
    args=ap.parse_args()
    encode(args.src,args.out,args.clean)
