"""Subtitle styling and lossless scene assembly with a common final soundtrack."""
import json,subprocess,sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import ImageFont
from edit import work,out,plan, FPS
from read import root

def run(*args):
    subprocess.run(['ffmpeg','-y','-loglevel','error',*map(str,args)],cwd=work,check=True)

def stamp(frame):
    cs=round(frame*100/FPS)
    return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'

def captions():
    fonts=work/'fonts'
    fonts.mkdir(exist_ok=True)
    p=fonts/'PoolHeavy.ttf'
    ft=TTFont(root.parents[1]/'blender/engine/assets/caption/Montserrat.ttf')
    instantiateVariableFont(ft,{'wght':870},inplace=True)
    for item in ft['name'].names:
        if item.nameID in [1,4,6,16]: item.string='PoolHeavy'.encode(item.getEncoding())
        if item.nameID in [2,17]:item.string='Regular'.encode(item.getEncoding())
    ft.save(p)
    f=ImageFont.truetype(str(p),66)
    keys=set('float floats mud boat steel concrete water stretches cracks gravel gaps collector fitting pipes valve leaks gauge jackhammer chairs crossings corner shotcrete cures moist plaster tile coping leaf skimmer pump filter sanitizer groundwater pressure relief draining goggles blocked empty weighs weight professional'.split())
    header="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2
YCbCr Matrix: TV.709
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,PoolHeavy,80,&H00FFFFFF,&H000000FF,&H00110B06,&H900D0803,0,0,0,0,100,100,0,0,1,5,3,5,48,48,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    script=[header]
    for shot in plan():
        for q in shot['cues']:
            words=q['phrase'].split()
            # Balance two lines by measured width. Preserve the complete phrase.
            def length(text):return f.getlength(' '.join(text))
            split=None
            if length(words)>925:
                split=min(range(1,len(words)),key=lambda i:max(length(words[:i]),length(words[i:])))
            parts=[words] if not split else [words[:split],words[split:]]
            size=min(80,round(80*935/max(length(row) for row in parts)))
            def word(w):
                if w.strip(".,?!").lower() in keys:return r'{\1c&H41D4FF&}'+w+r'{\1c&HFFFFFF&}'
                return w
            text=r'\N'.join(' '.join(map(word,row)) for row in parts)
            pre=r'{\an5\pos(540,1500)\fad(35,58)\fs'+str(size)+'}'
            start,end=[stamp(shot['frame']+q[k]) for k in ('start','stop')]
            script.append(f'Dialogue: 0,{start},{end},Main,,0,0,0,,{pre}{text}\n')
    (work/'film.ass').write_text(''.join(script),encoding='utf8')

def join():
    track=out/'Concrete-Boat-V2-clean.mp4'
    manifest=[]
    for s in plan():
        p=work/f"cuts/{s['scene']:02}.mp4"
        frames=int(subprocess.check_output(['ffprobe','-loglevel','error','-select_streams','v','-show_entries','stream=nb_frames','-of','csv=p=0',str(p)]))
        assert frames==s['length'],p
        manifest.append(f"file 'cuts/{p.name}'\nduration {frames/30:.9f}\n")
    (work/'cuts.txt').write_text(''.join(manifest))
    run('-f','concat','-safe','0','-i','cuts.txt','-i','final.wav','-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','224k','-metadata','title=Concrete Boat | Backyard Pool','-movflags','+faststart',track)
    run('-i',track,'-vf','ass=film.ass:fontsdir=fonts','-c:v','libx264','-preset','veryfast','-threads',7,'-crf',16,'-c:a','copy','-movflags','+faststart',out/'Concrete-Boat-V2.mp4')

if __name__=='__main__':
    captions()
    if '--subs-only' not in sys.argv:join()
