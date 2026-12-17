import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import { T, Batch, material, mesh, seeded, texture } from './kit'
import { G, R, path, crown, sides, smooth } from './geometry'

const sleepers = 252
const pitch = (2 * Math.PI * R) / sleepers

// Sweep an open cross section all the way around the curve. Periodic normals
// avoid a glint where the two ends of the running surface meet.
function sweep(
  scene: T.Scene,
  profile: number[][],
  mat: T.MeshStandardMaterial,
  repeat: number,
  segments = 3 * sleepers,
) {
  const positions = [], normals = [], uv = [], colors = [], triangles = []
  let v = 0
  for (let j = 0; j < profile.length; j++) {
    const [x, y, light] = profile[j]
    const [ax, ay] = profile[Math.max(0, j - 1)]
    const [bx, by] = profile[Math.min(profile.length - 1, j + 1)]
    const length = Math.hypot(bx - ax, by - ay)
    v += Math.hypot(x - ax, y - ay)
    const nx = (ay - by) / length, ny = (bx - ax) / length
    for (let i = 0; i <= segments; i++) {
      const a = ((i % segments) / segments) * 2 * Math.PI
      positions.push(...path(a * R, x, y))
      normals.push(nx * Math.cos(a), ny, -nx * Math.sin(a))
      uv.push((repeat * i) / segments, v)
      colors.push(light, light, light)
      const q = j * (segments + 1) + i
      const p = q - segments - 1
      if (i && j) triangles.push(p - 1, p, q, q, q - 1, p - 1)
    }
  }
  const geo = new T.BufferGeometry()
  geo.setAttribute('position', new T.Float32BufferAttribute(positions, 3))
  geo.setAttribute('normal', new T.Float32BufferAttribute(normals, 3))
  geo.setAttribute('uv', new T.Float32BufferAttribute(uv, 2))
  geo.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  geo.setIndex(triangles)
  mat.vertexColors = true
  mesh(scene, geo, mat)
}

// Wrap long scratches across the texture seam in the direction of travel.
function wear(polished: boolean) {
  return texture(512, (c, n, r) => {
    c.fillStyle = '#dad7d4'
    c.fillRect(0, 0, n, n)
    for (let i = 0; i < 18000; i++) {
      const x = n * r(), y = n * r(), w = 1 + r() ** 2 * (polished ? 175 : 30), h = 0.4 + 1.6 * r()
      c.fillStyle = r() > 0.45 ? '#251a1018' : '#ffffff55'
      c.fillRect(x, y, w, h)
      if (x + w > n) c.fillRect(x - n, y, w, h)
    }
  }, [1, polished ? 5 : 2])
}

function rails(scene: T.Scene) {
  const rust = material(0x9d6a4e, 0.45, 0.62, wear(false))
  rust.bumpMap = rust.map
  rust.bumpScale = 0.0013
  const polished = material(0xe7f0ff, 0.8, 0.24, wear(true))
  // Match the analytical contact surface, including the transition to the web.
  const cap = Array.from({ length: 21 }, (_, i) => {
    const angle = (i - 10) * 0.092
    return [crown * Math.sin(angle), crown * (Math.cos(angle) - 1), 1 - 0.42 * angle * angle]
  })
  const edge = cap[0]
  // Third component bakes in occlusion at the web and underneath the head.
  const side = [
    [0, -0.169, 0.32], [-0.078, -0.169, 0.48], [-0.08, -0.166, 0.6],
    [-0.08, -0.158, 0.88], [-0.076, -0.154, 1], [-0.022, -0.14, 0.6],
    [-0.013, -0.131, 0.44], [-0.011, -0.067, 0.56], [-0.018, -0.057, 0.47],
    [-0.04, -0.05, 0.55], [-0.043, -0.046, 0.84], [-0.043, -0.026, 0.92], edge,
  ]
  for (const d of sides) {
    const shifted = (points: number[][]) => points.map(([x, y, tone]) => [x + d * G, y, tone])
    sweep(scene, shifted(cap), polished, 96)
    sweep(scene, shifted(side), rust, 192)
    sweep(scene, shifted([...side].reverse().map(([x, y, tone]) => [-x, y, tone])), rust, 192)
  }
}

function wood() {
  return texture(1024, (c, n, rng) => {
    c.fillStyle = '#bc8b60'
    c.fillRect(0, 0, n, n)
    // Run the grain around knots. The atlas is sliced into eight plank faces.
    const knots = Array.from({ length: 15 }, () => [n * rng(), n * rng(), 3 + rng() * 6])
    for (let i = 0; i < 2100; i++) {
      const v = rng() * n
      const nearby = knots.filter(([, y]) => Math.abs(y - v) < 30)
      c.beginPath()
      c.lineWidth = 0.45 + 2.3 * rng()
      c.strokeStyle = rng() < 0.47 ? 'rgba(255,219,145,.13)' : 'rgba(73,30,7,.12)'
      for (let u = 0; u <= n; u += 4) {
        let h = v + Math.sin(u * 0.023 + v * 0.08) * 1.7 + 0.8 * rng()
        for (const [x, y, r] of nearby)
          h += Math.sign(v - y) * r * Math.exp(-(((u - x) / (r * 3.5)) ** 2 + ((v - y) / (2.3 * r)) ** 2))
        c.lineTo(u, h)
      }
      c.stroke()
    }
    for (const [x, y, r] of knots) {
      c.beginPath()
      c.ellipse(x, y, r * 2.2, r, 0, 0, 2 * Math.PI)
      c.fillStyle = '#643417aa'
      c.fill()
    }
    for (let i = 0; i < 24000; i++) {
      c.fillStyle = rng() < 0.62 ? '#42291220' : '#ffedc643'
      c.fillRect(n * rng(), n * rng(), 1 + 23 * rng(), 0.5 + rng())
    }
    for (const d of sides) {
      const x = n * (0.5 + (d * G) / 2.64)
      const stain = c.createLinearGradient(x - 110, 0, x + 110, 0)
      for (const t of [0, 1]) {
        stain.addColorStop(t, '#431b0400')
        stain.addColorStop(t ? 0.79 : 0.21, '#35180752')
      }
      stain.addColorStop(0.5, '#291708ba')
      c.fillStyle = stain
      c.fillRect(x - 110, 0, 220, n)
      const end = d < 0 ? 0 : n
      for (let i = 0; i < 35; i++) {
        const y = n * rng(), z = d * (8 + 68 * rng())
        c.beginPath()
        c.moveTo(end, y)
        c.lineTo(end - z, y + 3 * rng())
        c.lineTo(end, y + 0.5 + 2 * rng())
        c.fillStyle = '#441d09ac'
        c.fill()
      }
    }
    // Growth rings for the exposed ends, in the first row of the atlas.
    c.strokeStyle = '#41231056'
    c.lineWidth = 1.5
    for (let radius = 3; radius < 185; radius += 2 + 5 * rng()) {
      c.beginPath()
      c.ellipse(485, 80, radius * 1.3, radius, 0, 0, 2 * Math.PI)
      c.stroke()
    }
  })
}

function fasten(scene: T.Scene) {
  const rng = seeded(850)
  const oak = material(0xffffff, 0, 0.84, wood())
  oak.bumpMap = oak.map
  oak.bumpScale = 0.0017
  const ties = Array.from({ length: 4 }, (_, i) => {
    const tie = new RoundedBoxGeometry(2.64, 0.154, 0.252, 1, 0.014)
    const { uv } = tie.attributes
    for (let j = 0; j < uv.count; j++) {
      const face = Math.floor((j * 6) / uv.count)
      // Keep end grain at timber scale, with a second strip on vertical faces.
      if (face < 2) {
        uv.setX(j, uv.getX(j) * 0.16 + 0.42)
        uv.setY(j, 0.88 + uv.getY(j) * 0.11)
      } else {
        const strip = face === 2 ? i : 4 + (i % 2)
        uv.setY(j, (strip + 0.03 + uv.getY(j) * 0.94) / 8)
      }
    }
    return new Batch(tie, oak)
  })
  // Group the small fittings by arc. A close-up and its shadow pass typically
  // need only a few metres of bolts on either side of the contact patch.
  const sections = (geometry: T.BufferGeometry, mat: T.Material) =>
    Array.from({ length: 12 }, () => new Batch(geometry, mat))
  const plates = sections(new RoundedBoxGeometry(0.328, 0.022, 0.214, 1, 0.004), material(0x443429, 0.55))
  const steel = material(0x877972, 0.69, 0.43, wear(false))
  steel.map!.repeat.set(5, 5)
  const iron = material(0x5f6168, 0.68, 0.35)
  iron.flatShading = true
  const head = [[21, 0], [21, 18], [18, 21], [0, 21]].map(([x, y]) => new T.Vector2(x / 1000, y / 1000))
  const bolts = sections(new T.LatheGeometry(head, 6), iron)
  const washers = sections(new T.CylinderGeometry(0.026, 0.028, 0.005, 9), steel)
  // Bent hold-down plates overlap the rail foot but clear the wheel flange.
  const shape = new T.Shape()
  shape.moveTo(0.053, -0.149)
  shape.lineTo(0.088, -0.159)
  shape.lineTo(0.093, -0.169)
  shape.lineTo(0.145, -0.169)
  shape.lineTo(0.145, -0.159)
  shape.lineTo(0.142, -0.156)
  shape.lineTo(0.104, -0.156)
  shape.lineTo(0.096, -0.147)
  shape.lineTo(0.056, -0.136)
  shape.closePath()
  const clips = sections(new T.ExtrudeGeometry(shape, { depth: 0.146, bevelEnabled: false }).translate(0, 0, -0.073), steel)
  for (let i = 0; i < sleepers; i++) {
    const section = Math.floor((i * plates.length) / sleepers)
    const s = i * pitch, a = s / R
    const tint = [0xfffbf0, 0xe1d1b9, 0xb49c8e, 0xe5dacb, 0xe2bb96][Math.floor(rng() * 5)]
    ties[i % 4].add(path(s, 0, -0.268), [0.985 + 0.03 * rng(), 1, 0.96 + 0.08 * rng()], a + (rng() < 0.5 ? 0 : Math.PI), tint)
    for (const d of sides) {
      const x = d * G
      plates[section].add(path(s, x, -0.18), [1, 1, 1], a)
      for (const sign of sides) {
        clips[section].add(path(s, x), [1, 1, 1], a + (sign < 0 ? Math.PI : 0))
        for (const z of sides) {
          const b = x + sign * 0.117, at = s + (z * 0.039 * R) / (R - b)
          washers[section].add(path(at, b, -0.1535), [1, 1, 1], a)
          bolts[section].add(path(at, b, -0.151), [1, 1, 1], a + rng())
        }
      }
    }
  }
  for (const batch of [...ties, ...plates, ...bolts, ...clips, ...washers]) batch.build(scene)
}

function ballast(scene: T.Scene) {
  const rng = seeded(71)
  const base = texture(512, (c, n, r) => {
    c.fillStyle = '#4b4541'
    c.fillRect(0, 0, n, n)
    for (let i = 0; i < 4500; i++) {
      c.save()
      c.translate((n + 32) * r() - 16, (n + 32) * r() - 16)
      c.rotate(r() * Math.PI)
      c.beginPath()
      c.moveTo(-9, -2)
      c.lineTo(3, -8)
      c.lineTo(12, 0)
      c.lineTo(0, 7)
      c.lineTo(-10, 4)
      c.closePath()
      c.fillStyle = ['#6f6559', '#908c82', '#aaa399', '#766f67', '#55545a'][Math.floor(r() * 5)]
      c.fill()
      c.strokeStyle = '#342e30'
      c.stroke()
      c.restore()
    }
  })
  base.repeat.y = 0.63
  const bed = material(0xffffff, 0, 1, base)
  const bank = (x: number) => -0.303 - Math.max(0, Math.abs(x) - 1.43) * 0.38
  const sections = [-2.12, -1.43, -0.93, -G, -0.59, 0.59, G, 0.93, 1.43, 2.12]
  sweep(scene, sections.map((x) => [x, bank(x), Math.abs(x) === G ? 0.45 : 1]), bed, 100, sleepers)

  // Crush an icosahedron into a chipped stone. Dark lower faces give the bed
  // contact shading without drawing thousands of stones into the shadow atlas.
  const stone = new T.IcosahedronGeometry(1)
  const { position } = stone.attributes, tint = []
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i), y = position.getY(i), z = position.getZ(i)
    const light = 0.18 + 0.82 * smooth(-0.35, 0.63, y)
    tint.push(light, light, light)
    position.setXYZ(i, x + 0.23 * y * z, y + 0.22 * x * z, z + 0.37 * x * y)
  }
  stone.setAttribute('color', new T.Float32BufferAttribute(tint, 3))
  stone.computeVertexNormals()
  const granite = new T.MeshLambertMaterial({ vertexColors: true, flatShading: true })
  const palette = [0xb6b5b3, 0x95989d, 0xc5c1b8, 0x807f84, 0xa4a5a7, 0x716f77, 0xcecbca, 0x9d988e]
  let count = 0
  // Keep disjoint arcs in separate batches for frustum culling.
  for (let i = 0; i < sleepers; i += 9) {
    const rocks = new Batch(stone, granite)
    for (let j = i; j < i + 9; j++) {
      const s = j * pitch
      for (let k = 0; k < 7; k++) {
        for (let n = 0; n < 48; n++) {
          const x = ((n + rng()) / 48 - 0.5) * 4.4
          const along = ((k + rng()) / 7 - 0.5) * pitch
          const edge = Math.abs(x)
          if (edge < 1.33 && Math.abs(along) < 0.13) continue
          if (edge > 2.07 && rng() < 0.75) continue
          const y = Math.max(-0.534, bank(x))
          const r = (0.045 + rng() * 0.046) * (1 - 0.44 * smooth(1.94, 2.2, edge))
          const shade = 0.55 + 0.45 * smooth(0.05, 0.2, Math.abs(edge - G))
          const color = new T.Color(palette[Math.floor(rng() * palette.length)]).multiplyScalar(shade)
          rocks.add(path(s + along, x, y + rng() * 0.03),
            [r * 1.32, r * 0.86, r], 6.28 * rng(), color.getHex(), rng() - 0.5, rng() - 0.5)
        }
      }
    }
    count += rocks.poses.length
    rocks.build(scene, false)
  }
  return count
}

export function track(scene: T.Scene): number {
  rails(scene)
  fasten(scene)
  return ballast(scene)
}
