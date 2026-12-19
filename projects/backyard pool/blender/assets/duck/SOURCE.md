# Rubber Duck Toy (Poly Haven)

- Asset page: https://polyhaven.com/a/rubber_duck_toy
- Author: Plat251 (Poly Haven credits "Plat251: All")
- Published: 2023-03-29 (epoch 1680048000), Poly Haven collection "The Shed"
- License: CC0 1.0 Universal (public domain dedication), see LICENSE.md and https://polyhaven.com/license
- Fetched: 2026-12-18 via https://api.polyhaven.com/files/rubber_duck_toy, entry `gltf` / `1k`
- Poly Haven files_hash at fetch time: 00cce7478ed6c66264d09711f2ce55c1fc7b096c
- Source stats: 4,288 polys (2,489 verts in the glTF), dimensions 213.5 x 300.0 x 285.5 mm

## Files (unmodified, as served by dl.polyhaven.org)

| File | Bytes | MD5 (matches Poly Haven API) | Source URL |
| --- | ---: | --- | --- |
| rubber_duck_toy_1k.gltf | 3180 | da655b3c5bd4dcf29bc60a7b7bfe903c | https://dl.polyhaven.org/file/ph-assets/Models/gltf/1k/rubber_duck_toy/rubber_duck_toy_1k.gltf |
| rubber_duck_toy.bin | 105376 | 2ab5ea380067b76e3ba7e8db8ad0844a | https://dl.polyhaven.org/file/ph-assets/Models/gltf/4k/rubber_duck_toy/rubber_duck_toy.bin (geometry buffer is shared by every resolution) |
| textures/rubber_duck_toy_diff_1k.jpg | 231027 | 49b9676f8d253baf6c054771fd023608 | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/rubber_duck_toy/rubber_duck_toy_diff_1k.jpg |
| textures/rubber_duck_toy_arm_1k.jpg | 346707 | 6128a89af1c8e20e432b54abf30c9371 | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/rubber_duck_toy/rubber_duck_toy_arm_1k.jpg |
| textures/rubber_duck_toy_nor_gl_1k.jpg | 48768 | fb224351ee15cb9c0607d3a28a49ce1d | https://dl.polyhaven.org/file/ph-assets/Models/jpg/1k/rubber_duck_toy/rubber_duck_toy_nor_gl_1k.jpg |

SHA-256 sums are in SHA256SUMS (`sha256sum -c SHA256SUMS` from this folder).

## How it is used

`blender/pool/duck.py` (`make_duck()`) imports this glTF, keeps the original sculpt and UVs,
and replaces the stock glossy/worn look with the Concrete Boat palette: matte warm-yellow vinyl
(#FFD22B), tangerine beak, dark eyes, plus procedurally modelled cobalt swim goggles. The
diffuse map is used only as a mask source (beak and eye regions); no files here are edited.
