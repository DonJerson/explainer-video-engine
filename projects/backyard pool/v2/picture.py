"""Composite clean 1080p scene masters from Cycles frames and cue sheets."""
import sys, json, subprocess, math
from functools import lru_cache
from pathlib import Path
from edit import plan,work,out,FPS
from read import root
sys.path.insert(0,str(work/'lib'))
import cv2 as cv
import numpy as np
from PIL import Image,ImageDraw,ImageFont
cv.setNumThreads(3)

fontfile=root.parents[1]/'blender/engine/assets/caption/Montserrat.ttf'
yard={str(i):next((root/'work/episode/renders').glob(f'E{i:02}*')) for i in range(1,12)}
pilot={k:next((root/'work/pilot').glob(f'{i:02}-*')) for i,k in enumerate(['floor','valve','night','wide'])}
# Overhead labels are limited to decisions, scale changes and time jumps.
labels={
 'comparison':('SAME STORM','Two outcomes'),
 'boat':('CONCRETE BOAT','Can a pool float?'),
 'layout':('THE YARD','Set the outline'),
 'bend':('LOAD TEST','Compression'),
 'bridge':('REINFORCEMENT','Bridge the crack'),
 'access':('UNDER THE FLOOR','Last chance for access'),
 'seep':('BELOW GRADE','Groundwater'),
 'collector':('DRAINAGE','Washed gravel'),
 'lines':('TWO WATER PATHS','Circulation pipes'),
 'test':('BEFORE CONCRETE','Leak test'),
 'hammer':('LATE REPAIRS','Plan B'),
 'chair':('STEEL SUPPORTS','Leave a gap'),
 'tie':('REINFORCEMENT','Tie the crossing'),
 'cover':('SHOTCRETE','Behind the bar'),
 'days':('TIME LAPSE','Curing'),
 'patient':('AT THE POOL','Still waiting.'),
 'basket':('SURFACE WATER','Skimmer basket'),
 'filter':('CIRCULATION','Pump   +   filter'),
 'treatment':('WATER CARE','Sanitizer'),
 'balance':('RELIEF VALVE','Levels equalize')}
cream='#fff9e9'
amber='#ffcb43'
ink='#071522'

@lru_cache(None)
def font(size,weight='ExtraBold'):
    f=ImageFont.truetype(str(fontfile),size)
    f.set_variation_by_name(weight)
    return f

def title(d,point,txt,size,color,weight='ExtraBold',limit=962):
    while font(size,weight).getlength(txt)>limit:size-=1
    d.text(point,txt,fill=color,font=font(size,weight),anchor='mm')

@lru_cache(None)
def bg():
    y,x=np.mgrid[0:1920,0:1080].astype(np.float32)
    radius=((x-530)/748)**2+((y-865)/850)**2
    glow=np.exp(-radius*1.64)
    c=np.uint8([5,17,30]+glow[:,:,None]*[17,51,62])
    im=Image.fromarray(c)
    d=ImageDraw.Draw(im,'RGBA')
    for j in range(6,1920,54):
        for i in range(0,1080,54):d.ellipse((i-1,j-1,i+1,j+1),(147,212,241,30))
    return im

def tag(d,y,text):
    f=font(32)
    w=f.getlength(text)/2+29
    d.rounded_rectangle((540-w,y-32,540+w,y+32),radius=28,fill=ink)
    d.text((540,y),text,fill=amber,font=f,anchor='mm')

def decorate(src,k,s,t):
    if k in labels:
        im=bg().copy()
        im.paste(src,(0,403 if k=='chair' else 326),src)
        d=ImageDraw.Draw(im)
        top,head=labels[k]
        if k=='bend' and t>.39:head='Tension below'
        if k=='test' and t>.73:head='Holding steady'
        if k=='collector' and t>.67:head='The collector'
        if k=='collector' and s==21:top,head='BACK UNDER THE FLOOR','The same path'
        if k=='seep' and s==20:top,head='RAINWATER','Into the soil'
        if k=='chair' and t>.63:head='Rebar chairs'
        if k=='tie' and t>.69:head='Up the wall'
        if k=='comparison':
            title(d,(540,171),'Same storm',74,cream,'Black')
            title(d,(540,323),'BLOCKED',47,'#ff8363')
            title(d,(540,936),'WORKING',47,amber)
        elif k=='boat':
            title(d,(540,271),'CONCRETE',118,cream,'Black')
            title(d,(540,401),'BOAT',164,amber,'Black')
        else:
            title(d,(540,218),' '.join(top),32,amber)
            title(d,(540,319),head,79,cream,'Black')
        if k=='layout' and t>.5:
            title(d,(270,1263),'SHALLOW',37,cream)
            title(d,(810,1263),'DEEP',37,amber)
        if k=='filter':
            title(d,(295,1234),'FLOW',38,amber)
            title(d,(795,1234),'CAPTURE',38,amber)
        if k=='lines' and t>.32:
            title(d,(540,1320),'White pipes carry pool water',41,cream)
        if k=='balance' and t>.68:
            title(d,(540,1317),'A valve alone cannot ensure safety',41,amber)
        if k=='cover' and t>.65:
            title(d,(540,1301),'Section through the steel',38,cream)
        if k=='collector' and s==7:
            # A tracking ring makes the blue bead readable at phone size.
            a=np.asarray(src)
            mask=(a[:,:,2]>216)&(a[:,:,1]>148)&(a[:,:,0]<146)&(a[:,:,3]>185)
            count,_,stats,centers=cv.connectedComponentsWithStats(mask.astype(np.uint8))
            if count>1:
                q=1+np.argmax(stats[1:,4])
                if stats[q,4]>160:
                    x,y=centers[q]
                    y+=326
                    r=36+4*math.sin(t*math.pi*7)
                    d.ellipse((x-r,y-r,x+r,y+r),outline=cream,width=3)
        if k=='collector' and s==21 and t>.4:
            d.line((788,844,887,943),fill='#fb6242',width=19)
            d.line((788,943,887,844),fill='#fb6242',width=19)
            title(d,(540,1298),'Blocked relief path',47,amber)
        return im
    im=src.convert('RGB')
    d=ImageDraw.Draw(im)
    if s==1 and k=='b':tag(d,214,'WHAT IF?')
    if k=='valve' or k=='floor':tag(d,213,'VALVE CUTAWAY')
    if s==16 and k=='7' and t>.1 and src.info.get('source_frame',0)>=37:tag(d,227,'ONE WEEK LATER')
    if s==21 and k=='a':tag(d,213,'WHAT IF THE VALVE IS BLOCKED?')
    if s==22 and k=='b' and t<.69:tag(d,213,'BLOCKED RELIEF PATH')
    if s==23 and k in ('a','b'):tag(d,213,'REWIND')
    if s==24 and k=='wide':tag(d,213,'AFTER REFILLING')
    return im

def path(k,n):
    if k=='b' and n>=148:return work/f'rain/lift{n:04}.png'
    if k in ('a','b'):return work/f'rain/{k}{n:04}.png'
    folder=yard.get(k) or pilot.get(k) or work/'studio'/k
    return folder/f'{n:04}.png'

@lru_cache(5)
def load(k,n):
    p=path(k,n)
    a=cv.imread(str(p),cv.IMREAD_UNCHANGED)
    if a is None: raise RuntimeError(p)
    assert a.shape[:2]==((1080,1080) if k in labels else (1920,1080)),(p,a.shape)
    if a.dtype==np.uint16:a=np.uint8(a/257)
    return cv.cvtColor(a,cv.COLOR_BGRA2RGBA if k in labels else cv.COLOR_BGR2RGB)

# Interpolate only between neighboring frames of one camera. Keep the spray,
# lightning and rain at real sampled positions to avoid distorting particles.
no_flow={'6','a','b','4','12','valve','basket','filter','cure','seep','treatment','collector'}
cuts={'3':(37,85),'4':(35,84,114,144,176,201),'b':(80,148),'a':(86,),'1':(54,92,134),'2':(33,102),'6':(84,114,146),'7':(37,97),'8':(4,48,92,103)}
dis=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
@lru_cache(2)
def motion(k,n):
    u,v=[cv.resize(cv.cvtColor(load(k,j),cv.COLOR_RGB2GRAY),(360,640),interpolation=cv.INTER_AREA) for j in (n,n+1)]
    return dis.calc(u,v,None),dis.calc(v,u,None)

@lru_cache(1)
def coords():
    y,x=np.indices((1920,1080),dtype=np.float32)
    return np.dstack((x,y))

def get(k,f,preview):
    n=int(f)
    a=f-n
    if preview or k in labels or k in no_flow or n+1 in cuts.get(k,()) or a<.09 or a>.91:
        im=Image.fromarray(load(k,round(f)))
    else:
        left,right=motion(k,n)
        def warp(j,flow,u):
            field=cv.resize(flow,(1080,1920))
            field*=(-u*3)
            field+=coords()
            return cv.remap(load(k,j),field,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
        im=Image.fromarray(cv.addWeighted(warp(n,left,a),1-a,warp(n+1,right,1-a),a,0))
    im.info['source_frame']=round(f)
    return im

def frame(scene,i,preview=False):
    s=scene['scene']
    start=i
    for k,a,b,count in scene['clips']:
        if i>=count:
            i-=count
            continue
        t=i/(count-1)
        f=a+(b-a)*t
        # Delay the needles and caps to match the spoken check.
        if k=='test':f=float(np.interp(i,[0,62,96,152,209],[1,5,44,149,210]))
        if k=='basket':f=float(np.interp(i,[0,50,87,136],[1,81,96,126]))
        img=decorate(get(k,f,preview),k,s,t)
        if s==25 and scene['length']-start<25:
            img=Image.blend(Image.new('RGB',img.size),img,(scene['length']-start)/25)
        return img
    raise IndexError(i)

def render(row):
    s=row['scene']
    dst=work/f'cuts/{s:02}.mp4'
    dst.parent.mkdir(exist_ok=True)
    tmp=dst.with_suffix('.partial.mp4')
    proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-s','1080x1920','-pix_fmt','rgb24','-r','30','-i','-','-c:v','libx264','-threads','4','-preset','veryfast','-crf','14','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-vf','scale=out_color_matrix=bt709',str(tmp)],stdin=subprocess.PIPE)
    try:
        for i in range(row['length']):proc.stdin.write(frame(row,i).tobytes())
    finally:
        proc.stdin.close()
        status=proc.wait()
    if status:raise RuntimeError(s)
    tmp.replace(dst)
    print('Encoded',s,row['length'],flush=True)

if __name__=='__main__':
    for index in sys.argv[1:]:
        render(plan()[int(index)-1])

