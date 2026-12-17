"""Deterministic sound design • 48 kHz stereo, includes local synthetic dialogue."""
import json,wave
from pathlib import Path
import numpy as np
from scipy import signal
from scipy.io import wavfile
sr=48000
rng=np.random.default_rng(982)
mix=np.zeros((10*sr,2))
def clock(d):return np.arange(round(d*sr))/sr
def lay(t,x,level,pan=0):
 i=int(t*sr)
 v=x[:len(mix)-i]*level
 mix[i:i+len(v)]+=v[:,None]*np.sqrt([1-pan,1+pan])
def noise(d,lo,hi):
 x=signal.sosfilt(signal.butter(3,[lo,hi],btype='bandpass',fs=sr,output='sos'),rng.normal(size=round(d*sr)))
 return x/np.std(x)
def sin(t,f):return np.sin(2*np.pi*t*f)
def bell(at,f,v,p=0,d=.52):
 t=clock(d)
 x=(sin(t,f)+.43*sin(t,f*2.38)+.13*sin(t,f*5.05))*np.exp(-t*6/d)*np.minimum(1,t*500)
 lay(at,x,v,p)
def tc(s):
 ms=round(s*1000)
 return '00:00:%02d,%03d'%(ms//1000,ms%1000)
subs=[]
for n,a in enumerate(json.load(open('docs/master.json'))):
 hz,x=wavfile.read('public/'+a['id']+'.wav')
 x=signal.resample_poly(x.astype(float)/32768,sr,hz)
 x=signal.sosfilt(signal.butter(2,72,btype='highpass',fs=sr,output='sos'),x)
 x=np.tanh(.18*x/np.sqrt(np.mean(x*x)))
 at=a['start']+.12
 assert len(x)/sr+.12<=a['duration']
 lay(at,x,.91)
 subs.append(f"{n+1}\n{tc(at)} --> {tc(at+len(x)/sr)}\n"+a['text']+'\n')
Path('output').mkdir(exist_ok=True)
Path('output/curve.srt').write_text('\n'.join(subs))
# Axle rumble and soft hiss fall away during the slow motion cutaway.
t=clock(10)
gain=np.interp(t,[0,.08,2.1,2.3,4.6,4.81,8.35,8.56,9.55,10],[.2,.86,.87,.58,.52,.19,.18,1.23,1,0])
for pan in [-.7,.7]:
 lay(0,(noise(10,50,134)*.033+noise(10,450,1720)*.005+noise(10,2050,5300)*.0028)*gain,.72,pan)
for at in [0.012,.198,.85,1.03,1.68,1.86,2.51,2.69,3.36,3.54,4.17,4.35,8.51,8.67,9.24,9.40]:
 v=gain[int(at*sr)]
 z=clock(.16)
 lay(at,(noise(.16,100,560)+.36*noise(.16,700,4400))*np.exp(-43*z),.057*v)
 bell(at,193,.076*v,-.3,.13);bell(at,862,.023*v,.37,.24)
for at in [2.2,4.8,7.,8.5]:
 z=clock(.41)
 lay(at-.26,noise(.41,260,1860)*np.sin(np.pi*z/.41)**3,.017)
 z=clock(.54)
 lay(at,sin(z,50+19*np.exp(-14*z))*np.exp(-7*z),.108)
for at,f in [(0,146.83),(2.34,440),(2.51,659.25),(5.2,293.66),(6.37,440),(7.08,587.33),(8.52,293.66),(8.73,440)]:
 bell(at,f,.036,0,.95)
for i,f in enumerate([73.416,110,146.83,220,261.63,329.63]):
 lay(0,(sin(t,f)+sin(t,f+.29))*.5*np.interp(t,[0,.24,4.62,5,6.9,8.6,9.52,10],[0,.75,.43,.18,.49,.96,.52,0]),.045/(1+i*.54),(-1)**i*.43)
mix*=np.minimum(1,(10-t[:,None])*7)
mix=.88*mix/np.max(abs(mix))
wavfile.write('public/mix.wav',sr,(mix*32767).astype(np.int16))
