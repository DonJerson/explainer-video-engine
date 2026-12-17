import { T, seeded, mesh, group, type XYZ } from './kit'
import { limit, ease } from './bending'
// Deterministic event emitters. Give each event the position at birth, not the moving part's current pose.
export interface Burst {
  at: number
  origin: XYZ
  floor: number
  seed: number
  size: number
  speed: number
  amount: number
  timeScale: number
}
export function fractureBurst(parent: T.Object3D, sprites: T.Texture[], surface: T.Material, e: Burst) {
  const random = seeded(e.seed),
    g = group(parent, ...e.origin)
  const chips = new T.InstancedMesh(new T.DodecahedronGeometry(1), surface, e.amount)
  chips.castShadow = true
  chips.receiveShadow = true
  g.add(chips)
  const dummy = new T.Object3D()
  const fragments = Array.from({ length: e.amount }, (_, i) => {
    const scale = e.size * (0.08 + 0.92 * random() ** 2)
    chips.setColorAt(i, new T.Color(0xe2d6c4).multiplyScalar(0.38 + random() * 0.86))
    return {
      delay: random() * 0.085,
      scale,
      vx: (random() - 0.5) * e.speed * 1.8,
      vy: (random() - 0.27) * e.speed,
      vz: random() * e.speed * 0.72,
      spin: random() * 21 - 10,
    }
  })
  const mist = Array.from({ length: 16 }, (_, i) => {
    const mat = new T.SpriteMaterial({
      alphaMap: sprites[i % sprites.length],
      transparent: true,
      depthWrite: false,
      color: i % 3 === 0 ? 0xb7b3b1 : 0xe6dcd1,
      toneMapped: false,
    })
    const node = new T.Sprite(mat)
    g.add(node)
    return {
      node,
      delay: random() * 0.16,
      life: 0.49 + random() * 0.75,
      dx: random() - 0.5,
      dy: random(),
      dz: random(),
      turn: random() * 5,
    }
  })
  return (t: number) => {
    const age = (t - e.at) * e.timeScale
    g.visible = age >= 0
    if (!g.visible) return
    for (const [i, f] of fragments.entries()) {
      const q = age - f.delay,
        min = e.floor - e.origin[1] + f.scale
      const hit = (f.vy + Math.sqrt(Math.max(0, f.vy * f.vy - 19.62 * min))) / 9.81
      const velocity = Math.max(0, 9.81 * hit - f.vy) * 0.25
      const b = Math.max(0, q - hit),
        damp = Math.min(q, hit) + Math.min(b, (2 * velocity) / 9.81) * 0.46
      const y = q < hit ? f.vy * q - 4.905 * q * q : min + Math.max(0, velocity * b - 4.905 * b * b)
      dummy.position.set(f.vx * damp, y, f.vz * damp)
      dummy.scale.set(1, 0.61, 0.82).multiplyScalar(q >= 0 ? f.scale : 0)
      dummy.rotation.set(damp * f.spin, i + damp * 7, damp * 14)
      dummy.updateMatrix()
      chips.setMatrixAt(i, dummy.matrix)
    }
    chips.instanceMatrix.needsUpdate = true
    chips.frustumCulled = false
    for (const a of mist) {
      const v = limit((age - a.delay) / a.life),
        p = 1 - Math.pow(1 - v, 3)
      const spread = e.speed * 0.63
      a.node.position.set(
        a.dx * p * spread,
        Math.max(e.floor - e.origin[1], (a.dy * 0.49 - 0.12) * spread * p - 0.08 * v * v),
        a.dz * 0.24 * p + 0.025,
      )
      a.node.material.opacity = 0.45 * ease(0, 0.12, v) * (1 - v) ** 1.65
      a.node.scale.setScalar((0.13 + 0.68 * p) * spread)
      a.node.material.rotation = a.turn + v * (a.turn - 2.5) * 0.66
    }
  }
}
