import { overlay, type XY } from './overlay'
import { mountPlayer } from './player'
import '@fontsource/barlow-condensed/latin-800.css'
import '@fontsource/ibm-plex-mono/latin-500.css'
import { T, createStage, group, type XYZ } from './kit'
import { G, R, running, path, spin, smooth, pose, sides } from './geometry'
import { wheelset, rails } from './rail'
import { bridge, valley, train } from './viaduct'
import shots from '../docs/master.json'
const params = new URLSearchParams(location.search),
  width = Number(params.get('width') || 540),
  height = (width * 16) / 9
const out = document.querySelector('canvas')!,
  c = out.getContext('2d', { alpha: false })!
out.width = width
out.height = height
c.scale(width / 1080, width / 1080)
const { scene, camera, light, frame, renderer } = createStage(width, height)
valley(scene)
const railing = bridge(scene)
const rockCount = rails(scene),
  consist = train(scene)
const base = group(scene),
  { tilt, axle } = wheelset(base)
const { line, dot, type, tag, project } = overlay(c, camera)
const orange = '#ff913e',
  blue = '#5de0ee',
  white = '#fff9e9'
const shotAt = (t: number) => shots.findIndex((a) => t < a.start + a.duration)
function shot(t: number) {
  const index = shotAt(t),
    u = (t - shots[index].start) / shots[index].duration
  const wide = t >= 8.5,
    shift = smooth(5.16, 6.38, t)
  const s = t < 4.8 ? -17 + 6 * t : t < 8.5 ? 11.8 + 0.74 * (t - 4.8) : 14.538 + 7 * (t - 8.5)
  const at = (x: number, y: number, z: number): XYZ => {
    const a = s / R
    const q = path(s, x, y)
    return [q[0] + z * Math.sin(a), y, q[2] + z * Math.cos(a)]
  }
  const state = t < 4.8 ? running : pose(running.offset * shift)
  base.position.set(...path(s))
  base.rotation.y = s / R
  base.visible = !wide
  tilt.position.set(-state.offset, state.height, 0)
  tilt.rotation.z = state.roll
  axle.rotation.x = spin(s)
  consist(s, wide)
  railing.visible = index !== 3 || wide
  light(at(0, wide ? -3 : 0, wide ? -5 : 0), wide ? 28 : index === 1 ? 9 : index === 0 ? 3.2 : 1.85)
  if (index === 0) frame(at(-1.75 + 1.37 * u, 1.27 - 0.52 * u, 4.83 + 0.37 * u), at(-0.1, 0.45, 0), 47)
  if (index === 1) frame(at(-1.18 + u, 16.3 + 3.5 * u, 3 - 2.4 * u), at(0, 0, -2.12 - 1.02 * u), 47)
  if (index === 2) frame(at(-0.758, 0.152, 1.62), at(-0.76, 0.138, 0), 34 - 2 * u)
  if (index === 3 && !wide)
    frame(at(-3.19 - 0.6 * u, 0.67 + 0.37 * u, 0.35 - 0.6 * u), at(-0.77, 0.602, 0), 49)
  if (wide) {
    const f = (t - 8.5) / 1.5
    frame(at(-20 - 8 * f, 3.4 + 4 * f, 22 - 6 * f), at(0, -2.65, -4), 52)
  }
  return { at, s, state, shift, index, u, wide, t }
}
type View = ReturnType<typeof shot>
function annotate(v: View) {
  const { index, u, t, s, at, state, wide } = v
  c.save()
  c.globalAlpha = wide ? 0.16 : 1
  const fade = c.createLinearGradient(0, 0, 0, 1920)
  fade.addColorStop(0, '#061424e6')
  fade.addColorStop(0.19, '#07172abb')
  fade.addColorStop(0.355, '#0a152200')
  fade.addColorStop(0.69, '#08172600')
  fade.addColorStop(1, '#05101da1')
  c.fillStyle = fade
  c.fillRect(0, 0, 1080, 1920)
  c.globalAlpha = 1
  if (index === 1) {
    for (const d of sides) {
      const col = d < 0 ? orange : blue
      const length = Math.min(6, 6 * u * 2.6)
      if (length < 0.15) continue
      const pts = Array.from({ length: 80 }, (_, i) =>
        project(path(s - 0.44 - (i * length) / 79, d * G, 0.018)),
      )
      c.shadowColor = col
      c.shadowBlur = width * 0.018
      line(pts, col, 25)
      c.shadowBlur = 0
      line(pts, white, 4)
      const [x, y] = pts[0]
      dot([x, y], col)
      line(
        [
          [x, y],
          [x + d * 130, y + 121],
        ],
        col,
        5,
      )
      tag(d < 0 ? 'OUTER' : 'INNER', x + d * 130, y + 169, col, 36)
      if (length >= 6) tag((length * (1 - (d * G) / R)).toFixed(2) + ' m', x + d * 130, y + 235, white, 38)
    }
  }
  if (index === 0) {
    const a = project(at(-state.offset, state.height, 0))
    const k = smooth(0.03, 0.25, u)
    c.globalAlpha = k
    line([a, [a[0], a[1] + 245], [a[0] + 52, a[1] + 297]], white, 4)
    dot(a, orange)
    tag('RIGID AXLE', a[0] + 85, a[1] + 327, orange)
    c.globalAlpha = 1
  }
  if (index === 2) {
    const { outer: o } = state
    const p = project(at(o.x, o.y, 0.021))
    const loc = (x: number): XY =>
      project(
        at(
          x * Math.cos(state.roll) + (o.radius + 0.25 * (x - o.u)) * Math.sin(state.roll) - state.offset,
          state.height + x * Math.sin(state.roll) - (o.radius + 0.25 * (x - o.u)) * Math.cos(state.roll),
          0.035,
        ),
      )
    line([loc(-G - 0.104), loc(-G + 0.104)], orange, 10)
    dot(p, orange, 17)
    line([p, [p[0] + 75, p[1] + 116], [p[0] + 147, p[1] + 116]], white, 4)
    tag('CONTACT', p[0] + 144, p[1] + 173, white, 33)
    const a = project(at(-G - state.offset, 0.244, 0.481))
    c.shadowColor = '#341f0b'
    c.shadowBlur = width * 0.013
    line(
      [
        [a[0] + 96, a[1]],
        [a[0] - 96, a[1]],
      ],
      orange,
      14,
    )
    line(
      [
        [a[0] - 58, a[1] - 33],
        [a[0] - 96, a[1]],
        [a[0] - 58, a[1] + 33],
      ],
      orange,
      14,
    )
  }
  if (index === 3 && !wide) {
    const { outer: o } = state
    const center = project(
      at(o.u * Math.cos(state.roll) - state.offset, state.height + o.u * Math.sin(state.roll), 0),
    )
    const end = project(at(o.x, o.y, 0))
    const pts = Array.from({ length: 121 }, (_, i) => {
      const angle = ((2 * Math.PI * i) / 120) * smooth(7, 7.7, t),
        y = -o.radius * Math.cos(angle)
      return project(
        at(
          o.u * Math.cos(state.roll) - y * Math.sin(state.roll) - state.offset,
          state.height + o.u * Math.sin(state.roll) + y * Math.cos(state.roll),
          o.radius * Math.sin(angle),
        ),
      )
    })
    c.shadowColor = '#341f0b'
    c.shadowBlur = width * 0.009
    line(pts, orange, 9)
    line([center, end], white, 6)
    dot(center, orange)
    dot(end, orange)
    tag('RADIUS', center[0] + 110, (center[1] + end[1]) / 2, orange, 33)
  }
  const titles = [
    ['ONE AXLE', 'SAME RPM'],
    ['OUTER RAIL', 'LONGER PATH'],
    ['TAPERED', 'TREAD'],
    ['LARGER', 'ROLLING RADIUS'],
  ]
  const [a, b] = titles[index]
  if (wide) c.globalAlpha = 0
  c.fillStyle = orange
  c.fillRect(67, 138, 54, 8)
  type('RAIL GEOMETRY   /   0' + (index + 1), 145, 153, 32, white, true)
  type(a, 63, 303, 152, white)
  type(b, 63, 440, index === 3 ? 121 : 146, orange)
  if (index === 2) tag('TAPER EXAGGERATED', 258, 523, white, 29)
  c.restore()
}

await mountPlayer({
  canvas: out,
  context: c,
  renderer,
  renderAt: shot,
  labels: annotate,
  fps: 30,
  duration: 10,
  cuts: [...shots.map((s) => s.start), 8.5],
  soundtrack: '/mix.wav',
  stats: { rockCount },
})
