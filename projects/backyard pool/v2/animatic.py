"""Motion boards for Concrete Boat. Run voice.py first, then this file."""
from pathlib import Path
import math, random, re, subprocess, wave, json
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from details import draw_detail

root = Path(__file__).resolve().parents[1]
work = root/'work/v2'
out = root/'output/ConcreteBoat-v2'
out.mkdir(parents=True, exist_ok=True)
fps, hz = 12, 22050
navy, cream, gold, blue, teal = '#102635','#fff4dc','#ffbc42','#36dcff','#167ca3'
titles = """Can a pool float?
Mark the shallow end
The mud bath
Where does it crack?
Before we seal the floor
Water from below
A path between stones
Two separate systems
Check before covering
Lift the steel
Around the corner
Behind the bars
Give it time
From rough to smooth
At the waterline
One sunny week later
Catch the leaf
Move it. Filter it.
Back through the jets
Where does rain go?
What if we empty it?
The concrete boat
Same storm. One change.
Water comes in
What kept it down?""".splitlines()


def ramp(x,a=0,b=1):
    u=max(0,min(1,(x-a)/(b-a)))
    return u*u*(3-2*u)


@lru_cache(None)
def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',size)


def mix(a,b,t):
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))


def board(s,t,sec,caption):
    im=Image.new('RGB',(720,1280),navy)
    d=ImageDraw.Draw(im)
    def label(x,y,text,size=26,color=cream,anchor='mm'):
        d.text((x,y),text,font=font(size),fill=color,anchor=anchor)
    def line(points,c,w=5):
        d.line(points,c,w,joint='curve')
    def dot(x,y,r,c):
        d.ellipse((x-r,y-r,x+r,y+r),c)
    def panel(title):
        d.rounded_rectangle((35,680,685,990),28,navy)
        label(360,722,title,27,gold)
    def arrow(x,y,end,c):
        line([(x,y),(x,end)],c,10)
        h=16 if end<y else -16
        d.polygon([(x,end-h),(x-16,end+h),(x+16,end+h)],c)
    def drop(x,y):
        dot(x,y,13,cream)
        dot(x,y,10,blue)
        dot(x-3,y-3,3,'white')
    def stage(n,a=0,b=1):
        return 1 if s>n else 0 if s<n else ramp(t,a,b)
    label(40,58,f'CONCRETE BOAT    /    {s:02}   OF   25',21,gold,'lm')
    label(40,126,titles[s-1],46,cream,'lm')
    line([(40,175),(680,175)],'#38505a',4)
    line([(40,175),(40+640*(s-1+t)/25,175)],gold,4)
    hook=s==1
    storm=1 if hook else stage(20,0,.48)*(1-stage(25,0,.55))
    night=stage(25,.28,.83)
    sky=mix(mix((169,220,223),(76,103,126),storm),(30,49,86),night)
    d.rectangle((0,200,720,370),sky)
    suny=253+int(52*math.sin(t*19)) if s==13 else 253
    if storm<.6: dot(562,suny,30,cream if night>.5 else gold)
    for x in range(0,750,43):
        d.polygon([(x-40,370),(x,310+(x%33)),(x+40,370)],'#42796e')
    d.rectangle((0,370,720,1010),'#885443')
    rng=random.Random(41)
    for i in range(135):
        x,y=rng.randrange(720),rng.randrange(385,1000)
        line([(x,y),(x+8,y+2)],'#a26b51',4)
    line([(0,370),(720,370)],'#72ab62',13)
    if storm:
        for i in range(int(70*storm)):
            x,y=rng.randrange(735),200+(rng.randrange(170)+sec*320)%170
            line([(x,y),(x-5,min(y+17,370))],'#bfe9ff',3)
    ground=430 if hook else 665-235*stage(20,.4,1)+220*stage(25,0,.58)
    if s>=6 or hook:
        d.rectangle((0,ground,720,670),'#36596a')
        line([(0,ground),(720,ground)],blue,3)
    excavate=1 if hook else stage(2,.2,.78)
    pit=[(94,362),(94,362+160*excavate),(425,362+278*excavate),(620,362+278*excavate),(620,362)]
    if excavate:
        d.polygon(pit,mix(sky,(195,202,190),.58))
    if s==5 and t>.36:
        offset=112*(1-ramp(t,.38,.61)+ramp(t,.85,1))
        line([(105,500-offset),(433,614-offset),(606,614-offset)],cream,21)
        line([(706,611),(700-80*ramp(t,.58,.78),611)],gold,16)
    if s==2 and .13<t<.72:
        label(154,260,'Steps',26,navy)
        label(455,260,'Deep end',26,navy)
    if s==2 and t<.24:
        line([(0,370),(720,370)],'#72ab62',13)
    if s==2:
        for x in (94,620):
            line([(x,332),(x,390)],gold,8)
        line([(94,349),(94+526*ramp(t,0,.2),349)],cream,3)
        x=104+500*excavate
        if t<.8:
            line([(x-65,213),(x,296),(x,363+130*excavate)],navy,14)
            d.pieslice((x-46,321+130*excavate,x+46,405+130*excavate),0,155,gold)
        d.polygon([(615,362),(676,362-63*excavate),(744,362)],'#ab6f4e')
    if s==3:
        wet=ramp(t,0,.47)*(1-ramp(t,.84,1))
        if t<.55: line([(720,258),(555,258),(555,634)],blue,9)
        y=640-235*wet
        d.polygon([(max(94,425-(640-y)*2.8),y),(620,y),(620,640),(425,640)],'#aa784a')
        if y<522: d.polygon([(94,y),(425,640),(94,522)],'#aa784a')
    lift=35*ramp(t,.64,.86) if hook else 72*(stage(22,.62,.84)-stage(23,0,.14))
    water=0 if hook else stage(16,0,.35)-stage(22,.08,.56)+.76*stage(24,.02,.68)+.24*stage(25,0,.32)
    # Reset the interior level before replaying the same loss of ballast.
    if s==23:
        water=ramp(t,.02,.17)-ramp(t,.26,.74)
    floor=[(108,365),(108,495),(430,608),(603,608),(603,365)]
    track=[(x,y-lift) for x,y in floor]
    gravel=1 if hook else stage(7,.06,.54)
    if s>=7 or hook:
        for x in range(107,610,16):
            if x<601-497*gravel: continue
            y=min(625,510+(x-99)*.355)
            for j in range(2): dot(x+j*4,y+j*10,8,rng.choice(['#978f7d','#beb6a1','#666767']))
        d.rounded_rectangle((500,618,558,640),7,navy)
        for x in range(508,558,10): line([(x,623),(x,635)],cream,3)
    if s>=8 or hook:
        if hook or s>8 or t>.54:
            line([(603,403-lift),(655,403-lift),(655,336)],'#db7661',11)
            d.rounded_rectangle((630,282,703,350),12,navy)
            dot(666,316,23,teal)
            a=sec*5 if s>=18 else 0
            line([(666+20*math.cos(a),316+20*math.sin(a)),(666-20*math.cos(a),316-20*math.sin(a))],cream,6)
    if s==10 or s==11:
        for x in range(136,596,62):
            y=min(622,505+(x-108)*.35)
            if s==11 or t>.18:
                line([(x-9,y),(x,y-18),(x+9,y)],gold,5)
        y=110*(1-stage(10,.43,.74))
        line([(108,487-y),(430,600-y),(603,600-y),(603,600-y-232*stage(11,.48,.86))],navy,8)
    if s>=12 or hook:
        if s==12:
            front=108+495*ramp(t,.07,.86)
            pour=[track[0],track[1],(min(front,430),495+min(322,front-108)*113/322)]
            if front>=430: pour.append((front,608))
            if front>=603: pour.append((603,608-243*ramp(t,.86,.96)))
            line(pour,'#b6bab2',28)
        else:
            line(track,'#b6bab2',28)
        line(track,navy,5)
        if s==12:
            x=105+490*ramp(t,.07,.86)
            line([(x,224),(x,381)],navy,17)
            for j in range(36): dot(x+rng.randrange(-16,16),390+(j*21+sec*430)%min(199,100+(x-108)*.35),4,'#80827b')
        if s>=14 or hook:
            line([(116,365-lift),(116,487-lift),(432,599-lift),(595,599-lift),(595,365-lift)],cream,7)
        if s>=15 or hook:
            for x in (110,601):
                line([(x,370-lift),(x,407-lift)],teal,17)
                line([(x-25,361-lift),(x+25,361-lift)],cream,13)
    surface=595-206*water-lift
    if water>0:
        left=max(120,432-(595-surface-lift)*2.82)
        pts=[(left,surface),(591,surface),(591,595-lift),(432,595-lift)]
        if left==120: pts.append((120,484-lift))
        dirty=stage(16,.56,.87)*(1-stage(19,.18,.9))
        d.polygon(pts,mix((30,159,195),(106,151,74),dirty))
        line(pts[:2],blue,4)
    if s>=13 or hook:
        for j in range(3):
            y=413+32*j-lift
            d.rectangle((119,y,148+33*j,487-lift),'#b2bec1')
            line([(119,y),(148+33*j,y)],cream,5)
    if s>=8 or hook:
        line([(529,630-lift),(529,593-lift)],gold,13)
        line([(512,591-lift),(546,591-lift)],gold,9)
    if s==8 and t>.54:
        label(422,272,'Circulation ?',26,navy)
    if s in (6,7,8,20,21,23,24):
        x,y={6:(260+97*t,455+138*t),7:(357+172*ramp(t,.45,.91),593+34*ramp(t,.45,.91)),8:(529,627),20:(286,240+323*ramp(t,.37,1)),21:(286+243*ramp(t,0,.65),563+64*ramp(t,0,.65)),23:(529,627),24:(529,627-145*ramp(t,0,.5))}[s]
        drop(x,y)
    if s==22:
        for x in (230,370,475): arrow(x,652,min(608,475+(x-110)*.33)-lift-28,blue)
        if water>.12: arrow(405,342,342+123*water,gold)
    if hook or s>=2 and (s!=2 or t>.67):
        x=485 if hook else 48+437*stage(16,.11,.39)
        y=568-lift if hook else 349 if s<16 else surface-14
        if s==16: y=349+(surface-363)*ramp(t,.11,.39)-67*math.sin(math.pi*ramp(t,.11,.39))
        if s==3:
            x+=125*wet
            y+=42*wet
        if s in (22,23,24): y=min(y,568-lift)
        y+=3*math.sin(sec*4)
        d.ellipse((x-36,y-14,x+27,y+16),gold)
        dot(x+13,y-22,20,gold)
        line([(x+28,y-17),(x+45,y-17)],'#ff7034',10)
        dot(x+19,y-25,10,navy)
        dot(x+19,y-25,6,cream)
        dot(x+21,y-24,3,navy)
        if s==13: d.polygon([(x+4,y-10),(x+34,y-10),(x+22,y+63*t)],cream)
        if s==3 and .47<t<.86: dot(x+5,y-16,12,'#885443')
        if s in (16,17) and (s==17 or t>.5):
            u=stage(17,.05,.72)
            lx,ly=x+12+78*u,y-45-100*(1-stage(16,.5,.79))+71*u
            d.ellipse((lx-19,ly-7,lx+19,ly+7),'#ce642f')
    if s==24 and t>.66:
        panel('Same storm  /  two outcomes')
        for x,dy,name in [(80,44,'Blocked'),(385,0,'Working')]:
            d.rectangle((x,827,x+245,912),teal)
            line([(x+20,807-dy),(x+20,900-dy),(x+225,900-dy),(x+225,807-dy)],cream,11)
            if dy: arrow(x+122,922,884,blue)
            else:
                d.rectangle((x+26,827,x+219,894),blue)
                dot(x+122,899,9,gold)
            label(x+122,952,name,26)
    draw_detail(im,s,t)
    if s in (6,7,8,20,21,23,24) and not (s==24 and t>.66):
        panel({6:'Seepage',7:'Washed gravel',8:'Relief fitting',20:'Below the lawn',21:'Blocked path  /  simulation',23:'Pressure lifts the valve',24:'Pressure difference falls'}[s])
        if s==6 or s==20:
            for j in range(4):
                line([(76,795+42*j),(644,795+42*j)],'#85553d',34)
            for j in range(7):
                drop(100+j*86,774+(sec*52+j*27)%171)
        else:
            for j in range(2):
                for i in range(9):
                    dot(94+i*64,841+j*94,29,'#758086')
            u=ramp(t,.33,.92) if s==7 else ramp(t,.16,.7) if s==21 else 1
            line([(90,888),(508,888)],teal,18)
            if s!=7:
                line([(505,887),(505,793)],gold,54)
                line([(505,887),(505,793)],teal,30)
                gap=40*(stage(23,.71,.86)-stage(24,.48,.64))
                line([(468,790-gap),(542,790-gap)],gold,14)
                if s==21:
                    for sign in (-1,1): line([(474,796+sign*30),(536,796-sign*30)],'#ff604a',12)
                if gap>4:
                    for j in range(5): dot(505+(j-2)*gap*.72,790-gap/2,5,blue)
            drop(90+415*u,888-(0 if s==7 else 75*u))
    elif s==22:
        panel('Hypothetical failure')
        label(360,806,'Water inside',28,gold)
        line([(120,840),(121+470*water,840)],gold,17)
        label(360,900,'Groundwater pushing up',28,blue)
        line([(120,934),(520,934)],blue,17)
        label(360,972,'Illustrative forces only',18)
    elif s==25:
        panel('A safeguard for this design')
        label(360,813,'A valve alone cannot make',31)
        label(360,855,'draining safe.',31)
        label(360,932,'Consult a pool professional first.',26,blue)
    elif s in (1,2,3,13,14,15,16):
        panel({1:'A thought experiment',2:'Layout',3:'Bare soil',13:'Curing  /  time lapse',14:'Interior finish',15:'Finish tour',16:'Time lapse'}[s])
        if s in (1,2,3,16):
            label(360,848,{1:'Empty pool. Wet ground.',2:'Shallow    →    Deep',3:'Mud bath for one',16:'Sunlight + debris'}[s],36)
            if s==1: arrow(360,955,908,blue)
        else:
            d.rectangle((112,831,606,937),'#91999b')
            for j in range(85): dot(rng.randrange(116,600),rng.randrange(835,932),3,'#636669')
            if s==13:
                for j in range(8): drop(146+60*j,762+(sec*72+j*17)%66)
            elif s==14:
                x=113+490*ramp(t,.35,.88)
                line([(112,824),(x,824)],cream,25)
                line([(x-50,810),(x+40,810)],gold,9)
            else:
                for j in range(8):
                    d.rectangle((113+62*j,818,171+62*j,884),teal)
                line([(110,866),(605,866)],blue,6)
                if t>.48: line([(85,798),(635,798)],cream,29)
                label(360,955,'Coping' if t>.48 else 'Tile',24)
    lines=[]
    for word in caption.split():
        if not lines or d.textlength(lines[-1]+' '+word,font=font(35))>640:
            lines.append(word)
        else: lines[-1]+=' '+word
    assert len(lines)<=5, lines
    for j,ln in enumerate(lines): label(360,1144+45*(j-(len(lines)-1)/2),ln,35)
    return im


def timeline():
    rows=re.findall(r'^\| (\d+):(\d+).(\d+):(\d+) \| ([^|]+) \|',(root/'docs/concrete-boat-v2.md').read_text(encoding='utf8'),re.M)
    assert len(rows)==25
    frames=0
    audio=[]
    cues=[]
    for s,(m,a,n,b,words) in enumerate(rows,1):
        with wave.open(str(work/f'voice/{s:02}.wav')) as f:
            assert (f.getframerate(),f.getnchannels(),f.getsampwidth())==(hz,1,2)
            v=np.frombuffer(f.readframes(f.getnframes()),dtype='<i2')
        slot=60*(int(n)-int(m))+int(b)-int(a)
        length=max(slot*fps,math.ceil((len(v)/hz+1.55)*fps))
        first=frames*hz//fps
        frames+=length
        track=np.zeros(frames*hz//fps-first)
        start=int(.38*hz)
        track[start:start+len(v)]=v.astype(float)*23500/max(abs(v.astype(float)))
        if s in (22,23,25):
            x=np.arange(int(hz*.23))/hz
            y=np.sin(2*np.pi*(850*x+450*x*x))*np.sin(np.pi*x/.23)**2*4200
            if s==23: y=np.random.default_rng(8).normal(size=len(x))*5500*np.exp(-85*x)
            k=int(len(track)*.78) if s==23 else len(track)-hz
            track[k:k+len(x)]+=y
        audio.append(track)
        cues.append(dict(scene=s,first=frames-length,frames=length,voice_seconds=round(len(v)/hz,3),text=words))
    (work/'timeline.json').write_text(json.dumps(cues,indent=2))
    with wave.open(str(work/'mix.wav'),'wb') as f:
        f.setparams((1,2,hz,0,'NONE',''))
        f.writeframes(np.concatenate(audio).astype('<i2').tobytes())
    return cues


def render(sheet=False):
    cues=timeline()
    if sheet: grid=Image.new('RGB',(5*180,5*320))
    else:
        proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r',str(fps),'-i','-','-i',str(work/'mix.wav'),'-c:v','libx264','-preset','veryfast','-crf','18','-pix_fmt','yuv420p','-c:a','aac','-movflags','+faststart',str(out/'Concrete-Boat-v2-animatic.mp4')],stdin=subprocess.PIPE)
    for cue in cues:
        s,count=cue['scene'],cue['frames']
        for i in ([int(.69*count)] if sheet else range(count)):
            im=board(s,i/(count-1),(cue['first']+i)/fps,cue['text'])
            if sheet: grid.paste(im.resize((180,320)),(((s-1)%5)*180,((s-1)//5)*320))
            else: proc.stdin.write(im.tobytes())
    if sheet: grid.save(work/'boards.jpg',quality=92)
    else:
        proc.stdin.close()
        if proc.wait(): raise RuntimeError('Encoding failed')


if __name__=='__main__':
    import sys
    render('--sheet' in sys.argv)
