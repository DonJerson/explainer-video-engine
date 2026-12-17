import { T, material, mesh, group, block, Batch, grain, box, seeded, texture, type XYZ } from './kit'
import { G, R, path, crown, sides, tread, slope } from './geometry'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
const steel = material(0xb8c0c5, 0.89, 0.28, grain(true)),
  rust = material(0x714332, 0.55, 0.64, grain())
const iron = material(0x313e47, 0.66, 0.42),
  scarlet = material(0xa22c17, 0.42, 0.4),
  gold = material(0xffb540, 0.44, 0.31)
const chrome = material(0xe7ebeb, 0.89, 0.242, grain(true))
const lathe = (profile: number[][]) =>
  new T.LatheGeometry(
    profile.map(([x, y]) => new T.Vector2(y, x)),
    128,
  )
export function wheelset(scene: T.Object3D) {
  const tilt = group(scene),
    axle = group(tilt)
  function drum(parent: T.Object3D, x: number, r: number, length: number, mat: T.Material, n = 64) {
    const o = mesh(parent, new T.CylinderGeometry(r, r, length, n), mat, x)
    o.rotation.z = -Math.PI / 2
    return o
  }
  drum(axle, 0, 0.093, 2.12, iron)
  drum(axle, 0, 0.095, 1.09, steel)
  drum(axle, 0, 0.096, 0.12, gold)
  const rim = lathe([
    [-0.154, 0.45],
    [-0.154, 0.612],
    [-0.15, 0.621],
    [-0.139, 0.624],
    [-0.13, 0.621],
    [-0.121, 0.6],
    [-0.116, 0.567],
    [-0.11, tread + 0.11 * slope],
    [0.116, tread - 0.116 * slope],
    [0.126, 0.49],
    [0.13, 0.482],
    [0.13, 0.432],
    [0.126, 0.423],
    [0.112, 0.42],
    [-0.154, 0.45],
  ])
  const disk = lathe([
    [-0.133, 0.45],
    [-0.12, 0.388],
    [-0.072, 0.35],
    [-0.05, 0.22],
    [-0.09, 0.175],
    [-0.09, 0.109],
    [0.1, 0.109],
    [0.1, 0.165],
    [0.081, 0.18],
    [0.028, 0.21],
    [0.02, 0.323],
    [0.03, 0.364],
    [0.076, 0.396],
    [0.111, 0.4],
    [0.114, 0.435],
    [-0.133, 0.45],
  ])
  for (const d of sides) {
    const p = group(axle, d * G)
    if (d < 0) p.rotation.y = Math.PI
    for (const [geo, m] of [
      [rim, chrome],
      [disk, scarlet],
    ] as const)
      mesh(p, geo, m).rotation.z = -Math.PI / 2
    drum(p, 0.005, 0.174, 0.25, iron)
    drum(p, 0.143, 0.153, 0.031, steel)
    drum(p, 0.162, 0.124, 0.013, iron)
    drum(p, 0.22, 0.104, 0.103, steel)
    drum(p, 0.275, 0.085, 0.02, iron)
    drum(p, 0.289, 0.051, 0.015, gold, 6)
    for (const dir of [-1, 1]) {
      for (let i = 0; i < 10; i++) {
        const s = group(p)
        s.rotation.x = (i * Math.PI) / 5
        const rivet = drum(s, dir > 0 ? 0.041 : -0.078, 0.021, 0.049, steel, 6)
        rivet.position.y = 0.31
        const spoke = block(s, scarlet, 0.075, 0.203, 0.048, -0.012, 0.27, 0, 0.014)
        spoke.rotation.z = -0.125
      }
      block(p, gold, 0.009, 0.053, 0.036, dir > 0 ? 0.133 : -0.158, 0.46, 0)
    }
    drum(p, -0.173, 0.127, 0.05, rust)
    drum(p, -0.207, 0.108, 0.027, gold)
    // Thin enamel rotation witness on steel tread.
    const tick = mesh(
      p,
      new T.CylinderGeometry(
        tread - 0.112 * slope + 0.001,
        tread + 0.1 * slope + 0.001,
        0.212,
        6,
        1,
        true,
        0,
        0.063,
      ),
      gold,
    )
    tick.rotation.z = -Math.PI / 2
    tick.position.x = 0.006
  }
  const ao = new T.MeshBasicMaterial({
    transparent: true,
    depthWrite: false,
    map: texture(128, (c, n) => {
      const g = c.createRadialGradient(64, 64, 0, 64, 64, 63)
      g.addColorStop(0, '#0a0400fa')
      g.addColorStop(0.36, '#0904029a')
      g.addColorStop(1, '#00000000')
      c.fillStyle = g
      c.fillRect(0, 0, n, n)
    }),
  })
  for (const d of sides) {
    const o = mesh(scene, new T.PlaneGeometry(0.085, 0.68), ao, d * G, 0.00065, 0, false)
    o.rotation.x = -Math.PI / 2
    const h = mesh(scene, new T.PlaneGeometry(0.74, 1.3), ao, d * G, -0.183, 0, false)
    h.rotation.x = -Math.PI / 2
  }
  return { tilt, axle }
}
export function strip(
  parent: T.Object3D,
  points: number[][],
  m: T.Material,
  start = -62,
  end = 62,
  step = 0.24,
) {
  const n = Math.ceil((end - start) / step),
    verts = [],
    idx = [],
    uv = []
  let v = 0
  for (let j = 0; j < points.length; j++) {
    const [x, y] = points[j]
    if (j) v += Math.hypot(x - points[j - 1][0], y - points[j - 1][1])
    for (let i = 0; i <= n; i++) {
      const s = start + ((end - start) * i) / n
      verts.push(...path(s, x, y))
      uv.push(s, v)
      const a = j * (n + 1) + i,
        b = a - n - 1
      if (i && j) idx.push(b - 1, b, a, a, a - 1, b - 1)
    }
  }
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.Float32BufferAttribute(verts, 3))
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2))
  g.setIndex(idx)
  g.computeVertexNormals()
  m.side = T.DoubleSide
  return mesh(parent, g, m)
}
export function rails(scene: T.Object3D) {
  const rng = seeded(714)
  const ties = new Batch(new RoundedBoxGeometry(1, 1, 1, 1, 0.045), material(0x724b33, 0.02, 0.83, grain()))
  const plates = new Batch(box, iron),
    bolts = new Batch(new T.CylinderGeometry(0.021, 0.023, 0.034, 6), rust)
  const stones = new Batch(new T.DodecahedronGeometry(1), material(0xffffff))
  const colors = [0x635e5d, 0x8c8479, 0x78767a, 0x6b6964, 0xb0a8a0, 0x555761]
  const trackBed = material(
    0x544d48,
    0,
    0.94,
    texture(256, (ctx, n, r) => {
      for (let i = 0; i < 11000; i++) {
        ctx.fillStyle =
          'rgb(' +
          Array(3)
            .fill(Math.floor(85 + r() * 159))
            .join(',') +
          ')'
        ctx.fillRect(r() * n, r() * n, 4 + r() * 10, 4 + r() * 10)
      }
    }),
  )
  strip(
    scene,
    [
      [-2.1, -0.42],
      [-1.45, -0.29],
      [1.45, -0.29],
      [2.1, -0.42],
    ],
    trackBed,
  )
  for (let j = -94; j <= 94; j++) {
    const s = 0.65 * j
    ties.add(path(s, 0, -0.266), [2.65, 0.154, 0.24], s / R, [0xe9d5b8, 0xfff5e9, 0xd0c2b8][(j * j) % 3])
    for (const d of sides) {
      plates.add(path(s, d * G, -0.179), [0.294, 0.024, 0.21], s / R)
      for (const t of sides)
        for (const a of [-0.064, 0.064]) bolts.add(path(s + a, d * G + t * 0.111, -0.155), [1, 1, 1], s / R)
    }
    const count = Math.abs(s) < 27 ? 268 : 39
    for (let i = 0; i < count; i++) {
      const x = rng() * 3.94 - 1.97,
        z = s + (rng() - 0.5) * 0.64
      if (Math.abs(z - s) < 0.136 && Math.abs(x) < 1.35) continue
      const h = 0.038 + rng() * 0.053
      stones.add(
        path(z, x, -0.289 - Math.max(0, Math.abs(x) - 1.45) * 0.2),
        [h * 1.45, h * 0.84, h * 1.17],
        rng() * 6,
        colors[Math.floor(rng() * colors.length)],
        rng(),
        rng(),
      )
    }
  }
  ties.build(scene)
  plates.build(scene)
  bolts.build(scene)
  stones.build(scene)
  for (const d of sides) {
    const x = d * G
    const shape = [
      [-0.08, -0.169],
      [-0.078, -0.154],
      [-0.014, -0.132],
      [-0.012, -0.066],
      [-0.043, -0.047],
      [-0.043, -0.023],
      [0.043, -0.023],
      [0.043, -0.047],
      [0.012, -0.066],
      [0.014, -0.132],
      [0.078, -0.154],
      [0.08, -0.169],
    ]
    strip(
      scene,
      shape.map(([u, v]) => [x + u, v]),
      rust,
    )
    strip(
      scene,
      Array.from({ length: 21 }, (_, i) => {
        const a = (i - 10) * 0.096
        return [x + crown * Math.sin(a), crown * (Math.cos(a) - 1)]
      }),
      steel,
    )
  }
  return stones.poses.length
}
