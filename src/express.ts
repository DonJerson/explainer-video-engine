import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js'
import { T, group, material, mesh, texture, type XYZ } from './kit'
import { G, R, path, sides, running, slope, spin, tread } from './geometry'

const pi = Math.PI
function panel(
  p: T.Object3D,
  m: T.Material,
  w: number,
  h: number,
  d: number,
  x: number,
  y: number,
  z: number,
  r = 0,
) {
  return mesh(p, r ? new RoundedBoxGeometry(w, h, d, 1, r) : new T.BoxGeometry(w, h, d), m, x, y, z)
}
function drum(
  p: T.Object3D,
  m: T.Material,
  axis: 'x' | 'y' | 'z',
  r: number,
  l: number,
  x: number,
  y: number,
  z: number,
  segments = 20,
) {
  const drum = mesh(p, new T.CylinderGeometry(r, r, l, segments), m, x, y, z)
  if (axis === 'x') drum.rotation.z = -pi / 2
  if (axis === 'z') drum.rotation.x = pi / 2
  return drum
}
function pipe(p: T.Object3D, m: T.Material, radius: number, points: XYZ[]) {
  const curve = new T.CatmullRomCurve3(points.map((v) => new T.Vector3(...v)))
  return mesh(p, new T.TubeGeometry(curve, points.length * 2, radius, 6), m)
}
// Merge the small fittings in local space once. Moving assemblies reuse the resulting buffers.
function parts(source: T.Group) {
  source.updateMatrixWorld()
  const byFinish = new Map<T.Material, T.BufferGeometry[]>()
  source.traverse((o) => {
    if (!(o instanceof T.Mesh)) return
    const g = o.geometry.index ? o.geometry.toNonIndexed() : o.geometry.clone()
    g.applyMatrix4(o.matrixWorld)
    if (!byFinish.has(o.material)) byFinish.set(o.material, [])
    byFinish.get(o.material)!.push(g)
  })
  return Array.from(byFinish, ([m, geos]) => ({ m, g: mergeGeometries(geos) }))
}

function lettering(text: string, color: string) {
  const map = texture(512, (c, n) => {
    c.fillStyle = color
    c.font = '900 200px Helvetica, Arial, sans-serif'
    c.textBaseline = 'middle'
    c.scale((n - 12) / c.measureText(text).width, 3.05)
    c.fillText(text, 2, 90)
  })
  return new T.MeshStandardMaterial({ map, alphaTest: 0.45, roughness: 0.42 })
}

// Horizontal stations of the cast nose, from the rear corner through an elliptical
// nose to the opposite corner. The dip in the beltline runs through the paint bands.
type Station = [y: number, width: number, tip: number, depth: number, dip?: number]
function shell(p: T.Object3D, m: T.Material, stations: Station[]) {
  const n = 40
  const g = new T.PlaneGeometry(1, 1, n + 2, stations.length - 1)
  stations
    .slice()
    .reverse()
    .forEach(([y, w, tip, depth, dip = 0], row) => {
      for (let i = -1; i <= n + 1; i++) {
        const a = (Math.max(0, Math.min(i, n)) / n - 0.5) * pi
        const c = Math.cos(a)
        g.attributes.position.setXYZ(
          row * (n + 3) + i + 1,
          w * Math.sin(a),
          y - dip * c * c,
          i < 0 || i > n ? -5.34 : tip - depth * (1 - c),
        )
      }
    })
  g.computeVertexNormals()
  mesh(p, g, m)
}

export function express(scene: T.Scene) {
  const train = group(scene, R)
  const body = new T.Group(),
    truck = new T.Group(),
    wheels = new T.Group()
  const amber = material(0xffa00b, 0.24, 0.31),
    teal = material(0x075063, 0.28, 0.31),
    red = material(0xdd3215, 0.23, 0.4),
    cream = material(0xffe8b9, 0.22, 0.38),
    glass = material(0x163745, 0.55, 0.125),
    steel = material(0xc1ccd0, 0.86, 0.29),
    frame = material(0x344046, 0.66, 0.46),
    rubber = material(0x141b21, 0.15, 0.68)
  // Fine scuffs break up broad reflections on paint and the exposed steelwork.
  const scuffs = texture(256, (c, n, r) => {
    c.fillStyle = '#e6e6e6'
    c.fillRect(0, 0, n, n)
    for (let i = 0; i < 4800; i++) {
      c.fillStyle = r() > 0.5 ? '#ffffff70' : '#48484820'
      c.fillRect(r() * n, r() * n, 0.25 + r(), 1 + r() * 7)
    }
  })
  for (const finish of [amber, teal, frame, steel, cream, red]) {
    finish.roughnessMap = scuffs
    finish.roughness *= 1.24
  }
  const white = new T.MeshBasicMaterial({ color: 0xfff4c5, toneMapped: false })
  white.color.multiplyScalar(3.2)
  const number = lettering('26', '#fff3ce'),
    name = lettering('A L P I N E', '#103744')

  // Pivot spacing is measured along the arc. Each body sits on the chord
  // between the two pivots. Wheelsets keep their own tangent at each contact.
  function place(s: number, x = 0, y = 0) {
    const [px, , pz] = path(s, x)
    const g = group(body, px - R, y, pz)
    g.rotation.y = s / R
    return g
  }
  const truckPoses: T.Matrix4[] = [],
    axlePoses: T.Matrix4[] = []
  function pose(s: number, x: number, y: number) {
    const [px, , pz] = path(s, x)
    return new T.Matrix4().makeRotationY(s / R).setPosition(px - R, y, pz)
  }
  // Use the teaching model's conicity and running pose. The smaller freight
  // wheels use the same roll and lateral shift with the radial dimension scaled.
  const radiusScale = 0.46 / tread
  const incline = new T.Matrix4().makeRotationZ(running.roll)
  const radial = new T.Vector3(1, radiusScale, radiusScale)
  function car(s: number, span: number, length: number) {
    const p = place(s, R * (1 - Math.cos(span / R)))
    const leading = truckPoses.length === 0
    const recess = leading ? 1.05 : 0
    panel(p, rubber, 2.47, 0.22, length - recess, 0, 1.035, -recess / 2, 0.04)
    for (const side of sides) {
      const center = s + side * span
      truckPoses.push(pose(center, 0, 0))
      for (const end of sides)
        axlePoses.push(
          pose(center + end * 0.92, -running.offset, running.height * radiusScale)
            .scale(radial)
            .multiply(incline),
        )
      panel(p, frame, 0.13, 0.22, length - recess, 1.25 * side, 1.06, -recess / 2)
      if (leading && side > 0) continue
      panel(p, frame, 0.28, 0.22, 0.67, 0, 0.89, side * (length / 2 + 0.18), 0.04)
      panel(p, rubber, 0.39, 0.32, 0.24, 0, 0.89, side * (length / 2 + 0.45), 0.035)
    }
    return p
  }

  // Machined tread, flange, web and axle. Retain the witness stripe for rotation.
  drum(wheels, frame, 'x', 0.106, 2.24, 0, 0, 0)
  panel(truck, rubber, 1.86, 0.25, 0.78, 0, 0.77, 0)
  for (const d of sides) {
    const x = d * G
    const cone = new T.CylinderGeometry(tread - 0.114 * d * slope, tread + 0.114 * d * slope, 0.228, 56)
    mesh(wheels, cone, steel, x).rotation.z = -pi / 2
    drum(wheels, frame, 'x', 0.596, 0.036, x - d * 0.13, 0, 0, 48)
    drum(wheels, frame, 'x', 0.459, 0.019, x + d * 0.119, 0, 0, 48)
    drum(wheels, rubber, 'x', 0.413, 0.012, x + d * 0.134, 0, 0, 40)
    drum(wheels, frame, 'x', 0.323, 0.03, x + d * 0.151, 0, 0, 36)
    drum(wheels, steel, 'x', 0.174, 0.102, x + d * 0.169, 0, 0, 24)
    panel(wheels, cream, 0.006, 0.087, 0.033, x + d * 0.142, 0.398, 0)
    panel(truck, frame, 0.17, 0.215, 2.58, d * 1.027, 0.72, 0, 0.055)
    panel(truck, frame, 0.17, 0.137, 1.14, d * 1.027, 0.281, 0, 0.028)
    for (const end of sides) {
      const z = end * 0.92
      panel(truck, frame, 0.16, 0.139, 0.55, d * 1.027, 0.405, end * 0.591, 0.032).rotation.x = -end * 0.68
      panel(truck, rubber, 0.216, 0.37, 0.39, d * 1.047, 0.493, z, 0.055)
      drum(truck, steel, 'x', 0.132, 0.071, d * 1.175, 0.46, z)
      drum(truck, frame, 'x', 0.095, 0.084, d * 1.195, 0.46, z, 8)
      for (let i = 0; i < 3; i++) {
        const a = (i * 2 * pi) / 3
        drum(
          truck,
          steel,
          'x',
          0.018,
          0.018,
          d * 1.244,
          0.46 + 0.054 * Math.sin(a),
          z + 0.054 * Math.cos(a),
          6,
        )
      }
      for (const top of [0.287, 0.723]) {
        drum(truck, steel, 'x', 0.023, 0.033, d * 1.118, top, end * 0.338, 6)
        drum(truck, frame, 'y', 0.122, 0.049, d * 1.037, top === 0.287 ? 0.355 : 0.612, end * 0.122)
      }
      drum(truck, rubber, 'y', 0.072, 0.31, d * 1.037, 0.48, end * 0.122)
      const turns: XYZ[] = Array.from({ length: 36 }, (_, i) => [
        d * 1.037 + 0.09 * Math.sin((i * pi) / 4),
        0.34 + 0.008 * i,
        end * 0.122 + 0.09 * Math.cos((i * pi) / 4),
      ])
      pipe(truck, red, 0.021, turns)
    }
  }
  const loco = car(-5.4, 3.15, 10.5)
  panel(loco, frame, 2.04, 0.66, 2.79, 0, 0.661, 0, 0.12)
  panel(loco, teal, 2.67, 2.85, 0.15, 0, 2.595, -5.29)
  const lower: Station = [2.055, 1.405, 5.375, 1.24, 0.647]
  const stripe: Station = [2.119, 1.414, 5.386, 1.24, 0.647]
  const upper: Station = [2.269, 1.416, 5.39, 1.24, 0.647]
  const pin: Station = [2.316, 1.416, 5.39, 1.24, 0.647]
  const sill: Station = [2.944, 1.398, 4.781, 0.979],
    eave: Station = [4.013, 1.361, 4.313, 0.82]
  shell(loco, teal, [[1.09, 1.32, 5.21, 1.22], [1.2, 1.405, 5.375, 1.24], lower])
  shell(loco, steel, [lower, stripe])
  shell(loco, cream, [stripe, upper])
  shell(loco, red, [upper, pin])
  shell(loco, amber, [
    pin,
    [2.5, 1.416, 5.378, 1.24],
    [2.657, 1.413, 5.316, 1.23],
    [2.799, 1.408, 5.191, 1.17],
    [2.897, 1.404, 4.971, 1.08],
    sill,
    eave,
  ])
  shell(loco, teal, [
    eave,
    [4.114, 1.337, 4.277, 0.82],
    [4.261, 1.235, 4.189, 0.819],
    [4.38, 1.047, 4.041, 0.8],
    [4.427, 0.791, 3.841, 0.77],
    [4.449, 0.001, 3.621, 0.66],
  ])
  // Windshield glass and two inset frames wrap around the raked cab.
  for (const d of sides) {
    for (const [finish, inset, offset] of [
      [steel, 0, 0.014],
      [rubber, 0.032, 0.026],
      [glass, 0.058, 0.034],
    ] as const) {
      const g = new T.PlaneGeometry(1, 1, 24, 12)
      for (let i = 0; i < g.attributes.position.count; i++) {
        const u = g.attributes.uv.getX(i),
          v = g.attributes.uv.getY(i)
        const y = 3.002 + inset + (0.918 - 2 * inset) * v
        const t = (y - sill[0]) / (eave[0] - sill[0])
        const r = 0.115
        const dy = Math.max(0, r - Math.min(v, 1 - v) * (0.918 - 2 * inset))
        const edge = inset + r - Math.sqrt(r * r - dy * dy)
        const a = d * 0.647 + (u - 0.5) * (1.2 - 1.5 * edge)
        const w = 1.398 - 0.037 * t + offset
        const depth = 0.979 - 0.159 * t - offset * 0.5
        g.attributes.position.setXYZ(
          i,
          w * Math.sin(a),
          y,
          4.781 - 0.468 * t - depth * (1 - Math.cos(a)) + offset,
        )
      }
      g.computeVertexNormals()
      mesh(loco, g, finish)
    }
    const side = (
      m: T.Material,
      width: number,
      height: number,
      y: number,
      z: number,
      bump: number,
      r: number,
    ) => panel(loco, m, 0.05, height, width, d * (1.4 + bump), y, z, r)
    // Wiper arms pivot at the top of each pane. Keep the blades on the curved glass.
    const blade = (a: number, y: number): XYZ => {
      const u = (y - sill[0]) / (eave[0] - sill[0])
      const depth = 0.979 - 0.159 * u
      return [d * (1.451 - 0.037 * u) * Math.sin(a), y, 4.847 - 0.468 * u - depth * (1 - Math.cos(a))]
    }
    pipe(loco, rubber, 0.011, [blade(0.421, 3.91), blade(0.554, 3.614), blade(0.741, 3.246)])
    pipe(loco, rubber, 0.018, [blade(0.508, 3.107), blade(0.741, 3.246), blade(0.976, 3.38)])
    drum(loco, steel, 'z', 0.043, 0.076, ...blade(0.421, 3.91))
    side(steel, 1.559, 0.932, 3.46, 2.771, 0, 0.025)
    side(rubber, 1.496, 0.873, 3.46, 2.771, 0.014, 0.025)
    side(glass, 1.415, 0.813, 3.46, 2.771, 0.025, 0.025)
    side(steel, 0.045, 0.812, 3.46, 2.942, 0.033, 0.01)
    side(teal, 0.75, 0.449, 2.665, 3.14, 0.019, 0.02)
    mesh(loco, new T.PlaneGeometry(0.476, 0.31), number, d * 1.455, 2.663, 3.14, false).rotation.y =
      (d * pi) / 2
    mesh(loco, new T.PlaneGeometry(3.92, 0.36), name, d * 1.425, 2.671, -1.636, false).rotation.y =
      (d * pi) / 2
    side(teal, 0.624, 2.704, 2.641, 1.624, 0.008, 0)
    side(amber, 0.579, 2.661, 2.641, 1.624, 0.015, 0)
    side(rubber, 0.429, 0.924, 3.43, 1.624, 0.025, 0.023)
    side(glass, 0.352, 0.845, 3.43, 1.624, 0.038, 0.02)
    side(steel, 0.141, 0.038, 2.446, 1.762, 0.045, 0.015)
    for (let i = 0; i < 3; i++) {
      const z = 0.213 - i * 2.085
      side(steel, 2.009, 0.877, 3.482, z, 0, 0.019)
      side(rubber, 1.943, 0.812, 3.482, z, 0.012, 0.02)
      for (let j = 0; j < 10; j++)
        side(steel, 1.904, 0.028, 3.12 + j * 0.08, z, 0.035, 0).rotation.z = d * 0.277
    }
    for (let i = 0; i < 5; i++) side(steel, 5.91, 0.025, 1.41 + i * 0.118, -1.755, 0.008, 0)
    for (const z of [1.626, -4.963]) {
      for (const t of sides)
        pipe(loco, steel, 0.018, [
          [d * 1.412, 1.319, z + 0.33 * t],
          [d * 1.489, 1.39, z + 0.33 * t],
          [d * 1.489, 2.691, z + 0.33 * t],
          [d * 1.408, 2.749, z + 0.33 * t],
        ])
      for (let j = 0; j < 3; j++) panel(loco, steel, 0.2, 0.036, 0.488, d * 1.391, 0.65 + 0.223 * j, z)
    }
    for (const z of [-0.96, 0.96]) panel(loco, steel, 0.063, 0.65, 0.072, d * 1.01, 0.66, z)
    // Step stringers attach to the sill.
    for (const z of [1.626, -4.963])
      for (const t of sides) panel(loco, frame, 0.059, 0.549, 0.051, d * 1.336, 0.895, z + t * 0.213)
    // Cast wing bars follow the curvature of the bonnet.
    for (let j = 0; j < 3; j++) {
      const width = 0.91 - 0.123 * j
      const wing = group(loco, d * (0.17 + width * 0.5), 2.057 - j * 0.078, 5.304 + j * 0.014)
      wing.rotation.y = d * 0.379
      wing.rotation.z = d * 0.158
      panel(wing, steel, width, 0.053, 0.072, 0, 0, 0, 0.021)
    }
    for (let i = 0; i < 9; i++) {
      const a = d * (0.086 + i * 0.156)
      const pin = drum(
        loco,
        steel,
        'z',
        0.014,
        0.032,
        1.408 * Math.sin(a),
        1.264,
        5.376 - 1.24 * (1 - Math.cos(a)),
        8,
      )
      pin.rotation.set(pi / 2, a, 0, 'YXZ')
    }
    const marker = group(loco, d * 1.101, 2.359, 4.958)
    marker.rotation.y = d * 0.763
    drum(marker, frame, 'z', 0.125, 0.106, 0, 0, 0)
    drum(marker, steel, 'z', 0.109, 0.04, 0, 0, 0.069)
    drum(marker, white, 'z', 0.087, 0.02, 0, 0, 0.094)
    panel(loco, cream, 0.466, 0.041, 0.019, d * 0.847, 1.138, 5.291)
    panel(loco, frame, 0.389, 0.209, 0.316, d * 0.847, 0.89, 5.226, 0.052)
    panel(loco, rubber, 0.461, 0.302, 0.116, d * 0.847, 0.89, 5.392, 0.05)
    pipe(loco, rubber, 0.034, [
      [d * 0.457, 1.131, 5.31],
      [d * 0.446, 0.655, 5.429],
      [d * 0.318, 0.528, 5.455],
      [d * 0.194, 0.675, 5.466],
    ])
    drum(loco, steel, 'z', 0.058, 0.074, d * 0.194, 0.675, 5.472, 8)
    const horn = mesh(loco, new T.CylinderGeometry(0.103, 0.039, 0.413, 20), amber, 0.15 * d, 4.577, 3.043)
    horn.rotation.x = pi / 2
    drum(loco, rubber, 'z', 0.084, 0.022, d * 0.15, 4.577, 3.243)
    panel(loco, frame, 0.071, 0.146, 0.072, d * 0.15, 4.474, 2.894)
  }
  // Pilot and headlight.
  panel(loco, frame, 2.631, 0.187, 1.123, 0, 1.047, 4.758, 0.081)
  panel(loco, frame, 0.586, 0.376, 0.147, 0, 0.852, 5.283, 0.036)
  panel(loco, rubber, 0.303, 0.232, 0.367, 0, 0.845, 5.518, 0.026)
  panel(loco, frame, 0.182, 0.267, 0.254, 0.124, 0.843, 5.65, 0.049)
  panel(loco, frame, 0.129, 0.227, 0.147, -0.139, 0.843, 5.635, 0.037)
  drum(loco, steel, 'y', 0.047, 0.326, 0.121, 0.843, 5.666, 8)
  panel(loco, teal, 2.573, 0.839, 0.285, 0, 0.708, 5.092, 0.119).rotation.x = -0.177
  panel(loco, steel, 2.655, 0.094, 0.202, 0, 0.275, 5.192, 0.024)
  for (let j = -7; j <= 7; j++)
    panel(loco, frame, 0.066, 0.433, 0.072, j * 0.164, 0.536, 5.261, 0.02).rotation.x = -0.177
  drum(loco, steel, 'z', 0.242, 0.116, 0, 1.962, 5.404, 48)
  drum(loco, teal, 'z', 0.207, 0.019, 0, 1.962, 5.465, 48)
  mesh(loco, new T.PlaneGeometry(0.265, 0.198), number, 0, 1.96, 5.481, false)
  drum(loco, amber, 'z', 0.343, 0.363, 0, 2.552, 5.208, 56)
  drum(loco, steel, 'z', 0.297, 0.075, 0, 2.552, 5.407, 56)
  drum(loco, frame, 'z', 0.251, 0.045, 0, 2.552, 5.45, 56)
  drum(loco, white, 'z', 0.221, 0.03, 0, 2.552, 5.475, 48)
  const halo = new T.Sprite(
    new T.SpriteMaterial({
      map: texture(128, (c, n) => {
        const g = c.createRadialGradient(64, 64, 0, 64, 64, 64)
        for (const [t, a] of [
          [0, 1],
          [0.21, 0.86],
          [0.31, 0.34],
          [0.55, 0.078],
          [1, 0],
        ])
          g.addColorStop(t, 'rgba(255,174,46,' + a + ')')
        c.fillStyle = g
        c.fillRect(0, 0, n, n)
      }),
      blending: T.AdditiveBlending,
      transparent: true,
      depthWrite: false,
      toneMapped: false,
    }),
  )
  halo.scale.set(2.1, 2.1, 1)
  loco.updateMatrix()
  halo.position.set(0, 2.552, 5.518).applyMatrix4(loco.matrix)
  // A billboard through the lens would clip diagonally at oblique views.
  // Draw the glow slightly in front of the lens, fading it from the side.
  const toCamera = new T.Vector3(),
    forward = new T.Vector3(),
    lens = new T.Vector3()
  halo.onBeforeRender = (_renderer, _scene, camera) => {
    halo.matrixWorld.multiplyMatrices(train.matrixWorld, halo.matrix)
    lens.setFromMatrixPosition(halo.matrixWorld)
    toCamera.setFromMatrixPosition(camera.matrixWorld).sub(lens).normalize()
    forward.set(0, 0, 1).applyQuaternion(loco.quaternion).transformDirection(train.matrixWorld)
    halo.material.opacity = T.MathUtils.smoothstep(forward.dot(toCamera), 0, 0.62)
    toCamera.multiplyScalar(0.282).add(lens)
    halo.matrixWorld.setPosition(toCamera)
  }
  train.add(halo)
  for (const z of [-3.761, -2.117, -0.473]) {
    drum(loco, frame, 'y', 0.658, 0.116, 0, 4.479, z, 36)
    drum(loco, rubber, 'y', 0.599, 0.042, 0, 4.537, z, 36)
    for (let j = -6; j <= 6; j++)
      panel(loco, frame, 2 * Math.sqrt(0.35 - (j * 0.09) ** 2), 0.028, 0.03, 0, 4.569, z + j * 0.09)
  }

  const aqua = material(0x058891, 0.29, 0.41),
    oxide = material(0xbb4221, 0.26, 0.49)
  const tailLamp = new T.MeshBasicMaterial({ color: 0xff3022 })
  for (const [i, paint] of [oxide, cream, aqua, amber].entries()) {
    const wagon = car(-16.52 - 10.58 * i, 2.97, 9.64)
    const tank = i === 1
    if (tank) {
      drum(wagon, cream, 'z', 1.265, 8.41, 0, 2.471, 0, 48)
      for (const d of sides) {
        mesh(wagon, new T.SphereGeometry(1.26, 32, 14), cream, 0, 2.471, d * 4.19).scale.z = 0.395
        for (const z of [0.72, 3.17])
          drum(wagon, z === 0.72 ? oxide : frame, 'z', 1.299, 0.112, 0, 2.471, d * z, 48)
        panel(wagon, frame, 0.305, 0.113, 9.27, d * 1.223, 1.271, 0)
        panel(wagon, frame, 0.035, 0.035, 1.983, d * 0.793, 4.241, 0)
        for (const z of [-0.976, 0.976]) panel(wagon, frame, 0.035, 0.883, 0.035, d * 0.793, 3.821, z)
      }
      drum(wagon, frame, 'y', 0.45, 0.41, 0, 3.821, 0, 32)
      drum(wagon, steel, 'y', 0.49, 0.052, 0, 4.029, 0, 32)
    } else {
      const serial = lettering('A R  ' + (127 + i * 63), '#ffedd8')
      panel(wagon, paint, 2.651, 2.78, 9.473, 0, 2.524, 0, 0.055)
      panel(wagon, frame, 2.759, 0.13, 9.638, 0, 3.928, 0, 0.05)
      for (let k = -11; k <= 11; k++) panel(wagon, steel, 2.629, 0.029, 0.048, 0, 4, k * 0.415)
      for (const d of sides) {
        for (let k = -6; k <= 6; k++) panel(wagon, paint, 0.094, 2.711, 0.098, d * 1.349, 2.52, k * 0.764)
        panel(wagon, frame, 0.105, 2.617, 2.547, d * 1.356, 2.487, 0)
        panel(wagon, paint, 0.08, 2.534, 2.45, d * 1.395, 2.487, 0)
        for (let k = -5; k <= 5; k++)
          panel(wagon, paint, 0.041, 0.086, 2.356, d * 1.441, 2.491 + k * 0.212, 0)
        panel(wagon, steel, 0.054, 0.731, 0.05, d * 1.49, 2.112, 0.957)
        panel(wagon, frame, 0.067, 0.532, 1.276, d * 1.407, 3.311, -3.811)
        mesh(wagon, new T.PlaneGeometry(1.08, 0.26), serial, d * 1.446, 3.304, -3.811).rotation.y =
          (d * pi) / 2
        for (let k = -3; k <= 3; k++) panel(wagon, paint, 0.089, 2.69, 0.084, k * 0.379, 2.536, d * 4.756)
        if (i === 3) {
          drum(wagon, frame, 'z', 0.14, 0.112, d * 0.981, 1.39, -4.811)
          drum(wagon, tailLamp, 'z', 0.103, 0.045, d * 0.981, 1.39, -4.877)
        }
      }
    }
    for (const d of sides) {
      const z = tank ? 0 : 3.92
      for (const y of [1.354, 3.661])
        for (const t of sides)
          panel(wagon, frame, tank ? 0.64 : 0.174, 0.035, 0.045, d * (tank ? 1.155 : 1.395), y, z + t * 0.229)
      for (const t of sides) drum(wagon, steel, 'y', 0.025, 3.04, d * 1.465, 2.413, z + t * 0.229)
      for (let k = 0; k < 12; k++) panel(wagon, steel, 0.044, 0.038, 0.481, d * 1.465, 1.004 + k * 0.253, z)
    }
  }

  for (const { g, m } of parts(body)) mesh(train, g, m)
  function repeat(source: T.Group, poses: T.Matrix4[]) {
    return parts(source).map(({ g, m }) => {
      const instances = new T.InstancedMesh(g, m, poses.length)
      instances.castShadow = instances.receiveShadow = true
      poses.forEach((pose, i) => instances.setMatrixAt(i, pose))
      train.add(instances)
      return instances
    })
  }
  repeat(truck, truckPoses)
  const axles = repeat(wheels, axlePoses)
  const rotation = new T.Matrix4(),
    transform = new T.Matrix4()
  return (s: number, show: boolean) => {
    train.visible = show
    if (!show) return
    // All cars on this circular track share one rigid turn around the curve centre.
    train.rotation.y = s / R
    rotation.makeRotationX(spin(s))
    axlePoses.forEach((pose, i) => {
      transform.multiplyMatrices(pose, rotation)
      for (const axle of axles) axle.setMatrixAt(i, transform)
    })
    for (const axle of axles) axle.instanceMatrix.needsUpdate = true
  }
}
