import * as T from 'three'
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
export { T }
export type XYZ = [number, number, number]
export function seeded(seed: number) {
  return () => {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0
    return seed / 4294967296
  }
}
export function group(parent: T.Object3D, x = 0, y = 0, z = 0) {
  const g = new T.Group()
  g.position.set(x, y, z)
  parent.add(g)
  return g
}
export const material = (color: number, metalness = 0, roughness = 0.8, map?: T.Texture) =>
  new T.MeshStandardMaterial({ color, metalness, roughness, ...(map ? { map } : {}) })
export const box = new T.BoxGeometry()
export function mesh(
  parent: T.Object3D,
  geo: T.BufferGeometry,
  m: T.Material | T.Material[],
  x = 0,
  y = 0,
  z = 0,
  shadow = true,
) {
  const o = new T.Mesh(geo, m)
  o.position.set(x, y, z)
  o.castShadow = shadow
  o.receiveShadow = true
  parent.add(o)
  return o
}
export function block(
  p: T.Object3D,
  m: T.Material,
  w: number,
  h: number,
  d: number,
  x = 0,
  y = 0,
  z = 0,
  r = 0,
) {
  const o = mesh(p, r ? new RoundedBoxGeometry(w, h, d, 2, r) : box, m, x, y, z)
  if (!r) o.scale.set(w, h, d)
  return o
}
// Batched repeated elements for ballast, trees, stonework and fasteners.
export class Batch {
  poses: T.Matrix4[] = []
  colors: T.Color[] = []
  constructor(
    public geometry: T.BufferGeometry,
    public mat: T.Material,
  ) {}
  add(pos: XYZ, scale: XYZ, yaw = 0, tint = 0xffffff, rx = 0, rz = 0) {
    const q = new T.Quaternion().setFromEuler(new T.Euler(rx, yaw, rz, 'YXZ'))
    this.poses.push(new T.Matrix4().compose(new T.Vector3(...pos), q, new T.Vector3(...scale)))
    this.colors.push(new T.Color(tint))
  }
  build(p: T.Object3D, cast = true, receive = true) {
    const o = new T.InstancedMesh(this.geometry, this.mat, this.poses.length)
    this.poses.forEach((m, i) => {
      o.setMatrixAt(i, m)
      o.setColorAt(i, this.colors[i])
    })
    o.castShadow = cast
    o.receiveShadow = receive
    p.add(o)
    return o
  }
}
export function texture(
  size: number,
  paint: (ctx: CanvasRenderingContext2D, n: number, rand: () => number) => void,
  repeat: [number, number] = [1, 1],
) {
  const canvas = document.createElement('canvas')
  canvas.width = canvas.height = size
  paint(canvas.getContext('2d')!, size, seeded(2941))
  const tex = new T.CanvasTexture(canvas)
  tex.colorSpace = T.SRGBColorSpace
  tex.wrapS = tex.wrapT = T.RepeatWrapping
  tex.repeat.set(...repeat)
  tex.anisotropy = 8
  return tex
}
export function grain(brushed = false) {
  return texture(512, (c, n, r) => {
    c.fillStyle = '#dfdad6'
    c.fillRect(0, 0, n, n)
    for (let j = 0; j < 15000; j++) {
      c.fillStyle = r() > 0.4 ? 'rgba(45,29,17,.09)' : 'rgba(255,255,255,.38)'
      c.fillRect(r() * n, r() * n, r() * (brushed ? 160 : 36) + 1, 0.4 + r() * 1.6)
    }
  })
}
export function createStage(width: number, height: number) {
  const renderer = new T.WebGLRenderer({
    antialias: true,
    alpha: false,
    preserveDrawingBuffer: true,
    powerPreference: 'high-performance',
  })
  renderer.setSize(width, height)
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFSoftShadowMap
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.05
  const scene = new T.Scene(),
    camera = new T.PerspectiveCamera(40, width / height, 0.035, 550)
  const pmrem = new T.PMREMGenerator(renderer),
    room = new RoomEnvironment()
  scene.environment = pmrem.fromScene(room, 0.025).texture
  scene.environmentIntensity = 0.52
  room.dispose()
  pmrem.dispose()
  const sun = new T.DirectionalLight(0xffe3c8, 4.45)
  sun.castShadow = true
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.bias = -0.00013
  scene.add(sun, sun.target, new T.HemisphereLight(0xd9ecff, 0x746457, 0.76))
  const rim = new T.DirectionalLight(0xc8e6ff, 0.96)
  rim.position.set(1, 1, -4)
  scene.add(rim)
  function light(at: XYZ, size: number) {
    sun.target.position.set(...at)
    sun.position.set(...at).add(new T.Vector3(-41, 42, 17))
    Object.assign(sun.shadow.camera, {
      left: -size,
      right: size,
      top: size,
      bottom: -size,
      near: 1,
      far: 150,
    })
    sun.shadow.camera.updateProjectionMatrix()
    sun.shadow.normalBias = size * 0.00115
    sun.shadow.bias = -size * 0.000007
  }
  function frame(eye: XYZ, target: XYZ, fov: number) {
    camera.position.set(...eye)
    camera.lookAt(...target)
    camera.fov = fov
    camera.updateProjectionMatrix()
    renderer.render(scene, camera)
  }
  return { renderer, scene, camera, light, frame }
}
