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
for n,a in enumerate(json.load(open('docs/bend.json'))):
 hz,x=wavfile.read('public/bend/'+a['id']+'.wav')
 x=signal.resample_poly(x.astype(float)/32768,sr,hz)
 x=signal.sosfilt(signal.butter(2,72,btype='highpass',fs=sr,output='sos'),x)
 x=np.tanh(.18*x/np.sqrt(np.mean(x*x)))
 at=a['start']+.12
 assert len(x)/sr+.12<=a['duration']
 lay(at,x,.91)
 subs.append(f"{n+1}\n{tc(at)} --> {tc(at+len(x)/sr)}\n"+a['text']+'\n')
Path('output').mkdir(exist_ok=True)
Path('output/Bend.srt').write_text('\n'.join(subs))
# Pump, load, hairline fractures and the two impacts
t=clock(10)
env=np.interp(t,[0,.1,1.32,1.5,5.45,5.65,7.65,7.88,9.63,10],[0,.65,.8,.21,.56,.1,.08,.74,.1,0])
lay(0,(sin(t,89)+.47*sin(t,178)+.25*sin(t,352)+.76*noise(10,290,880))*.024*env,1)
for i,f in enumerate([55,82.406,110,155.56,220,293.66]):
 lay(0,(sin(t,f)+.55*sin(t,f+.41))*np.interp(t,[0,.3,4.2,5.6,7.5,7.64,9.5,10],[0,.68,.65,.47,.95,.03,.33,0]),.027/(1+i*.33),(-1)**i*.36)
def impact(at,amp):
 z=clock(.75)
 lay(at,(noise(.75,45,225)*.49+sin(z,51+50*np.exp(-43*z)))*np.exp(-z*10),amp)
 lay(at,noise(.75,322,3400)*np.exp(-z*37),amp*.55)
impact(1.42,.29);bell(1.42,329,.069)
impact(7.68,.29);impact(8.89,.4);bell(8.89,211,.083)
for i in range(40):
 at=rng.uniform(5.64,7.69)
 z=clock(.16)
 lay(at,(noise(.16,900,6900)+.61*noise(.16,260,660))*np.exp(-z*rng.uniform(50,125)),rng.uniform(.025,.115),rng.uniform(-.4,.4))
for at,f in [(2.33,330),(3.38,440),(5.59,136),(7.68,91)]:
 z=clock(.42);lay(at-.26,noise(.42,111,987)*np.sin(np.pi*z/.42)**4,.04);bell(at,f,.044)
for start in (6.5,8.45,8.89):
 for i in range(41):
  at=start+rng.exponential(.25)
  if at>9.92:continue
  z=clock(.064)
  lay(at,noise(.064,875,4512)*np.exp(-z*117),rng.uniform(.019,.09),rng.uniform(-.86,.86))
  bell(at,rng.uniform(610,1810),.024,d=.066)
mix*=np.minimum(1,(10-t[:,None])*8)
mix=np.tanh(1.4*mix)
mix*=.88/np.max(abs(mix))
wavfile.write('public/bend/mix.wav',sr,(mix*32767).astype(np.int16))
