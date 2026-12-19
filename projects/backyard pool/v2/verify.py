"""Verify both deliverables, audio, cue order and moving image coverage."""
from edit import plan,work,out,FPS
import sys,subprocess,json,re
import numpy as np
sys.path.insert(0,str(work/'lib'))
import cv2 as cv
cv.setNumThreads(2)

def main():
    rows=plan()
    target=sum(s['length'] for s in rows)
    cues=sum(len(s['cues']) for s in rows)
    srt=(out/'Concrete-Boat-V2.srt').read_text(encoding='utf8')
    assert srt.count('-->')==cues
    expected=[q['phrase'] for s in rows for q in s['cues']]
    assert [b.splitlines()[2] for b in srt.strip().split('\n\n')]==expected
    last=0
    for s in rows:
        for q in s['cues']:
            assert last<=s['frame']+q['start']<s['frame']+q['stop']<=s['frame']+s['length']
            last=s['frame']+q['stop']
    report=dict(frames=target,seconds=target/FPS,subtitles=cues,files={})
    for suffix in ('-clean',''):
        path=out/f'Concrete-Boat-V2{suffix}.mp4'
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
        video,audio=probe['streams']
        assert (video['width'],video['height'],video['r_frame_rate'],int(video['nb_frames']))==(1080,1920,'30/1',target)
        assert audio['codec_name']=='aac' and audio['channels']==2
        assert max(abs(float(stream['duration'])-target/FPS) for stream in (video,audio))<.04
        # Decode video and sound to EOF, collect per-frame brightness and adjacent changes.
        proc=subprocess.Popen(['ffmpeg','-loglevel','error','-xerror','-threads','4','-i',str(path),'-map','0:v','-vf','scale=108:192:flags=area,format=gray','-fps_mode','passthrough','-f','rawvideo','-','-map','0:a','-f','null','-'],stdout=subprocess.PIPE)
        last=None
        flat=[]
        freeze=[]
        run=0
        for n in range(target):
            data=proc.stdout.read(108*192)
            assert len(data)==108*192,(n,len(data))
            cur=np.frombuffer(data,dtype=np.uint8).reshape(192,108)
            if cur.std()<3 and n<target-25:flat.append(n)
            if last is not None and cv.absdiff(cur,last).mean()<.07:
                run+=1
                if run==15:freeze.append(n-14)
            else:run=0
            last=cur
        assert not proc.stdout.read(1)
        assert proc.wait()==0
        assert not flat,flat[:5]
        entry=dict(bytes=path.stat().st_size,video=video['codec_name'],audio=audio['codec_name'],audio_seconds=audio['duration'],possible_holds=freeze,flat=flat)
        report['files'][path.name]=entry
        print(path.name,entry,flush=True)
    (work/'verification.json').write_text(json.dumps(report,indent=2))

if __name__=='__main__':main()
