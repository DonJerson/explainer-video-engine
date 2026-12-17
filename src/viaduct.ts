import { T, box, block, mesh, group, material, texture, seeded, Batch, grain, type XYZ } from './kit'
import { strip } from './rail'
import { path, R, sides } from './geometry'
function masonry() {
  const map = texture(
    1024,
    (c, n, random) => {
      c.fillStyle = '#574c42'
      c.fillRect(0, 0, n, n)
      for (let row = 0; row < 24; row++) {
        const h = n / 24
        for (let i = -1; i < 12; i++) {
          const x = ((i + 0.5 * (row % 2)) * n) / 12,
            y = row * h,
            v = 125 + random() * 94
          c.fillStyle = 'rgb(' + [v, v * 0.91, v * 0.79].join(',') + ')'
          c.fillRect(x + 1, y + 1, n / 12 - 2, h - 2)
          c.fillStyle = 'rgba(255,235,200,.5)'
          c.fillRect(x + 2, y + 1, n / 12 - 3, 2)
          c.fillStyle = 'rgba(33,16,2,.26)'
          c.fillRect(x + 1, y + h - 4, n / 12 - 2, 4)
        }
      }
      for (let i = 0; i < 70000; i++) {
        c.fillStyle = random() > 0.45 ? 'rgba(50,29,6,.12)' : 'rgba(255,255,245,.13)'
        c.fillRect(random() * n, random() * n, random() * 9, random() * 6)
      }
    },
    [0.125, 0.125],
  )
  const m = material(0xeacba8, 0, 0.98, map)
  m.bumpMap = map
  m.bumpScale = 0.28
  return m
}
export function bridge(scene: T.Scene) {
  const ashlar = masonry(),
    sand = material(0xd8b896),
    cap = material(0xffe5be),
    dark = material(0x59504a),
    rust = material(0x463e38, 0.55)
  const foreground = group(scene),
    balusters = new Batch(box, rust),
    near = new Batch(box, rust),
    stones = new Batch(box, sand),
    rng = seeded(614)
  // Bend a real arch barrel around each span, using longitudinal distance as the local X axis.
  const pitch = 11,
    rad = 4.48,
    datum = -7.6,
    w = 2.03
  const profile = new T.Shape()
  profile.moveTo(-pitch / 2, -31)
  profile.lineTo(-rad, -31)
  profile.lineTo(-rad, datum)
  profile.absarc(0, datum, rad, Math.PI, 0, true)
  profile.lineTo(rad, -31)
  profile.lineTo(pitch / 2, -31)
  profile.lineTo(pitch / 2, -0.57)
  profile.lineTo(-pitch / 2, -0.57)
  profile.closePath()
  const source = new T.ExtrudeGeometry(profile, { depth: w * 2, bevelEnabled: false, curveSegments: 26 })
  for (let j = -5; j <= 5; j++) {
    const s = j * pitch,
      g = source.clone(),
      p = g.attributes.position
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i),
        y = p.getY(i),
        z = p.getZ(i)
      p.setXYZ(i, ...path(s + x, w - z, y))
    }
    g.computeVertexNormals()
    mesh(scene, g, ashlar)
    for (const d of sides) {
      for (let k = 0; k < 35; k++) {
        const angle = ((k + 0.5) / 35) * Math.PI,
          mid = k === 17,
          b = rad + (mid ? 0.41 : 0.31),
          u = s + b * Math.cos(angle)
        const scale = (R - d * w) / R
        const a = Math.atan2(Math.sin(angle), Math.cos(angle) * scale)
        stones.add(
          path(u, d * (w + 0.055), datum + b * Math.sin(angle)),
          [mid ? 0.32 : 0.18, mid ? 0.86 : 0.65, 0.421 * (1 - (d * w) / R)],
          u / R,
          mid ? 0xfff6da : [0xfbf0de, 0xd6c4aa, 0xfffaff, 0xebded2][Math.floor(rng() * 4)],
          Math.PI / 2 - a,
        )
      }
      if (j < 5) {
        const z = s + pitch / 2
        for (const [y, h, b, t] of [
          [-7.7, 0.36, 2.55, 0.58],
          [-8, 0.3, 2.32, 0.48],
          [-18, 19.8, 1.96, 0.17],
          [-2.03, 2.26, 0.81, 0.24],
        ]) {
          if (h < 10) stones.add(path(z, d * w, y), [t, h, b], z / R, 0xe2d0bd)
        }
      }
    }
  }
  for (const [y, h, x, m] of [
    [-0.63, 0.27, 2.27, cap],
    [-1.01, 0.19, 2.15, dark],
    [-0.49, 0.16, 2.2, sand],
  ] as const) {
    strip(
      scene,
      [
        [-x, y - h / 2],
        [-x, y + h / 2],
        [x, y + h / 2],
        [x, y - h / 2],
      ],
      m,
      -60.5,
      60.5,
    )
  }
  for (const d of sides) {
    const x = d * 2.04
    strip(
      scene,
      [
        [x - 0.123, -0.42],
        [x - 0.123, -0.21],
        [x + 0.123, -0.21],
        [x + 0.123, -0.42],
      ],
      cap,
      -60.5,
      60.5,
    )
    for (const y of [0.12, 0.52]) {
      strip(
        d < 0 ? foreground : scene,
        [
          [x - 0.024, y - 0.025],
          [x - 0.024, y + 0.025],
          [x + 0.024, y + 0.025],
          [x + 0.024, y - 0.025],
        ],
        rust,
        -60.5,
        60.5,
      )
    }
    for (let i = -44; i <= 44; i++) {
      const s = i * 1.36
      ;(d < 0 ? near : balusters).add(path(s, x, 0.16), [0.059, 0.76, 0.056], s / R)
      ;(d < 0 ? near : balusters).add(path(s, x, -0.193), [0.135, 0.075, 0.147], s / R)
    }
  }
  balusters.build(scene)
  near.build(foreground)
  stones.build(scene)
  return foreground
}
export function valley(scene: T.Scene) {
  const rand = seeded(140),
    sky = new T.Mesh(
      new T.SphereGeometry(420, 48, 32),
      new T.ShaderMaterial({
        side: T.BackSide,
        depthWrite: false,
        vertexShader:
          'varying vec3 v;void main(){v=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
        fragmentShader: `varying vec3 v;
    void main(){vec3 d=normalize(v); float t=smoothstep(-.04,.46,d.y);
    vec3 col=mix(vec3(1.96,1.18,.67),vec3(.12,.41,.86),pow(t,.52));
    float l=max(0.,dot(d,normalize(vec3(.85,.22,-.54))));
    gl_FragColor=vec4(col+vec3(1.,.7,.42)*(pow(l,20.)*.64+pow(l,1500.)*4.),1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }`,
      }),
    )
  scene.add(sky)
  scene.fog = new T.Fog(0xb1c4ce, 13, 112)
  // Rugged hillsides enclose a river ravine, with a second ridge beyond.
  const terrain = (x: number, z: number) => {
    const gap = Math.abs(z - 4 - 4 * Math.sin(x * 0.104))
    const h =
      Math.sin(0.31 * x + 0.16 * z) * 1.3 +
      Math.sin(0.49 * z - 0.32 * x) * 0.55 +
      Math.cos(0.138 * x + 0.308 * z) * 1.8 +
      Math.sin(0.073 * x - 0.052 * z) * 4 +
      Math.sin(0.64 * x) * Math.cos(0.81 * z) * 0.52
    return (
      -26 +
      Math.min(15, Math.max(0, gap - 5) * 0.53) +
      h * 0.94 +
      Math.max(0, Math.hypot(x - 22, z) - 49) *
        (0.266 + 0.061 * Math.sin(z * 0.14 + x * 0.11) + 0.046 * Math.cos(x * 0.22 - z * 0.04))
    )
  }
  const ground = new T.PlaneGeometry(300, 300, 205, 205)
  ground.rotateX(-Math.PI / 2)
  const p = ground.attributes.position,
    c = []
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i) + 22,
      z = p.getZ(i),
      y = terrain(x, z) + rand() * 0.52
    p.setXYZ(i, x, y, z)
    const color = new T.Color(
      y > 21 + rand() * 6 ? 0xe7e4da : y > 6 ? 0x5b686a : y < -19 ? 0x534e46 : 0x294332,
    )
    c.push(...color.multiplyScalar(0.58 + rand() * 0.58).toArray())
  }
  ground.setAttribute('color', new T.Float32BufferAttribute(c, 3))
  ground.computeVertexNormals()
  mesh(scene, ground, new T.MeshStandardMaterial({ flatShading: true, vertexColors: true }), 0, 0, 0, false)
  const river = material(0x155565, 0.18, 0.48, grain())
  river.map!.repeat.set(9, 19)
  block(scene, river, 254, 0.2, 210, 0, -21.3, 0)
  const pine = new Batch(new T.ConeGeometry(1, 1, 6), new T.MeshLambertMaterial({ flatShading: true }))
  for (let i = 0; i < 19400; i++) {
    const x = rand() * 125 - 43,
      z = rand() * 124 - 62,
      y = terrain(x, z),
      r = Math.hypot(x - R, z)
    if (y < -21 || y > 10 || Math.abs(r - R) < 3.15 || rand() > 0.9 + 0.1 * Math.cos(z * 0.52 + x * 0.28))
      continue
    const h = 2.2 + rand() * 4.7,
      w = h * (0.192 + rand() * 0.09),
      col = [0x132f2a, 0x193e36, 0x284533, 0x3a542c, 0x163831, 0x47572a][Math.floor(rand() * 6)]
    for (let j = 0; j < 4; j++)
      pine.add(
        [x, y + h * (0.24 + 0.179 * j), z],
        [w * (1 - 0.206 * j), h * (0.53 - 0.051 * j), w * (1 - 0.206 * j)],
        rand() * 3,
        new T.Color(col).multiplyScalar(0.34 + 0.26 * j).getHex(),
        (rand() - 0.5) * 0.21,
        (rand() - 0.5) * 0.21,
      )
  }
  pine.build(scene, false, false)
}
// Articulated vintage rail consist for the final wide reveal.
export function train(scene: T.Scene) {
  const coaches: T.Group[] = []
  const red = material(0xb32416, 0.36, 0.38),
    roof = material(0x2c393d, 0.47, 0.39),
    gold = material(0xe6b068, 0.47, 0.32)
  const cream = material(0xfad9a0, 0.23, 0.47),
    glass = material(0x142f3e, 0.58, 0.2),
    black = material(0x1c1f24, 0.6, 0.5)
  const lamp = new T.MeshBasicMaterial({ color: 0xfff4c6 })
  for (let j = 0; j < 5; j++) {
    const p = group(scene)
    coaches.push(p)
    const lead = j === 0
    block(p, black, 2.03, 0.4, 7.78, 0, 0.89)
    block(p, red, 2.26, 2.18, 7.41, 0, 2.1, 0, 0.14)
    block(p, lead ? red : cream, 2.29, 1.06, 7.36, 0, 2.55, 0, 0.11)
    block(p, roof, 2.37, 0.38, 7.55, 0, 3.24, 0, 0.172)
    block(p, gold, 2.31, 0.086, 7.45, 0, 1.73)
    for (const d of sides) {
      block(p, black, 1.83, 0.6, 1.96, 0, 0.52, 2.17 * d)
      for (const t of sides) {
        const wheel = mesh(
          p,
          new T.CylinderGeometry(0.435, 0.435, 1.76, 28),
          black,
          0,
          0.435,
          2.17 * d + t * 0.56,
        )
        wheel.rotation.z = Math.PI / 2
      }
      for (let i = 0; i < 9; i++) {
        const z = 3.06 - 0.765 * i
        block(p, lead && i > 1 && i < 7 ? roof : glass, 0.056, 0.786, 0.605, d * 1.137, 2.56, z, 0.024)
        if (lead && i > 1 && i < 7)
          for (let a = -2; a <= 2; a++) block(p, black, 0.08, 0.058, 0.61, d * 1.15, 2.56 + a * 0.139, z)
      }
      if (lead) {
        block(p, cream, 0.964, 0.87, 0.133, d * 0.51, 2.54, 3.678, 0.053)
        block(p, glass, 0.857, 0.746, 0.133, d * 0.51, 2.54, 3.708, 0.047)
        block(p, lamp, 0.284, 0.207, 0.1, d * 0.77, 1.48, 3.73, 0.04)
        block(p, black, 0.316, 0.25, 0.39, d * 0.74, 1, 3.8)
      }
    }
    if (lead) {
      block(p, roof, 1.72, 0.36, 3.65, 0, 3.48, -0.55, 0.1)
      for (let i = 0; i < 8; i++) block(p, black, 1.56, 0.08, 0.14, 0, 3.68, 0.84 - 0.4 * i)
      block(p, cream, 2.1, 0.158, 0.084, 0, 1.93, 3.706)
      block(p, lamp, 0.31, 0.18, 0.1, 0, 3.025, 3.768, 0.067)
    }
  }
  return (s: number, show: boolean) =>
    coaches.forEach((p, j) => {
      p.visible = show
      if (!show) return
      const z = s - j * 7.93 - 2.8
      p.position.set(...path(z, 0.103))
      p.rotation.y = z / R
    })
}
