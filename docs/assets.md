# Finding assets and animating failure

The asset library lets you search by name or tag, choose a slot, and save a recipe. To build it and use **Preview 3D** locally, follow the [setup requirements](../README.md#quick-start) and run these commands from the project root.

```sh
npm ci
npm run catalog
npm run bend:viewer
python3 -m http.server 8148 --bind 127.0.0.1 --directory output
```

Open [the local catalog](http://127.0.0.1:8148/Library.html). Try searching for **granular concrete** in Beam and **smoke 02** in Crack dust. Preview 3D opens the working scene with the replacements. Scrub to 6.4 seconds to see the crack. Return to the library to adjust the selection. Reset restores the original recipe in the browser. Saving downloads a six-slot JSON file. Search and preview do not change the published film or write to the render machine.

Poly Haven thumbnails and live replacements need network access. Images from Kenney are included in the catalog. A live preview loads 1K files, up to 16 MiB per file and 42 MiB of replacement assets. Large or unsupported models may be unsuitable. The hanging prop slot fits replacements to a display size. Inspect orientation, scale and placement for the intended shot. A material swap only changes appearance. The beam geometry, motion, color diagram and narration still describe plain concrete.

## Production

Keep the saved filename **bend.assets.json**. From the project root run the following to pin selected assets, make an offline viewer and export the film.

```sh
npm run assets -- import ~/Downloads/bend.assets.json
npm run bend:viewer
npm run bend
```

The outputs are **output/Bend.html** and **output/Bend.mp4**. Render into a separate project copy when retaining prior exports. To return to the supplied selection, import docs/bend.assets.json and rebuild. The supplied scene already includes those files. Its offline viewer needs no server. To check the current bundle, run `npm run assets -- verify docs/bend.assets.json`. Verification reads the installed manifest and checks each local file's size and SHA-256 digest.

The script reads the [Poly Haven API](https://polyhaven.com/our-api) using a one-day metadata cache, and the [Kenney Particle Pack on OpenGameArt](https://opengameart.org/content/particle-pack-80-sprites) using a pinned archive digest. Only selected top-level PNG sprites are extracted. The importer checks provider digests, limits downloads to 32 MiB per file, resolves listed glTF dependencies and records authors, source pages, licenses and file hashes in [the manifest](../assets/bend/manifest.json). Both providers identify these assets as CC0. No executable effect scripts or Unity packages are loaded. The catalog is a snapshot. Run npm run catalog again to refresh it once cached metadata expires.

## Other episodes

```sh
npm run assets -- search material rough concrete
npm run assets -- search model industrial lamp
npm run assets -- search hdri industrial workshop
npm run assets -- search effect dust smoke
```

Create a new file such as docs/bridge.assets.json. Slot names can be specific to your episode. An id pins the selection. If omitted, the importer ranks matches by name, tags, description and download count. Review the first match in the scene.

```json
{
  "pier": {"kind":"material","query":"rough concrete","quality":"1k"},
  "mist": {"kind":"effect","id":"smoke_04"},
  "sky": {"kind":"hdri","query":"factory yard"}
}
```

Run `npm run assets -- import docs/bridge.assets.json`. The filename selects the bundle folder. Use the generated URLs and manifest in a TypeScript episode.

```ts
import {library} from './library'
import manifest from '../assets/bridge/manifest.json'
import urls from '../assets/bridge/urls'
import {fractureBurst} from './effects'
const pack = library(manifest,urls)
const pier = await pack.material('pier',[2,1])
await pack.environment('sky',scene)
const puff = await pack.sprite('mist')
const animate = fractureBurst(scene,[puff],pier,{
  at:3.1, origin:[0,1,0], floor:0, seed:14, size:.025,
  speed:1.4, amount:64, timeScale:.6
})
// In renderAt(seconds), before drawing the frame
animate(seconds)
```

Use `await pack.model('slot')` for a glTF scene. Materials need color, OpenGL normal and packed occlusion, roughness and metalness maps. Only available map sets, HDR files and compatible glTF 2.0 models are importable. The catalog displays candidates and does not imply every file or resolution has been validated. The particle library supplies brightness masks. Motion is provided by the engine. Choose or implement behavior appropriate to each effect.

## What moves in the beam film

- The press makes contact at 1.42 seconds. The center-loaded deflection shape grows after contact. The colors show schematic compression above and tension below.
- At 5.64 seconds the crack begins at the underside. Two matched mesh edges open progressively toward the top. Smaller fissures follow the same moving surfaces.
- At 7.68 seconds the halves separate. Each slides over a support as the inner tip falls. At 8.89 seconds both tips reach the bed. Seeded chips use gravity and a damped bounce against a horizontal floor. Dust expands at the break and each landing.
- The diagram enlarges deflection, opening and duration for readability. The color scale is qualitative. The fracture path, onset and release timing are authored. The film does not calculate strength, simulate concrete constitutive behavior or reconstruct a historical failure. The bending principle is illustrated in the [University of Michigan study, section on plain concrete beams](https://deepblue.lib.umich.edu/bitstream/handle/2027.42/64590/haidinh_1.pdf?isAllowed=y&sequence=1#page=49).

See src/bending.ts for the prescribed movement and src/effects.ts for reusable emitters. The timed script is in docs/bend.json. The mix and speech takes are bundled under public/bend. Regenerate with tools/bend-speech.py followed by tools/bend-sound.py using the Python environment described in the railway README. Run npm test for the geometry checks. To test the web workflow against a local server, set CATALOG to the Library.html URL and run node tools/catalog.test.mjs and node tools/preview.test.mjs.
