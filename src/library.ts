import * as T from 'three'
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js'
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js'

interface Entry {
  kind: string
  files: Record<string, { file: string }>
}
// Supply one episode's manifest and its Vite URL table. No remote requests in playback.
export function library<K extends string>(manifest: Record<K, Entry>, urls: Record<string, string>) {
  const entries = new Map(Object.entries(urls).map(([k, v]) => [k.split('/').pop(), v]))
  const loader = new T.TextureLoader()
  const cache = new Map<string, Promise<T.Texture>>()
  function url(slot: K, role: string) {
    const file = manifest[slot]?.files[role]?.file
    const result = file && entries.get(file)
    if (!result) throw Error('Missing locked asset ' + slot + '/' + role)
    return result
  }
  function image(slot: K, role: string) {
    const src = url(slot, role)
    if (!cache.has(src)) cache.set(src, loader.loadAsync(src))
    return cache.get(src)!
  }
  async function material(slot: K, repeat: [number, number] = [1, 1]) {
    const [map, normalMap, arm] = await Promise.all(
      ['albedo', 'normal', 'arm'].map(async (role) => {
        const tex = (await image(slot, role)).clone()
        tex.wrapS = tex.wrapT = T.RepeatWrapping
        tex.repeat.set(...repeat)
        tex.anisotropy = 8
        tex.colorSpace = role === 'albedo' ? T.SRGBColorSpace : T.NoColorSpace
        tex.needsUpdate = true
        return tex
      }),
    )
    return new T.MeshStandardMaterial({
      map,
      normalMap,
      aoMap: arm,
      roughnessMap: arm,
      metalnessMap: arm,
      metalness: 1,
    })
  }
  async function model(slot: K) {
    const data = await (await fetch(url(slot, 'model'))).json()
    for (const entry of [...(data.images ?? []), ...(data.buffers ?? [])]) {
      if (entry.uri) entry.uri = new URL(url(slot, entry.uri), document.baseURI).href
    }
    const result = await new GLTFLoader().parseAsync(data, '')
    return result.scene
  }
  async function environment(slot: K, scene: T.Scene) {
    const tex = await new RGBELoader().loadAsync(url(slot, 'environment'))
    tex.mapping = T.EquirectangularReflectionMapping
    scene.environment = tex
    return tex
  }
  return { material, model, environment, sprite: (slot: K) => image(slot, 'sprite') }
}
