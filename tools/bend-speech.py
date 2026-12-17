import os,json,wave
from pathlib import Path
import numpy as np
from kokoro_onnx import Kokoro
p=Path(os.environ.get('KOKORO_DIR',Path('work/kokoro')))
k=Kokoro(str(p/'kokoro-v1.0.int8.onnx'),str(p/'voices-v1.0.bin'))
for shot in json.load(open('docs/bend.json')):
 for rate in [0.96,1.,1.05,1.1,1.15]:
  a,sr=k.create(shot['text'],voice='am_puck',speed=rate,lang='en-us')
  i=np.flatnonzero(abs(a)>.009)
  a=a[max(0,i[0]-800):i[-1]+1200]
  if len(a)/sr<shot['duration']-.16:break
 print(shot['id'],rate,len(a)/sr,flush=True)
 with wave.open('public/bend/'+shot['id']+'.wav','wb') as out:
  out.setparams((1,2,sr,0,'NONE','NONE'))
  out.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
