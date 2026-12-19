# Backyard pool: scene facts and traps

Read this before writing or changing a shot. The function index is in [API.md](API.md). Run `python blender/tools/api_index.py` to regenerate it.

## World

All values are metres in world space. +x runs from the shallow end (left) to the deep end (right). The camera looks toward +y. +z is up, and grade (the lawn) is z = 0.

| Fact | Value | Where it comes from |
|---|---|---|
| Section cut plane (front of the cutaway) | y = **FRONT = -1.6** | `water.FRONT` |
| Water surface when full | z = **SURFACE = -0.125** | `water.SURFACE` |
| Inner floor height | `floor_z(x) = -1.1 - clamp((x + .2) / 2, 0, 1)`: shallow floor -1.1 for x < -0.2, deep floor -2.1 for x > 1.8 | `basin.floor_z` |
| Pool interior | x from about -3 to 3, y from FRONT to about 1.59 | `basin.INNER`, `offset(d)` gives the outline d metres into the shell |
| Shell outer face, excavation face, deck tear line | WALL 3.226, HOLE 3.363, COLLAR 4.09 (mirror these for -x) | `_boss_kit` |
| Back of the hole | about y = 1.96 (BACK_SOIL). The substrate has **no back wall**: add one or the sky shows through | `_slab.site`, `gravel.py` |
| Gravel top and slab top (shallow-end build scenes) | GRAVEL_Z -1.33, SLAB_Z -1.10 | `v3/.../_slab.py` |
| Hydrostatic valve | (1.958, -1.637, -2.097), in the cutaway plane, in front of the section | `plumbing`, `_storm_kit.plumbing` |
| Main drains, skimmer, equipment pad | (1.45, -.33), (2.30, -.33); (1.11, 1.53, SURFACE); (4.46, 1.20, .01) | `_care_kit` |
| Cutaway pipe plane | y = -1.676, in front of FRONT | `_storm_kit.PIPE_Y` |
| Duck | origin = its waterline. On the deep floor z = DUCK_FLOOR = -2.052 | `_storm_kit` |

## Looks and cameras

- `LOOK = 'reference'`. `TIME` is one of `day`, `golden`, `night` or `storm`, set as a shot-module constant.
- Storm wide shot (V1 '01 • A giant boat'): from (.35, -10.4, 1.75) toward (.12, -.5, -1.4), lens 27.
- Below-grade close-ups near the floor work at about y = -4 to -5. The ground in front of FRONT is cut away.
- Steel/slab scenes: use `_slab.close(st, title, f0, f1, x, push, start, rise)` and `_slab.wide(...)`.

## Traps (each one cost a debug render)

1. `st.cyl` and `st.box` put the object origin at the **centre** of the part. `place()` keys are **absolute**, so the part jumps. Use `engine.studio.move_by(ob, [(f, (dx, dy, dz))])`.
2. Parenting: `st.*(parent=...)` and `engine.studio.attach()` make the child's location **parent-relative**. To keep a built world position, use `engine.studio.parent_keep(child, parent)`.
3. Gravel stones and the cutaway plumbing sit **in front of** FRONT. Anything meant to read on the cut face must clear them; bars sit at GRAVEL_Z + .024 + R.
4. Blue paint and blue tarp read as water. Use white, or add texture and creases.
5. Two different `pool_water` functions exist:
   - `_care_kit.pool_water(st, level_keys, murk_keys, frames, quartz)` gives a clean or green surface with murk.
   - `_storm_kit.pool_water(st, level_keys, frames)` gives a body clipped to the interior. Use it for rising or falling levels.
6. Shot modules import bpy. Read their constants without importing: `engine.episode.timeline.shot_value(dir, "rust.POP")`.
7. Low-resolution proofs (360 px, 10 samples) look flat. Final renders are 1080 px, 38 samples, `--blur`. Always present proofs as proofs: `blender/tools/proof.py` stamps them.

## Speeds (RTX 3080, OptiX)

- Proof: about 0.2 s a frame, plus 5-12 s to build the scene.
- Final at 1080 px, 38 samples, blur: about 2 s a frame, so a 230-frame shot takes about 6 minutes.
- Assembly: about 5 minutes for a 540 px animatic. A 1080 master takes longer.
