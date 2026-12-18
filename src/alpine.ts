import { T, Batch, box, seeded, texture, mesh, type XYZ } from './kit'
import { R, path, smooth } from './geometry'

const turn = Math.PI * 2
// Match createStage's directional key for the sky and the baked foliage shadows.
const sun = new T.Vector3(-41, 42, 17).normalize()
const shadeDir = new T.Vector2(-sun.x, -sun.z).normalize()

// Far from the camera the sky gradient and cloud colors include their own aerial perspective.
function sky(scene: T.Scene) {
  const dome = new T.ShaderMaterial({
    side: T.BackSide,
    depthWrite: false,
    uniforms: { sun: { value: sun } },
    vertexShader: `
      varying vec3 ray;
      void main() {
        ray = position;
        gl_Position = projectionMatrix * vec4(mat3(viewMatrix) * position, 1.);
      }`,
    fragmentShader: `
      varying vec3 ray;
      uniform vec3 sun;
      void main(){
        vec3 d = normalize(ray);
        float blue = pow(smoothstep(.0, .66, d.y), .18);
        vec3 color = mix(vec3(.56,1.22,1.86), vec3(.007,.16,.55), blue);
        float l = max(0., dot(sun,d));
        color += vec3(1.,.82,.61) * (.22*pow(l,12.) + .7*pow(l,240.) + 16.*pow(l,13000.));
        gl_FragColor = vec4(color,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  })
  const background = mesh(scene, new T.SphereGeometry(400, 32, 16), dome, 0, 0, 0, false)
  background.frustumCulled = false
  background.renderOrder = -1

  const clouds = new Batch(
    new T.SphereGeometry(1, 16, 11),
    new T.ShaderMaterial({
      uniforms: { sun: { value: sun } },
      vertexShader: `
        varying vec3 n;
        varying float height;
        void main(){
          mat3 axes = mat3(instanceMatrix);
          n = axes * (normal / vec3(dot(axes[0],axes[0]),dot(axes[1],axes[1]),dot(axes[2],axes[2])));
          // Approximate occlusion near the dark, nearly flat base of each cloud.
          height = position.y * .49 + instanceColor.r;
          vec3 pos = position;
          if (pos.y < .0) pos.y *= .73;
          pos *= 1. + .048 * cos(dot(position, vec3(5., 7., -3.)));
          pos.y += .075*sin(pos.x*4. + pos.z*6.);
          gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(pos,1.);
        }`,
      fragmentShader: `
        uniform vec3 sun;
        varying vec3 n;
        varying float height;
        void main(){
          float light = dot(normalize(n),sun);
          float top = smoothstep(.12, 1.38, height + light*.34);
          vec3 color = mix(vec3(.402,.516,.694), vec3(3.11,2.84,2.62), top);
          gl_FragColor = vec4(color,1.);
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
        }`,
    }),
  )
  const rand = seeded(763)
  for (let i = 0; i < 19; i++) {
    const a = ((i + rand()) * turn) / 19
    const y = 44 + rand() ** 1.6 * 124
    const width = 15 + rand() * 23
    for (let j = 0; j < 9; j++) {
      const x = 2 * (j / 8) - 1
      const h = width * (1.38 - x * x) * (0.21 + rand() * 0.31)
      const b = a + (x * width) / 220
      const d = 225 + rand() * 15
      clouds.add(
        [R - d * Math.cos(b), y + h * 0.49, d * Math.sin(b)],
        [8 + h * 0.2, h, 4 + rand() * 7 + h * 0.4],
        b,
        new T.Color().setScalar(0.4 + (h / width) * 0.79).getHex(),
      )
    }
  }
  clouds.build(scene, false, false)
}

// Continuous rings provide a seamless horizon and dense sampling along the ballast edge.
function rings(radii: number[], segments: number, vertex: (r: number, a: number) => [XYZ, T.Color]) {
  const points: number[] = [],
    colors: number[] = [],
    uv: number[] = [],
    indices: number[] = []
  for (const r of radii) {
    for (let i = 0; i < segments; i++) {
      const [p, c] = vertex(r, (i * turn) / segments)
      const id = points.length / 3
      points.push(...p)
      uv.push(p[0] / 4, p[2] / 4)
      colors.push(...c.toArray())
      if (id >= segments) {
        const next = id + (i === segments - 1 ? 1 - segments : 1)
        indices.push(id - segments, id, next, next, next - segments, id - segments)
      }
    }
  }
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.Float32BufferAttribute(points, 3))
  g.setAttribute('uv', new T.Float32BufferAttribute(uv, 2))
  g.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  g.setIndex(indices)
  g.computeVertexNormals()
  return g
}

function mountains(scene: T.Scene) {
  const rand = seeded(552)
  const heights = [0, 13, 18, 24, 29, 24, 13, 24, 32, 40, 47, 54, 50, 36, 26, 44, 55, 62, 73, 60]
  const geometry = rings(
    heights.map((_, i) => i),
    550,
    (i, a) => {
      const r = 67 + i * 8 + 6 * Math.sin(7 * a + i * 0.5) + rand() * 3
      const u = a + i * 0.006
      const ridge =
        0.76 +
        0.13 * Math.sin(u * 13 + i * 0.16) +
        0.13 * Math.cos(23 * u) +
        0.054 * Math.sin(39 * u) +
        0.034 * Math.cos(83 * u) +
        0.059 * rand()
      const y = heights[i] * ridge * 0.64 - (i === 0 ? 3 : 0)
      const snow = smooth(20, 26, y + Math.sin(43 * a) * 2 + 6 * rand())
      const c = new T.Color(0x416165)
        .lerp(new T.Color(0x536783), smooth(14, 34, y))
        .lerp(new T.Color(0xfffcf4), snow)
      return [[R - Math.cos(a) * r, y, r * Math.sin(a)], c]
    },
  )
  const mat = new T.MeshLambertMaterial({
    flatShading: true,
    vertexColors: true,
    fog: false,
    side: T.DoubleSide,
  })
  // A separate falloff keeps snow visible beyond the denser forest fog.
  mat.onBeforeCompile = (shader) => {
    shader.fragmentShader = shader.fragmentShader.replace(
      '#include <opaque_fragment>',
      `
      float air = smoothstep(67., 210., length(vViewPosition));
      outgoingLight = mix(outgoingLight, vec3(.46,.77,1.14), .17 + .45*air);
      #include <opaque_fragment>`,
    )
  }
  const ridge = mesh(scene, geometry, mat, 0, 0, 0, false)
  ridge.receiveShadow = false
}

const groundY = (r: number, a: number) => {
  const d = Math.abs(r - R)
  return (
    -0.53 +
    smooth(2.5, 15, d) *
      smooth(0, 5, r) *
      (0.85 + 0.42 * Math.sin(6 * a + r * 0.4) + 0.38 * Math.cos(9 * a + r * 0.35)) +
    smooth(36, 78, r) * (5 + 3 * Math.cos(7 * a + 0.23 * r) + 2 * Math.sin(13 * a))
  )
}

interface Shadow {
  x: number
  z: number
  width: number
  height: number
}

function meadow(scene: T.Scene, shadows: Shadow[]) {
  const rand = seeded(7484)
  const dirt = new T.Color(0xb88959)
  // World radius R is the track center. Keep its ballast on a flat -0.53 m bed.
  const skirt = rings(
    [
      0, 3, 6, 8, 10, 12, 14, 16, 17, 18, 19, 20, 21, 22, 22.5, 23, 23.5, 24, 26, 28, 28.5, 29, 29.5, 30, 31,
      32, 33, 34, 35, 36, 37, 38, 40, 42, 45, 48, 52, 57, 62, 68, 74, 81,
    ],
    374,
    (r, a) => {
      const y = groundY(r, a)
      const x = R - r * Math.cos(a),
        z = r * Math.sin(a)
      const d = Math.abs(r - R)
      const grass = new T.Color(0x507625).lerp(
        new T.Color(0x8bad36),
        0.47 + 0.24 * Math.sin(0.73 * x + 0.33 * z) + 0.15 * Math.cos(1.16 * z - x) + rand() * 0.12,
      )
      const verge = d + 0.49 * Math.sin(11 * a + r * 0.15) + 0.39 * rand() + 0.12 * Math.sin(49 * a)
      const c = grass
        .lerp(dirt, 1 - smooth(2.8, 3.64, verge))
        .multiplyScalar((0.75 + 0.35 * rand()) * (1 - 0.61 * smooth(9, 17, d)))
      // Bind contact shadows to the ground, even when the moving shadow
      // camera covers only the wheelset. Project each crown along the sun.
      let shade = 0
      if (d > 4) {
        for (const tree of shadows) {
          const dx = x - tree.x,
            dz = z - tree.z
          if (Math.abs(dx) > 12 || Math.abs(dz) > 8) continue
          const along = (shadeDir.x * dx + shadeDir.y * dz) / tree.height
          const across = (shadeDir.x * dz - shadeDir.y * dx) / tree.width
          shade = Math.max(shade, 1 - (along - 0.38) ** 2 * 2.7 - across ** 2 * 0.58)
        }
      }
      return [[x, y, z], c.multiplyScalar(1 - shade * 0.78)]
    },
  )
  const grain = texture(512, (c, n, r) => {
    c.fillStyle = '#dfdfdf'
    c.fillRect(0, 0, n, n)
    for (let i = 0; i < 36000; i++) {
      c.fillStyle = r() < 0.5 ? 'rgba(23,19,15,.18)' : 'rgba(255,255,255,.58)'
      c.fillRect(r() * n, r() * n, 1 + r() * 3, 1 + r() * 3)
    }
  })
  mesh(scene, skirt, new T.MeshLambertMaterial({ vertexColors: true, map: grain }), 0, 0, 0, false)
}

// Irregular whorls of branches. Bake the self-shadow under each higher tier into
// the vertex colors so hundreds of trees cost two draws in the color pass.
function fir(layers: number, tips: number) {
  const rand = seeded(910)
  const p: number[] = [],
    colors: number[] = []
  for (let j = 0; j < layers; j++) {
    const k = j / layers
    const phase = rand() * turn
    const y = 0.115 + k * 0.826
    const branch: XYZ[] = []
    for (let i = 0; i < tips; i++) {
      const r = (0.75 + rand() * 0.33) * (1 - 0.86 * k) * (i % 2 ? 1 : 0.51)
      const a = (i * turn) / tips + phase
      branch.push([r * Math.sin(a), y + rand() * 0.084 + (i % 2 ? 0 : 0.041), r * Math.cos(a)])
    }
    for (let i = 0; i < tips; i++) {
      const peak = Math.min(1, y + 1.45 / layers + 0.17 - 0.09 * k)
      p.push(...branch[i], ...branch[(i + 1) % tips], 0, peak, 0)
      const c = (0.77 + 0.75 * k) * (0.76 + rand() * 0.6)
      const dim = j === layers - 1 ? 1.17 : 0.11
      colors.push(c, c, c, c, c, c, dim * c, dim * c, dim * c)
    }
  }
  const geometry = new T.BufferGeometry()
  geometry.setAttribute('position', new T.Float32BufferAttribute(p, 3))
  geometry.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  geometry.computeVertexNormals()
  return geometry
}

function forest(scene: T.Scene) {
  const rand = seeded(4179)
  const leaves = new T.MeshLambertMaterial({ side: T.DoubleSide, vertexColors: true })
  const near = new Batch(fir(10, 20), leaves),
    far = new Batch(fir(6, 8), leaves)
  const trunks = new Batch(
    new T.CylinderGeometry(0.045, 0.095, 0.58, 5, 1, true),
    new T.MeshLambertMaterial({ color: 0x463423 }),
  )
  const shadows: Shadow[] = []
  for (let i = 0; i < 1630; i++) {
    const a = rand() * turn
    const r = i < 57 ? rand() ** 0.5 * (R - 10.5) : R + 10 + rand() * 32
    const close = r < 44
    if (r > 36 && r < 42.5 + Math.sin(a * 11) * 4 && rand() > 0.08) continue
    const x = R - Math.cos(a) * r
    const y = groundY(r, a) - 0.18
    const z = Math.sin(a) * r
    const h = (r < R ? 2.9 : 3.1) + rand() ** 1.5 * (r < R ? 3.1 : 4.8)
    const w = h * (0.154 + rand() * 0.064)
    const color = [0x285744, 0x29583b, 0x387139, 0x365934, 0x20563e, 0x496f2b][Math.floor(rand() * 6)]
    const crowns = close ? near : far
    crowns.add([x, y, z], [w, h, w], a, color, 0.06 * (rand() - 0.5), 0.07 * (rand() - 0.5))
    trunks.add([x, y + 0.25 * h, z], [w, h, w])
    if (close) shadows.push({ x, z, height: h, width: w })
  }
  near.build(scene, false, false)
  far.build(scene, false, false)
  trunks.build(scene, false, false)
  return shadows
}

function verge(scene: T.Scene, shadows: Shadow[]) {
  const rand = seeded(2891)
  const points: number[] = [],
    colors: number[] = []
  for (let i = 0; i < 7; i++) {
    const x = rand() - 0.5,
      z = rand() - 0.5
    points.push(x - 0.09, 0, z + 0.067, x + 0.09, 0, z - 0.067, x * 1.7, 0.45 + rand() * 0.59, z * 1.8)
    colors.push(0.32, 0.37, 0.28, 0.4, 0.44, 0.29, 1.35, 1.26, 0.85)
  }
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.Float32BufferAttribute(points, 3))
  g.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  const clumps = new Batch(g, new T.MeshBasicMaterial({ side: T.DoubleSide, vertexColors: true }))
  const flowers = new Batch(new T.IcosahedronGeometry(1), new T.MeshLambertMaterial())
  for (let i = 0; i < 1690; i++) {
    const a = turn * rand(),
      r = R + (i % 2 ? 1 : -1) * (3.18 + rand() * 8)
    const h = 0.073 + 0.197 * rand()
    for (let j = 0; j < 7; j++) {
      const q = r + rand() * 0.9,
        b = a + rand() * 0.049
      const x = R - Math.cos(b) * q,
        y = groundY(q, b) - 0.026,
        z = q * Math.sin(b)
      const color = [0x93af39, 0x688b2b, 0x7ca737, 0xb6bc33][Math.floor(rand() * 4)]
      clumps.add([x, y, z], [h, h, h], turn * rand(), color)
      if (i % 12 === 0)
        flowers.add([x, y + 0.81 * h, z], [0.035, 0.025, 0.034], b, i % 24 ? 0xffb416 : 0xfff6d7)
    }
  }
  clumps.build(scene, false, false)
  flowers.build(scene, false, false)

  // Stagger low groups of broadleaf shrubs between the verge and the tree line.
  const leaves = new T.IcosahedronGeometry(1, 1)
  const palette: number[] = []
  const vertices = leaves.attributes.position
  for (let i = 0; i < vertices.count; i++) {
    const y = vertices.getY(i)
    const j = 0.67 + 0.5 * y
    palette.push(j * j, j, j)
  }
  leaves.setAttribute('color', new T.Float32BufferAttribute(palette, 3))
  const shrubs = new Batch(leaves, new T.MeshLambertMaterial({ vertexColors: true, flatShading: true }))
  for (let i = 0; i < 96; i++) {
    const a = turn * rand(),
      r = R + (i % 2 ? 1 : -1) * (5.2 + rand() * 6.3)
    const x = R - Math.cos(a) * r,
      y = groundY(r, a),
      z = r * Math.sin(a)
    const w = 0.14 + rand() * 0.37
    const col = new T.Color(i % 3 ? 0x49722b : 0x738e34)
    for (let j = 0; j < 5; j++) {
      const t = (j * turn) / 5 + rand() * 0.31,
        h = j ? w * (0.4 + rand() * 0.65) : 1.39 * w
      const tint = col
        .clone()
        .multiplyScalar(h / w)
        .getHex()
      shrubs.add(
        [x + w * Math.sin(t), y + 0.2 * h, z + w * Math.cos(t)],
        [0.86 * w, h, 0.74 * w],
        t,
        tint,
        0.3 - rand() * 0.6,
      )
    }
    shadows.push({ x, z, width: w * 2.22, height: w * 3.36 })
  }
  shrubs.build(scene, false, false)
}

function telegraph(scene: T.Scene) {
  const poles = new Batch(box, new T.MeshLambertMaterial())
  const wires = new Batch(
    new T.CylinderGeometry(0.014, 0.014, 1, 5, 1, true),
    new T.MeshBasicMaterial({ color: 0x303339 }),
  )
  const pitch = (turn * R) / 15
  const y = (s: number) => groundY(R + 11, s / R) + 5.3
  for (let i = 0; i < 15; i++) {
    const s = (i + 0.35) * pitch
    poles.add(path(s, -11, y(s) - 3), [0.18, 6.2, 0.18], s / R, 0x795339)
    poles.add(path(s, -11, y(s) - 0.21), [2.05, 0.12, 0.12], s / R, 0x7b5230)
    for (const side of [-1, 1]) {
      const x = -11 + side * 0.86
      poles.add(path(s, x, y(s) - 0.05), [0.125, 0.22, 0.125], s / R, 0x758588)
      const start = new T.Vector3(...path(s, x, y(s)))
      const end = new T.Vector3(...path(s + pitch, x, y(s + pitch)))
      let last = start
      for (let j = 1; j <= 8; j++) {
        const point = start.clone().lerp(end, j / 8)
        point.y -= 0.45 * Math.sin((j * Math.PI) / 8)
        const diff = point.clone().sub(last)
        const mid = point.clone().lerp(last, 0.5)
        wires.add(
          mid.toArray(),
          [1, diff.length(), 1],
          Math.atan2(diff.x, diff.z),
          0xffffff,
          Math.acos(diff.y / diff.length()),
        )
        last = point
      }
    }
  }
  poles.build(scene, false, false)
  wires.build(scene, false, false)
}

export function alpine(scene: T.Scene) {
  scene.fog = new T.FogExp2(0xb3d3e3, 0.0085)
  sky(scene)
  mountains(scene)
  const shadows = forest(scene)
  verge(scene, shadows)
  meadow(scene, shadows)
  telegraph(scene)
}
