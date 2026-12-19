"""Review actual encoded clips at selected points with the final subtitle layer."""
from edit import plan,work
from pathlib import Path
import sys,subprocess
from PIL import Image
import numpy as np
sys.path.insert(0,str(work/'lib'))
import cv2 as cv
cv.setNumThreads(2)

def sample(start,stop):
    scenes=plan()[start-1:stop]
    w,h=180,320
    grid=Image.new('RGB',(w*5,h*len(scenes)))
    for j,s in enumerate(scenes):
        file=work/f"cuts/{s['scene']:02}.mp4"
        if not file.exists():continue
        v=cv.VideoCapture(str(file))
        stamps=[round(s['length']*x) for x in (.09,.31,.53,.71,.90)]
        samples=[]
        for i in stamps:
            v.set(cv.CAP_PROP_POS_FRAMES,i)
            ok,a=v.read()
            assert ok
            samples.append(cv.resize(a,(540,960),interpolation=cv.INTER_AREA))
        v.release()
        pts='+'.join(f'eq(N\\,{i})*{n+s["frame"]}' for i,n in enumerate(stamps))
        args=['ffmpeg','-loglevel','error','-threads','2','-f','rawvideo','-pix_fmt','bgr24','-r','30','-s','540x960','-i','-','-vf',f'setpts={pts},ass=film.ass:fontsdir=fonts,scale={w}:{h}','-fps_mode','passthrough','-pix_fmt','rgb24','-f','rawvideo','-']
        buf=subprocess.run(args,cwd=work,input=np.stack(samples).tobytes(),stdout=subprocess.PIPE,check=True).stdout
        for i in range(5):
            grid.paste(Image.frombytes('RGB',(w,h),buf[i*w*h*3:(i+1)*w*h*3]),(i*w,j*h))
    grid.save(work/f'check{start}.jpg',quality=90)

if __name__=='__main__':sample(*map(int,sys.argv[1:]))
