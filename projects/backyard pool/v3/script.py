"""Concrete Boat V3 narration and scene plan. docs/concrete-boat-v3.md is the readable copy.

Each scene is a run of spoken segments. " / " marks a caption break (not spoken; punctuation also breaks). A beat (silent hold) follows every segment except the last.
`hold` adds seconds after the last word so a time-lapse or result can land.
`shot` names the picture source: an existing V1 render, or a new Blender shot in v3/shots.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work/v3"
OUT = ROOT / "output/ConcreteBoat-v3"
FPS = 30
VOICE, SPEED = "am_puck", 0.92
LEAD, BEAT, TAIL = 0.35, 0.8, 1.0      # seconds before the first word, per beat, after the last word

SCENES = [
 # Act 1 · Holding back the dirt
 dict(id="hook",     segs=["If you dig / a backyard hole / and drop in / a garden hose, / you already have / a swimming pool."], hold=0.6, shot="v1:E01"),
 dict(id="mud",      segs=["For about ten seconds.", "Wet dirt gets heavy / and caves in."], hold=0.6, shot="v1:E02"),
 dict(id="tarp",     segs=["So you line it / with a tarp.", "Rocks poke through, / and the mud / slides in anyway."], hold=1.0, shot="new:tarp"),
 dict(id="wood",     segs=["Fine. / Wooden walls. / Great, for one summer.", "Then wet wood rots."], hold=2.0, shot="new:wood"),
 dict(id="crack",    segs=["So you pour concrete. / Rock solid, / until the ground shifts, / bends the wall, / and it snaps."], hold=1.0, shot="new:crack"),
 # Act 2 · Building the shell
 dict(id="gravel",   segs=["Start over. / Gravel first, / then the pipes, / before any concrete.", "And that gold thing? Hold that thought."], hold=0.8, shot="new:gravel"),
 dict(id="bars",     segs=["Steel handles stretching. / So you lay bars / on the dirt / and pour.", "But concrete can't get underneath."], hold=0.8, shot="new:bars"),
 dict(id="rust",     segs=["Water finds / the bare steel. / It rusts, swells, / and pops / the concrete off."], hold=2.0, shot="new:rust"),
 dict(id="cage",     segs=["So you lift the bars / on chairs, / tie a cage, / and blast concrete / right through it."], hold=2.0, shot="new:cage"),
 dict(id="bake",     segs=["Let it bake / in the sun?", "It cracks / like a cookie. / Concrete doesn't dry, / it cures."], hold=0.8, shot="new:bake"),
 dict(id="cure",     segs=["So you keep it wet / for a week, / and it gets stronger / every day."], hold=2.0, shot="new:cure"),
 # Act 3 · Holding water
 dict(id="sponge",   segs=["Strong enough. / But bare concrete / is a sponge, / and your water / leaks away."], hold=1.5, shot="v1:E05"),
 dict(id="paint",    segs=["Paint it?", "Water sneaks behind it, / and it peels / right off."], hold=1.5, shot="new:paint"),
 dict(id="plaster",  segs=["So you trowel on / waterproof plaster, / ring the waterline / with glossy tile, / and cap the rim / with stone coping."], hold=0.8, shot="v1:E06"),
 # Act 4 · Keeping it clean
 dict(id="soup",     segs=["Now it holds water. / One hot week later, / it's soup."], hold=1.5, shot="v1:E07"),
 dict(id="chlorine", segs=["Dump in chlorine? / It clears / for two days. / Then the still corners / go green again."], hold=1.5, shot="new:chlorine"),
 dict(id="circulate",segs=["A real pool / never sits still. / Skimmers grab leaves, / floor drains pull, / a pump pushes it / through a filter, / and jets spin it back, / carrying chlorine / into every corner."], hold=1.5, shot="v1:E08+E09"),
 # Act 5 · The concrete boat
 dict(id="storm",    segs=["Everything works.", "Until heavy rain / soaks the yard, / and you drain it / for repairs."], hold=1.0, shot="new:storm"),
 dict(id="boat",     segs=["An empty shell / is a giant / concrete boat. / Groundwater pushes up / harder than it weighs"], hold=0.3, shot="new:boat"),
 dict(id="pop",      segs=["and pops the pool / right out of its hole."], hold=1.6, lead=1.2, shot="new:pop"),
 dict(id="rewind",   segs=["Rewind."], hold=0.8, shot="new:rewind"),
 dict(id="valve",    segs=["Remember / that gold thing? / It's a / hydrostatic valve.", "When groundwater / pushes hard, / it clicks open."], hold=1.0, beat=.4, shot="new:valve"),
 dict(id="save",     segs=["Groundwater flows in / instead of lifting it. / That weight / holds the shell down."], hold=2.0, shot="new:save"),
 dict(id="night",    segs=["So once it's full again, / that quiet blue glow / on a summer night / is really a waterproof, / steel-braced, / self-balancing / concrete boat."], hold=2.2, shot="new:night"),
]

ACTS = [("Holding back the dirt", "hook"), ("Building the shell", "gravel"), ("Holding water", "sponge"),
        ("Keeping it clean", "soup"), ("The concrete boat", "storm")]

# Picture events that must land on a word: (word, picture frame or "shot.CONST[i]", label[, tolerance]).
# edit.py fails if one drifts more than 8 frames. V1 footage frames are local to the scene's stand-in.
SYNC = {
    "tarp": [("through", "tarp.TEAR", "rocks pierce the tarp")],
    "crack": [("snaps", 150, "E03 snap (frame 164, stand-in starts at 15)")],
    "gravel": [("gold", "gravel.GOLD", "gold valve lands just before it is named", 14)],
    "bars": [("but", "bars.VOID", "voids under the bars")],
    "rust": [("pops", "rust.POP", "cover pops off")],
    "cage": [("lift", "cage.LIFT[0]", "chairs lift the bars"), ("tie", "cage.TIE[0]", "ties"),
             ("blast", "cage.SPRAY[0]", "shotcrete starts")],
    "bake": [("cracks", "bake.CRACK[0]", "shrinkage cracks start")],
    "paint": [("sneaks", "paint.CREEP[0]", "water creeps behind"), ("peels", "paint.PEEL[0]", "paint peels")],
    "chlorine": [("dump", "chlorine.DUMP[0]", "bucket tips")],
    "storm": [("until", 57, "cut to lightning")],
    "pop": [("pops", 1, "heave (picture first by design: lead 1.2 s)", 45)],
    "valve": [("clicks", 163, "valve opens (pilot frame 151 + 12)")],
    "save": [("groundwater", "save.FLOW", "valve gushes"), ("weight", "save.WEIGHT", "red weight arrows")],
}
