"""Build a shot from the selected project manifest."""
import argparse
import os
import importlib
import json
from pathlib import Path
import sys
import time

import bpy

from .render import configure
from .studio import Studio


def gpu_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = path.open('a+b')
    if os.name == 'nt':
        import msvcrt
        handle.seek(0)
        while True:
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except PermissionError:
                time.sleep(1)
    else:
        import fcntl
        fcntl.flock(handle, fcntl.LOCK_EX)
    return handle


def find(sheet, label):
    for shot in sheet['shots']:
        if label in shot['label'] or label == shot['id'] or shot['label'][0].startswith(label+'-'):
            return shot
    raise SystemExit(f'Unknown shot {label}')


def build(sheet, label, width, samples, device='AUTO', blur=False):
    shot = find(sheet, label)
    module = importlib.import_module(shot['id'])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    st = Studio(getattr(module, 'LOOK', 'reference'), getattr(module, 'TIME', 'day'))
    configure(st, width, samples, device, blur)
    sc = st.scene
    sc.frame_start, sc.frame_end = 1, shot['frames']
    sc.render.fps = sheet["fps"]
    module.build(st, shot)
    sc.frame_start, sc.frame_end = 1, shot['frames']
    sc.frame_set(1)
    sc.name = f"{sheet['title']} | {shot['label'][0]}"
    sc['shot'] = shot['id']
    sc['global_frames'] = shot['global_frames']
    sc['material_direction'] = st.look
    sc['lighting'] = st.time
    return shot, sc


def main(project, argv):
    """Run one project per fresh Blender process to isolate shot imports."""
    project = Path(project).resolve()
    sys.path[:0] = [str(project), str(project / 'shots')]
    sheet = json.loads((project / 'episode.json').read_text(encoding='utf8'))
    work = project.parent / 'work' / 'episode'

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('label')
    p.add_argument('--width', type=int, default=360)
    p.add_argument('--samples', type=int, default=12)
    p.add_argument('--device', default='AUTO')
    p.add_argument('--frames', default='', help='comma-separated local frames to render as stills')
    p.add_argument('--anim', action='store_true', help='render the whole range (or --start/--end) as PNGs')
    p.add_argument('--start', type=int)
    p.add_argument('--end', type=int)
    p.add_argument('--resume', action='store_true', help='skip frames that already exist (with --anim)')
    p.add_argument('--blur', action='store_true')
    p.add_argument('--save', action='store_true', help='pack and save work/episode/<label>.blend')
    p.add_argument('--build-only', action='store_true')
    p.add_argument('--out', default=str(work))
    o = p.parse_args(argv)
    if not bpy.app.background:
        raise RuntimeError('Run in a fresh background Blender process (blender/bin/shot.sh).')
    shot, sc = build(sheet, o.label, o.width, o.samples, o.device, o.blur)
    label = shot['label'][0]
    out = Path(o.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    print('Scene assembled', len(sc.objects), 'objects', flush=True)
    if o.save:
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.file.pack_all()
        sc.render.filepath = '//renders/' + label + '/####'
        bpy.ops.wm.save_as_mainfile(filepath=str(out / (label + '.blend')), compress=True)
        print('Saved', out / (label + '.blend'), flush=True)
    if o.build_only:
        return
    lock = gpu_lock(Path(__file__).resolve().parents[2] / "work" / ".gpu.lock") if o.device != 'CPU' else None
    try:
        if o.anim:
            dst = out / 'renders' / label
            dst.mkdir(parents=True, exist_ok=True)
            sc.render.filepath = str(dst / '####')
            sc.frame_start = o.start or 1
            sc.frame_end = o.end or shot['frames']
            sc.render.use_overwrite = not o.resume
            sc.render.use_placeholder = o.resume
            bpy.ops.render.render(animation=True)
        else:
            dst = out / 'previews' / label
            dst.mkdir(parents=True, exist_ok=True)
            frames = [int(f) for f in o.frames.split(',') if f] or [1, shot['frames'] // 2, shot['frames']]
            for f in frames:
                sc.frame_set(f)
                sc.render.filepath = str(dst / f'{f:04}.png')
                bpy.ops.render.render(write_still=True)
                print('Preview', sc.render.filepath, flush=True)
    finally:
        if lock:
            lock.close()
