"""Final edit, local Blender frame numbers are inclusive. Timeline is 30 fps."""
import json
from read import work,out
FPS=30

# Shot, first and last source frames, and cut length. Studio clips default to 1:1.
def model(name,n): return (name,1,n,n)
def clip(k,a,b,n): return (str(k),a,b,n)

cuts=[
 [clip('boat',1,90,66),clip(9,57,85,55),clip('b',79,151,111)],
 [model('layout',102),clip(1,1,53,85),clip(1,54,91,66)],
 [clip(1,92,133,59),clip(1,134,180,58),clip(2,1,32,38),clip(2,33,101,78),clip(2,102,165,78)],
 [clip(3,1,84,85),model('bend',132),clip(3,105,167,67)],
 [clip(3,168,195,38),model('bridge',126),model('access',114)],
 [clip('seep',1,180,215)],
 [clip(4,1,34,78),clip('collector',1,147,207)],
 [clip('floor',1,57,72),clip('valve',58,100,74),model('lines',144)],
 [model('test',210),clip('hammer',1,75,99)],
 [clip(4,35,52,45),clip('chair',1,156,199)],
 [clip(4,53,83,51),clip(4,84,113,54),model('tie',189)],
 [clip(4,114,200,138),model('cover',120),clip(4,201,220,30)],
 [clip(4,221,238,48),clip('days',1,186,166),model('patient',93)],
 [clip(4,239,255,36),clip(6,1,31,76),clip(6,32,83,120)],
 [clip(6,84,113,70),clip(6,114,145,74),clip(6,146,208,123)],
 [clip(7,1,36,62),clip(7,37,96,96),clip(7,97,143,72)],
 [clip(8,1,3,8),clip(8,48,91,121),clip('basket',1,126,137)],
 [clip(8,92,102,26),model('filter',255)],
 [clip(8,149,205,59),clip(9,1,85,103),model('treatment',114)],
 [clip(9,68,85,29),clip('a',1,85,157),clip('seep',63,121,49)],
 [clip('collector',56,147,100),clip('a',86,154,122)],
 [clip('a',155,175,29),clip('b',1,147,166),clip('b',148,285,138)],
 [clip('b',274,1,38),clip('a',175,86,19),clip('floor',1,57,71),clip('valve',58,150,133),clip('valve',151,165,17)],
 [clip('valve',166,270,110),clip('balance',1,156,113),model('comparison',145),clip('wide',1,47,50)],
 [clip('wide',48,150,113),clip('night',1,150,167)]]

# First spoken frame of each phrase. The question and the answer have separate holds.
starts=[
 [6,65,120,174],[4,49,91,182],[47,134,193,245],
 [6,73,132,177,231],[5,59,147,210],[9,60,120,173],
 [8,65,154,226],[6,87,124,169,237],[7,75,128,213],
 [5,49,97,165],[5,90,135,172,235],[9,67,130,194],
 [5,54,137,214],[4,71,141],[6,52,163,222],
 [4,63,109,171],[4,57,129,201],[7,63,126,199],
 [5,125,181],[5,69,128],[6,76,155],[8,91,154,265],
 [5,51,92,143,217],[5,60,144,310],[10,117,174]]
def plan():
    rows=json.loads((work/'read.json').read_text())
    # Cover the hose with the fill cue. Introduce the customer on the splash.
    rows[1][-1],rows[2][0]=rows[2][0],rows[1][-1]
    assert len(rows)==len(cuts)==len(starts)==25
    frame=0
    edit=[]
    for i,(row,clips,times) in enumerate(zip(rows,cuts,starts),1):
        length=sum(c[-1] for c in clips)
        assert len(row)==len(times)
        cues=[]
        for j,(q,t,end) in enumerate(zip(row,times,times[1:]+[length])):
            stop=t+round(q['seconds']*FPS)
            if stop>end-2: print('tight',i,j,stop-end,q['phrase'])
            cues.append(dict(**q,start=t,stop=stop))
        edit.append(dict(scene=i,frame=frame,length=length,clips=clips,cues=cues))
        frame+=length
    return edit

if __name__=='__main__':
    items=plan()
    (work/'final-edit.json').write_text(json.dumps(items,indent=2))
    print('Frames',sum(i['length'] for i in items))
    for i in items:print(i['scene'],round(i['frame']/FPS,2),round(i['length']/FPS,2))
