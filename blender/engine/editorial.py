"""Shared portrait caption layout, cue timing and frame staging."""
from bisect import bisect_right
from functools import lru_cache
import os
from pathlib import Path
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = Path(__file__).resolve().parent / 'assets' / 'caption' / 'Montserrat.ttf'


def timecode(s):
    ms = round(s*1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}"


@lru_cache(None)
def face(size, weight=900):
    f = ImageFont.truetype(str(FONT),size)
    f.set_variation_by_axes([weight])
    return f


def active_word(frame, cues, fps):
    t = (frame+.5)/fps
    for cue_id, cue in enumerate(cues):
        if cue['starts'][0] <= t < cue['end']:
            return cue_id, bisect_right(cue['starts'],t)-1
    return -1,-1


def caption_layer(cue_id, index, illustrative, width, cues, center=1490):
    """No render touches this 2D layer until editorial. Keep a sharp, dark keyline."""
    scale=width/1080
    q=lambda x:round(x*scale)
    size=(width,round(width*16/9))
    layer=Image.new("RGBA",size)
    draw=ImageDraw.Draw(layer)
    if illustrative:
        scale_font=face(q(24),730)
        text="ILLUSTRATIVE SCALE"
        tw=round(scale_font.getlength(text))
        x,y=width-q(72),q(167)
        draw.rounded_rectangle((x-tw-q(41),y-q(29),x+q(11),y+q(27)),radius=q(12),fill=(9,19,31,203))
        draw.rounded_rectangle((x-tw-q(26),y-q(11),x-tw-q(19),y+q(11)),radius=q(3),fill="#FFBB4C")
        draw.text((x-q(4),y),text,font=scale_font,fill='#EFF5FF',anchor='rm')
    if cue_id<0:
        return layer
    words=cues[cue_id]['text'].rstrip('.,').split()
    phrase=' '.join(words)
    max_width=.882*width
    f=face(q(90))
    if f.getlength(phrase)>max_width:
        f=face(int(q(90)*max_width/f.getlength(phrase)))
    center = q(center)
    y=center - round((f.getbbox('Ag')[1]+f.getbbox('Ag')[3])/2)
    x=round((width-f.getlength(phrase))/2)
    stroke=max(1,q(10.5))
    shadow=Image.new('RGBA',size)
    sd=ImageDraw.Draw(shadow)
    sd.text((x,y+q(8)),phrase,font=f,fill=(0,0,0,225),stroke_width=stroke+q(3),stroke_fill=(0,0,0,195))
    layer.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(q(8))))
    draw.text((x,y),phrase,font=f,fill='white',stroke_width=stroke,stroke_fill='#0A0C10')
    # Paint the highlighted word after the common stroke so touching outlines
    # do not cut into adjacent letters.
    prefix=' '.join(words[:index])
    if prefix:
        prefix+=' '
    draw.text((x+round(f.getlength(prefix)),y),words[index],font=f,fill='#FFEC15')
    return layer


def link_or_copy(src, dst):
    try:
        os.link(src,dst)
    except OSError:
        shutil.copyfile(src,dst)




def plan(episode, renders, overrides=None):
    """[(shot, global_start, [Path per local frame])] validated against episode.json."""
    overrides = overrides or {}
    out, cursor = [], 0
    for shot in episode['shots']:
        start, end = shot['global_frames']
        n = shot['frames']
        if start != cursor or end - start != n:
            raise ValueError(f"{shot['id']}: global_frames {shot['global_frames']} break the timeline at {cursor}")
        if shot['id'] in overrides:
            files = overrides[shot['id']]
        else:
            label = shot['label'][0]
            files = [renders / label / f'{i:04}.png' for i in range(1, n + 1)]
        if len(files) != n:
            raise ValueError(f"{shot['id']}: {len(files)} source frames for {n} shot frames")
        out.append((shot, start, files))
        cursor = end
    return out, cursor


def mux(ffmpeg, plates, track, destination, *, fps, title, typeset=None):
    """Encode zero-based PNG frames with optional transparent caption plates."""
    args = [ffmpeg, '-hide_banner', '-nostdin', '-loglevel', 'error', '-y',
            '-framerate', str(fps), '-i', str(plates / '%04d.png')]
    if typeset is not None:
        args += ['-framerate', str(fps), '-i', str(typeset / '%04d.png')]
    args += ['-i', str(track)]
    transform = 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p'
    if typeset is not None:
        args += ['-filter_complex', '[0:v][1:v]overlay=0:0:format=rgb,' + transform + '[out]',
                 '-map', '[out]', '-map', '2:a']
    else:
        args += ['-map', '0:v', '-map', '1:a', '-vf', transform]
    args += ['-c:v', 'libx264', '-threads', '6', '-preset', 'medium', '-crf', '15', '-pix_fmt', 'yuv420p',
             '-g', str(2 * fps), '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
             '-c:a', 'aac', '-ar', '48000', '-b:a', '256k', '-movflags', '+faststart', '-metadata',
             f'title={title}', str(destination)]
    subprocess.run(args, check=True)
