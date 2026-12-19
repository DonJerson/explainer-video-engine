"""Final spoken phrases. Each separator is a deliberate breath and subtitle break."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
work=root/'work/v2'
out=root/'output/ConcreteBoat-v2'
lines="""A boat floats on water.|This pool weighs tons.|So why does it float...|when you take the water out?
Let's build it from scratch.|Shallow end here.|Deep end over there.|Our first customer brought his own goggles.
Add water to a hole in the yard.|Give it a minute.|Congratulations.|You've built a mud bath.
What about concrete?|It's great at taking a squeeze.|But bend this wall.|The outside stretches...|and cracks.
Steel can carry that pull.|We'll put it across the crack.|But before we close up the floor,|what needs to go underneath?
See that blue drop?|Water can seep in from the soil.|Once the floor covers it,|where can it go?
On this site, we give it a path.|Washed gravel leaves gaps between the stones.|Follow our drop through those gaps,|right to the collector.
That gold fitting lets water into the pool.|Yes, in.|Remember it.|These white pipes have a different job.|They circulate the pool water.
First, check those pipes for leaks.|Cap the ends.|Watch the gauge hold steady.|Find a leak later, and you get to meet the jackhammer.
Now for the steel.|Lay it on the gravel,|and how will concrete get underneath?|These little supports are called chairs.
Tie the crossings so the bars stay put.|One twist here...|and repeat.|Follow that bar around the corner,|right up the wall.
Now we spray the concrete.|That's called shotcrete.|Look behind the bar.|We want solid concrete back there, too.
It looks hard already.|But concrete gains strength as it cures.|Keep it moist, and give it time.|Our customer is still waiting.
The reinforced shell takes the load.|Would you rub your bare feet on that?|A trowel leaves a smooth plaster finish.
Two details at the edge.|Waterline tile makes that dirty stripe easier to scrub.|The stone cap on top?|That's coping.
Fill it up.|Beautiful.|Now add sunshine, a few leaves,|and a week without proper care.
How do we catch that leaf?|The skimmer draws in surface water.|The basket stops the leaf.|Smaller specks keep going.
The pump moves the water.|The filter catches finer dirt.|Watch that speck stick to the folds,|while the water goes through.
Jets send filtered water back.|We still need sanitizer.|The moving water helps spread it around the pool.
Problem solved?|Look at the yard.|Where's all that rain going?
There's our drop again, under the floor.|Imagine the relief path is blocked.|What if the pool were empty?
The water inside was weighing it down.|Take that weight away...|and groundwater can push harder than the shell weighs.|There's your boat.
Rewind.|Same storm.|Remember the gold fitting?|When the pressure below gets high enough,|the relief valve opens.
Groundwater comes in.|That reduces the pressure difference.|Here, the shell stays put.|Always consult a pool professional before draining.
So what kept our concrete boat from floating away?|A little water...|that we let in.""".splitlines()
assert len(lines)==25
if __name__=='__main__':
    from kokoro_onnx import Kokoro
    import soundfile as sf, numpy as np, hashlib
    cache=Path.home()/'.cache/hyperframes/tts'
    engine=Kokoro(str(cache/'models/kokoro-v1.0.onnx'),str(cache/'voices/voices-v1.0.bin'))
    directory=work/'narration'
    directory.mkdir(exist_ok=True,parents=True)
    cues=[]
    for n,line in enumerate(lines,1):
        row=[]
        for i,phrase in enumerate(line.split('|')):
            tag=hashlib.sha1(phrase.encode()).hexdigest()[:9]
            name=f'{n:02}-{i}-{tag}.wav'
            path=directory/name
            if not path.exists():
                a,hz=engine.create(phrase,voice='am_puck',speed=.96,lang='en-us')
                edge=np.flatnonzero(abs(a)>.006)
                a=a[max(0,edge[0]-1600):edge[-1]+2600]
                sf.write(path,a,hz)
            row.append(dict(phrase=phrase,file=name,seconds=sf.info(path).duration))
        cues.append(row)
        print(n,round(sum(q['seconds'] for q in row),2),flush=True)
    (work/'read.json').write_text(json.dumps(cues,indent=2))
