import '@fontsource/barlow-condensed/latin-800.css'
import '@fontsource/ibm-plex-mono/latin-500.css'
import { T, createStage, group, mesh, material, block, type XYZ } from './kit'
import { library } from './library'
import { overlay, type XY } from './overlay'
import { mountPlayer } from './player'
import {
  h,
  depth,
  r,
  span,
  half,
  bed,
  point,
  sample,
  ease,
  touch,
  onset,
  release,
  landing,
  type Bend,
} from './bending'
import { fractureBurst } from './effects'
import bundle from '../assets/bend/manifest.json'
import shots from '../docs/bend.json'
import files from '../assets/bend/urls'
import { replacements } from './preview'
const preview = new URLSearchParams(location.search).has('preview')
const notice = document.querySelector<HTMLElement>('#notice')!
if (preview) {
  document.querySelector<HTMLElement>('#back')!.hidden = false
  notice.textContent = 'Loading selected assets…'
  const message = (reason: unknown) => {
    notice.textContent = reason instanceof Error ? reason.message : 'Unable to preview this selection.'
  }
  window.addEventListener('unhandledrejection', (ev) => message(ev.reason))
  window.addEventListener('error', (ev) => message(ev.error))
}
const chosen = preview ? await replacements(bundle, files) : bundle
const assets = library(chosen, files)
const width = Number(new URLSearchParams(location.search).get('width') || 540),
  height = (width * 16) / 9
const canvas = document.querySelector('canvas')!,
  ctx = canvas.getContext('2d', { alpha: false })!
canvas.width = width
canvas.height = height
ctx.scale(width / 1080, width / 1080)
const { renderer, scene, camera, frame, light } = createStage(width, height)
const [mix, steel, env, fixture, dust, haze] = await Promise.all([
  assets.material('beam'),
  assets.material('bench', [2, 1]),
  assets.environment('lighting', scene),
  assets.model('lamp'),
  assets.sprite('dust'),
  assets.sprite('haze'),
])
scene.background = env
scene.backgroundIntensity = 0.043
scene.backgroundBlurriness = 0.105
scene.environmentIntensity = 0.72
scene.environmentRotation.y = scene.backgroundRotation.y = 2.072
renderer.toneMappingExposure = 0.91
const charcoal = material(0x152230, 0.62, 0.35),
  enamel = material(0xe59521, 0.4, 0.33),
  nickel = material(0xd6e5f2, 0.93, 0.22),
  gun = material(0x465464, 0.83, 0.29),
  seal = material(0x0a1519, 0.1, 0.59)
const yellow = material(0xfbb333, 0.24, 0.38),
  white = material(0xfff4d9, 0.14, 0.48)
steel.color.set(0x7d8892)
const bay = group(scene)
const warm = new T.PointLight(0xffc886, 9, 8)
warm.position.set(-2.36, 1.76, -1.56)
scene.add(warm)
const edge = new T.DirectionalLight(0x94cfff, 2.65)
edge.position.set(1, 2, -3)
scene.add(edge)
const lime = new T.MeshBasicMaterial({ color: 0xfdf6ce })
fixture.traverse((o) => {
  if (o instanceof T.Mesh && o.material.transmission) {
    o.material.transmission = 0
    o.material.transparent = true
    o.material.opacity = 0.15
    o.material.depthWrite = false
  }
})
const bbox = new T.Box3().setFromObject(fixture)
for (const side of [-1, 1]) {
  const lamp = group(bay, side * 1.52, 1.72, -2.28)
  const clone = fixture.clone()
  clone.position.y = -bbox.min.y
  lamp.add(clone)
  lamp.scale.setScalar(
    chosen.lamp.id === bundle.lamp.id
      ? 1.18
      : 1.32 / Math.max(0.01, ...bbox.getSize(new T.Vector3()).toArray()),
  )
  mesh(lamp, new T.SphereGeometry(0.072), lime, 0, 0.12, 0, false)
  const bulb = new T.PointLight(0xffd298, 2, 3)
  bulb.position.y = -0.06
  lamp.add(bulb)
}
function rod(
  p: T.Object3D,
  mat: T.Material,
  rad: number,
  len: number,
  x: number,
  y: number,
  z: number,
  axis: 'x' | 'y' | 'z' = 'y',
  segments = 64,
) {
  const m = mesh(p, new T.CylinderGeometry(rad, rad, len, segments), mat, x, y, z)
  if (axis === 'z') m.rotation.x = Math.PI / 2
  if (axis === 'x') m.rotation.z = Math.PI / 2
  return m
}
function bearing(p: T.Object3D, x: number, y: number, radius: number) {
  rod(p, nickel, radius, 0.94, x, y, 0, 'z')
  for (const side of [-1, 1]) {
    rod(p, gun, radius * 0.9, 0.02, x, y, 0.475 * side, 'z')
    rod(p, seal, radius * 0.73, 0.024, x, y, 0.49 * side, 'z')
    rod(p, nickel, radius * 0.58, 0.037, x, y, 0.504 * side, 'z')
    rod(p, enamel, radius * 0.29, 0.044, x, y, 0.528 * side, 'z', 6)
  }
}
block(bay, steel, 5.48, 0.23, 2.57, 0, bed - 0.115, 0, 0.026)
block(bay, charcoal, 5.28, 0.44, 2.42, 0, bed - 0.427, 0, 0.04)
block(bay, enamel, 5.32, 0.046, 2.45, 0, bed - 0.32, 0)
for (let i = -13; i <= 13; i++) {
  block(
    bay,
    i % 5 === 0 ? yellow : white,
    0.009,
    i % 5 === 0 ? 0.074 : 0.037,
    0.008,
    i * 0.16,
    bed - 0.085,
    1.29,
  )
}
for (const d of [-1, 1]) {
  const x = d * span
  block(bay, gun, 0.48, 0.068, 1.37, x, bed + 0.034, 0, 0.012)
  block(bay, charcoal, 0.324, -bed - 0.268, 0.825, x, (bed - 0.132) / 2, 0, 0.018)
  block(bay, steel, 0.415, 0.056, 1.08, x, -0.232, 0, 0.009)
  for (const q of [-1, 1]) {
    rod(bay, nickel, 0.038, 0.044, x + 0.114 * q, bed + 0.086, 0.57, 'y', 6)
    block(bay, gun, 0.21, 0.119, 0.087, x, -0.16, q * 0.397, 0.019)
  }
  bearing(bay, x, -r, r)
  for (const z of [-0.77, 0.77]) {
    const col = 2.06 * d
    rod(bay, nickel, 0.092, 3.8, col, 1.2, z)
    rod(bay, gun, 0.163, 0.24, col, bed + 0.121, z)
    rod(bay, enamel, 0.166, 0.05, col, bed + 0.25, z)
  }
  block(bay, charcoal, 0.43, 3.6, 0.36, 3.8 * d, 0.9, -3.2, 0.035)
}
const press = group(scene)
bearing(press, 0, r, r)
block(press, gun, 0.46, 0.095, 0.97, 0, 0.255, 0, 0.014)
for (const z of [-0.4, 0.4]) block(press, gun, 0.202, 0.14, 0.102, 0, 0.17, z, 0.025)
rod(press, nickel, 0.164, 1.58, 0, 1.09, 0)
rod(press, charcoal, 0.212, 0.056, 0, 0.33, 0)
rod(press, enamel, 0.207, 0.016, 0, 0.37, 0)
rod(bay, enamel, 0.332, 1.44, 0, 2.145, 0)
for (const [y, rad, thick, m] of [
  [1.36, 0.231, 0.08, seal],
  [1.42, 0.322, 0.092, gun],
  [1.49, 0.354, 0.06, nickel],
  [1.535, 0.36, 0.046, charcoal],
  [1.81, 0.334, 0.033, charcoal],
  [1.87, 0.334, 0.033, charcoal],
] as const)
  rod(bay, m, rad, thick, 0, y, 0)
for (let i = 0; i < 10; i++)
  rod(bay, nickel, 0.03, 0.054, 0.285 * Math.cos(i * 0.628), 1.355, 0.285 * Math.sin(i * 0.628), 'y', 6)
block(bay, gun, 4.6, 0.45, 2.04, 0, 2.79, 0, 0.066)
const { line, dot, tag, project, type } = overlay(ctx, camera)
// Independent surface grids keep the fracture faces rough while the outside UVs stay registered.
mix.vertexColors = true
mix.normalScale.setScalar(0.68)
const interior = mix.clone()
interior.color.set(0x494647)
const cold = new T.Color(0x1398ff),
  hot = new T.Color(0xff3e06),
  base = new T.Color(0xcad9ee)
const skin: Array<(b: Bend) => void> = []
function panel(side: number, face: string, n: number, m: number, mat: T.MeshStandardMaterial) {
  const g = new T.PlaneGeometry(1, 1, n, m),
    pos = g.attributes.position,
    uv = g.attributes.uv
  const color = new T.BufferAttribute(new Float32Array(pos.count * 3), 3)
  g.setAttribute('color', color)
  const vertices: { a: number; b: number; z: number }[] = []
  const shade = new T.Color()
  for (let j = 0; j <= m; j++)
    for (let i = 0; i <= n; i++) {
      const u = i / n,
        v = j / m
      let a = half * u,
        b = 1 - v,
        z = depth / 2
      if (face === 'back') z *= -1
      if (face === 'top' || face === 'base') {
        b = face === 'top' ? 1 : 0
        z = depth * (v - 0.5)
      }
      if (face === 'ends' || face === 'break') {
        a = face === 'break' ? 0 : half
        z = depth * (u - 0.5)
      }
      vertices.push({ a, b, z })
      uv.setXY(
        j * (n + 1) + i,
        (face === 'ends' || face === 'break' ? z : side * a) / 1.23 + 0.5,
        (face === 'base' || face === 'top' ? z : b * h) / 1.23 + 0.3,
      )
    }
  mat.side = T.DoubleSide
  const o = mesh(scene, g, mat)
  o.frustumCulled = false
  skin.push((p) => {
    o.visible = face !== 'break' || p.crack > 0
    for (let i = 0; i < vertices.length; i++) {
      const { a, b, z } = vertices[i],
        [x, y] = point(p, side, a, b)
      pos.setXYZ(i, x, y, z)
      const intensity = Math.max(0, 1 - a / span) * Math.abs(2 * b - 1)
      shade.copy(base).lerp(b < 0.5 ? hot : cold, Math.min(1, 1.55 * intensity) * p.fade)
      if (p.fade > 0) shade.multiplyScalar(1 + 0.38 * p.fade * intensity)
      color.setXYZ(i, shade.r, shade.g, shade.b)
    }
    pos.needsUpdate = true
    color.needsUpdate = true
    g.computeVertexNormals()
  })
}
for (const d of [-1, 1]) {
  for (const k of ['front', 'back']) panel(d, k, 34, 42, mix)
  for (const k of ['top', 'base']) panel(d, k, 34, 2, mix)
  panel(d, 'ends', 2, 42, mix)
  panel(d, 'break', 3, 42, interior)
}
// Finer fissures grow off the same crack front, attached to each moving half.
function fissure(d: number, v0: number, up: number, reach: number, seed: number) {
  const count = 17
  const g = new T.BufferGeometry(),
    pos = new T.BufferAttribute(new Float32Array(count * 2 * 3), 3)
  const ids = []
  for (let k = 2; k < 2 * count; k += 2) ids.push(k - 2, k - 1, k, k, k - 1, k + 1)
  g.setIndex(ids)
  g.setAttribute('position', pos)
  const o = mesh(scene, g, new T.MeshBasicMaterial({ color: 0x201a16, side: T.DoubleSide }), 0, 0, 0, false)
  o.frustumCulled = false
  skin.push((p) => {
    const growth = ease(v0, v0 + 0.22, p.crack)
    o.visible = growth > 0
    for (let i = 0; i < count; i++) {
      const u = i / (count - 1),
        w = u * growth
      const v = v0 + w * up + 0.014 * Math.sin(seed * i) * growth
      for (let j = 0; j < 2; j++) {
        const [x, y] = point(p, d, reach * w, v + (j - 0.5) * (1 - u) * 0.007 * growth)
        pos.setXYZ(2 * i + j, x, y, depth / 2 + 0.001)
      }
    }
    pos.needsUpdate = true
  })
}
fissure(-1, 0.11, 0.29, 0.112, 11)
fissure(1, 0.25, 0.21, 0.138, 7)
fissure(-1, 0.49, 0.16, 0.061, 3.5)
fissure(1, 0.61, 0.24, 0.072, 2)
const chip = material(0xcbc5c3, 0.01, 0.96)
const bursts = [
  fractureBurst(scene, [dust, haze], chip, {
    origin: [0, -0.065, 0.31],
    floor: bed,
    at: onset + 0.1,
    size: 0.014,
    amount: 48,
    seed: 11,
    speed: 0.68,
    timeScale: 0.32,
  }),
  fractureBurst(scene, [dust, haze], chip, {
    origin: [0, 0.18, 0.315],
    floor: bed,
    at: release - 0.085,
    size: 0.045,
    amount: 158,
    seed: 388,
    speed: 1.88,
    timeScale: 0.39,
  }),
  ...[-1, 1].map((d) =>
    fractureBurst(scene, [haze, dust], chip, {
      origin: [0.26 * d, bed + 0.04, 0.27],
      floor: bed,
      at: landing,
      size: 0.024,
      amount: 70,
      seed: 23 + d,
      speed: 1.32,
      timeScale: 0.74,
    }),
  ),
]
function shot(t: number) {
  const p = sample(t)
  press.position.y = p.nose
  for (const animate of skin) animate(p)
  for (const update of bursts) update(t)
  const i = shots.findIndex((s) => t < s.start + s.duration),
    u = (t - shots[i].start) / shots[i].duration
  const quake = (time: number, strength: number) =>
    Math.max(0, t - time) === 0 ? 0 : strength * Math.sin(78 * (t - time)) * Math.exp(-12 * (t - time))
  const shake = quake(touch, 0.024) + quake(release, 0.031) + quake(landing, 0.06)
  light([0, 0.23, 0], i === 2 ? 1.75 : 3.32)
  if (i === 0) frame([3.18 - u * 2.43, 1.91 - 0.86 * u, 6.13 + 0.79 * u], [0, 0.46 + shake, 0], 51)
  if (i === 1) frame([0.29 - 0.35 * u, 0.42, 7.19 - u * 0.61], [0, 0.28, 0], 50)
  if (i === 2) frame([-0.43 + 0.28 * u, -0.07 + 0.33 * u, 2.33 + 0.6 * u], [0, 0.257 + shake, 0.27], 43)
  if (i === 3) frame([-0.66 - u * 1.46, 0.94 + u, 6.91 + u * 0.74], [0, 0.16 + shake, 0], 51)
  return { t, p, i, u }
}
const orange = '#ff9838',
  cyan = '#67d9ff',
  ivory = '#fff6e7'
function label({ t, p, i, u }: ReturnType<typeof shot>) {
  ctx.save()
  const grad = ctx.createLinearGradient(0, 0, 0, 1920)
  for (const [k, v] of [
    [0, '#060e18fa'],
    [0.165, '#07111dd6'],
    [0.35, '#09111e00'],
    [0.64, '#09111e00'],
    [1, '#060f1ce8'],
  ] as const)
    grad.addColorStop(k, v)
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, 1080, 1920)
  const titles = [
    ['WHERE WILL', 'IT CRACK?'],
    ['CONCRETE', 'IN BENDING'],
    ['FROM THE', 'BOTTOM UP'],
    ['THE BEAM', 'SPLITS'],
  ]
  const [a, b] = titles[i]
  ctx.fillStyle = orange
  ctx.fillRect(68, 135, 56, 8)
  type('PLAIN CONCRETE   /   0' + (i + 1), 145, 149, 30, ivory, true)
  type(a, 62, 303, 150, ivory)
  type(b, 62, 444, 150, orange)
  function arrow(x: number, y: number, dx: number, dy: number, col: string) {
    const norm = Math.hypot(dx, dy),
      a = dx / norm,
      b = dy / norm
    ctx.shadowColor = '#061424'
    ctx.shadowBlur = width * 0.012
    line(
      [
        [x, y],
        [x + dx, y + dy],
      ],
      col,
      12,
    )
    line(
      [
        [x + dx - 32 * a - 22 * b, y + dy - 32 * b + 22 * a],
        [x + dx, y + dy],
        [x + dx - 32 * a + 22 * b, y + dy - 32 * b - 22 * a],
      ],
      col,
      12,
    )
    ctx.shadowBlur = 0
  }
  if (i === 0) {
    const [x, y] = project([0, p.nose + 0.1, 0.56])
    arrow(x, y - 189, 0, 139, orange)
    tag('NO REBAR', 540, 1496, ivory)
  }
  if (i === 1) {
    const [x, y] = project([0, 0.24 - p.sag, 0.314])
    const [_, yt] = project([0, h - p.sag, 0.314]),
      yb = project([0, -p.sag, 0.314])[1]
    for (const side of [-1, 1]) {
      arrow(x + side * 252, yt + 42, -side * 128, 0, cyan)
      if (t > 3.28) arrow(x + side * 122, yb - 34, side * 128, 0, orange)
    }
    tag('COMPRESSION', x, y - 194, cyan)
    if (t > 3.28) tag('TENSION', x, y + 194, orange)
    type('DEFLECTION ENLARGED', 540, 1570, 33, ivory, true, 'center')
  }
  if (i === 2) {
    const pos = (v: number): XY => {
      const [x, y] = point(p, 1, 0, v)
      return project([x, y, 0.315])
    }
    const a = pos(p.crack)
    if (p.crack > 0.001) {
      dot(a, orange, 12)
      line([a, [a[0] + 92, a[1] - 60], [a[0] + 128, a[1] - 60]], ivory, 3)
      tag('CRACK TIP', a[0] + 244, a[1] - 46, orange, 31)
    }
    tag('SLOW MOTION', 540, 1620, ivory, 32)
  }
  if (i === 3 && t > landing) tag('TENSION SIDE FIRST', 540, 1510, orange)
  ctx.restore()
}
if (preview) notice.textContent = 'Preview only · Original mechanics and narration'
await mountPlayer({
  canvas,
  context: ctx,
  renderer,
  renderAt: shot,
  labels: label,
  fps: 30,
  duration: 10,
  cuts: shots.map((s) => s.start),
  soundtrack: '/bend/mix.wav',
})
