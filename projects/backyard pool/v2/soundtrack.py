"""Original underscore, location sound, sync cues and phrase-accurate subtitles."""
from edit import plan,work,out,FPS
import math,subprocess
from pathlib import Path
import numpy as np
import soundfile as sf
from math import pi,tau

edit=plan()
sr=24000
duration=sum(i['length'] for i in edit)/FPS
N=round(sr*duration)
rng=np.random.default_rng(739)
mix=np.zeros((N,2),np.float32)
speech=np.zeros(N,np.float32)
out.mkdir(parents=True,exist_ok=True)

def put(t,x,pan=0):
    n=round(t*sr)
    if n>=N:return
    if n<0:x=x[-n:]; n=0
    x=x[:N-n]
    mix[n:n+len(x),0]+=x*math.sqrt(1-pan)
    mix[n:n+len(x),1]+=x*math.sqrt(1+pan)

def clock(d):
    return np.arange(round(sr*d))/sr

def envelope(t,attack,release):
    return np.minimum(1,t/attack)*np.minimum(1,(t[-1]-t)/release)

def tone(start,f,d,volume,pan=0,ratio=1,decay=3,attack=.009,rich=.12):
    t=clock(d)
    phase=tau*f*(t+(ratio-1)*t*t/(2*d))
    y=np.sin(phase)+rich*np.sin(phase*2.004)+rich*.35*np.sin(phase*3.002)
    put(start,volume*y*envelope(t,attack,.06)*np.exp(-decay*t/d),pan)

def noise(start,d,volume,band=12,decay=2,pan=0,attack=.008):
    t=clock(d)
    raw=rng.normal(size=len(t)+band)
    smooth=np.cumsum(raw)
    wave=(smooth[band:]-smooth[:-band])/math.sqrt(band)
    put(start,volume*wave*np.exp(-decay*t/d)*envelope(t,attack,.07),pan)

def impact(start,hz=130,v=.11,pan=0):
    tone(start,hz,.26,v,pan,.55,6,.002,.38)
    noise(start,.135,v*.56,5,7,pan,.001)
    tone(start+.013,hz*3.74,.127,v*.41,pan,1,4,.001)

def splash(start,d,gain=1):
    noise(start,d,.028*gain,18,1.8)
    for i in range(int(d*16)):
        t=rng.random()
        tone(start+d*t,rng.uniform(240,890),rng.uniform(.04,.15),gain*.027*(1-t*.5),rng.uniform(-.55,.55),1.72,1.6,.006)

def squeak(start,v=.087):
    for shift in (0,.27):
        tone(start+shift,680,.1,v,.15,1.77,.24,.015,.57)
        tone(start+shift+.087,1170,.125,v*.82,.15,.63,1.3,.008,.51)

def time(n,f=0):
    return (edit[n-1]['frame']+f)/FPS

def stamp(f):
    ms=round(f*1000/FPS)
    return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02},{ms%1000:03}'

def score():
    # Four soft mallets over a changing bass pedal, dropping out at the heave.
    chords=[(50,57,62,66,69),(47,54,62,66,69),(43,50,59,62,69),(45,52,61,64,71)]
    for bar,start in enumerate(np.arange(.04,duration,3.)):
        if time(20)<start<time(24,75):continue
        chord=chords[bar%4] if start<time(25) else chords[0]
        for step,degree in [(0,0),(.75,2),(1.125,4),(1.875,3),(2.625,1)]:
            if (bar+degree)%7==2:continue
            freq=440*2**((chord[degree]-69)/12)
            tone(start+step,freq,1.58,.025 if degree==0 else .012,(degree-2)*.23,1,3.3,.016,.36)
            tone(start+step,freq*2.01,.38,.004,(2-degree)*.16,1,6,.005)
        for degree in [1,2]:
            tone(start,chord_freq(chord[degree]),3.5,.005,.52 if degree==1 else -.52,1.001,.53,.54,.19)
    for j,m in enumerate((50,57,62,66,69,74)):
        tone(duration-2.49+.094*j,chord_freq(m),2.43-.09*j,.021,(j-3)*.16,1,2.7,.012,.18)

def chord_freq(m):
    return 440*2**((m-69)/12)

def foley():
    splash(.17,1.84,.47)
    noise(time(1,126),3.5,.017,190,1)
    impact(time(1,225),79)
    for j in range(4):impact(time(2,15+8*j),130+j*23,.06,-.3+.2*j)
    for j in range(5):
        moment=time(2,104+16*j)
        noise(moment,.42,.034,62,1.9)
        tone(moment,74,.48,.045,0,1.4,1)
    splash(time(2,218),3.62,.8)
    splash(time(3,73),.83,1.45)
    noise(time(3,178),1.62,.047,57,1.9)
    splash(time(3,206),1.01,1.1)
    for j in range(12):impact(time(4,15+4*j),105+rng.random()*51,.031)
    impact(time(4,106),151)
    for j in range(6):impact(time(4,208+j*3),205+rng.random()*251,.068)
    for f in [109,129]:impact(time(5,f),568,.077)
    for f in [215,236]:impact(time(5,f),167,.122,.45)
    for n,f in [(6,124),(7,273),(20,229),(21,86)]:
        tone(time(n,f),380,.24,.092,.12,2.37,2.6,.004)
    for j in range(94):
        impact(time(7,rng.uniform(3,76)),rng.uniform(176,850),.014,rng.uniform(-.63,.63))
    for f in [172,199,230,261]:impact(time(8,f),263,.058)
    for f in [93,97]:impact(time(9,f),118,.1)
    for j in range(12):impact(time(9,235+j*3),96,.053,.25)
    for n,f in [(10,116),(10,208),(11,91),(11,223),(11,275)]:
        impact(time(n,f),488,.092)
        tone(time(n,f),1235,.52,.031,-.19)
    noise(time(12,4),4.4,.017,6,.1,attack=.13)
    splash(time(13,76),3.87,.59)
    for j in range(3):tone(time(13,220+8*j),311*1.2**j,.42,.04)
    for j in range(4):noise(time(14,41+44*j),.92,.014,16,.76,attack=.18)
    for j in range(17):impact(time(15,8+13*j),rng.uniform(380,620),.031)
    splash(time(16,3),2.2,.86)
    splash(time(17,52),1.22)
    splash(time(17,182),1.31,.55)
    tone(time(18),83,8,.021,0,1.05,.34,.31,.21)
    splash(time(19,32),3.72,.87)
    # Two decorrelated rain beds. Thunder and mud stay below the narration.
    for chan in (-.68,.68):
        for j in range(7):
            noise(time(20,32)+5.21*j,6.23,.0053,3,.17,chan,.69)
            noise(time(20,32)+5.21*j,6.23,.008,65,.12,chan,.78)
    for f in (time(20,33),time(21,116),time(22,173)):
        noise(f,3.25,.058,312,3.25,attack=.055)
        tone(f,57,2.3,.06,.1,.46,3,.05)
    for f in (169,176,183,188):impact(time(22,f),173,.08)
    impact(time(22,195),64,.235)
    noise(time(22,195),1.55,.069,94,3.7)
    squeak(time(22,251))
    tone(time(23),770,1.8,.041,0,.115,1,.09,.26)
    # Cut 23's valve opens on local Blender frame 151.
    click=time(23,261)
    impact(click,701,.15)
    impact(click+.056,390,.094)
    splash(click+.08,2.58,.8)
    splash(time(24,156),2.5,.57)
    splash(time(25,121),3.15,.31)
    squeak(time(25,226),.047)

def main():
    score()
    foley()
    srt=[]
    # The synthetic reader occasionally releases a spurious sibilant at a pause.
    # Fade those individual tails into the existing gap without moving later cues.
    tail_ms={(3,1):224,(10,2):174,(11,4):232,(16,0):194,
             (20,1):224,(22,1):215,(25,1):247,(25,2):244}
    for scene in edit:
        for j,q in enumerate(scene['cues']):
            x,rate=sf.read(work/'narration'/q['file'])
            assert rate==sr
            trim=tail_ms.get((scene['scene'],j),0)
            if trim:x=x[:-round(sr*trim/1000)]
            start=scene['frame']+q['start']
            end=scene['frame']+q['stop']
            x=x*(.128/np.mean(x*x)**.5)*envelope(clock(len(x)/sr),.003,.015)
            offset=round(start*sr/FPS)
            assert not speech[offset:offset+len(x)].any()
            speech[offset:offset+len(x)]=x
            srt.append(f"{len(srt)+1}\n{stamp(start)} --> {stamp(end)}\n{q['phrase']}\n\n")
    (out/'Concrete-Boat-V2.srt').write_text(''.join(srt),encoding='utf8')
    mix[:]+=speech[:,None]
    mix[-sr:]*=np.linspace(1,0,sr)[:,None]
    sf.write(work/'score.wav',np.tanh(mix*.99),sr,subtype='PCM_24')
    subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(work/'score.wav'),'-af','loudnorm=I=-16:LRA=9:TP=-1.7','-ar','48000','-c:a','pcm_s24le',str(work/'final.wav')],check=True)

if __name__=='__main__':main()
