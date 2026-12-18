import type { TurnFrame } from './turn'
import type { T } from './kit'
import { G, path, sides, smooth, slope, spin, tread } from './geometry'
import { arcSpan, oneTurn, railDistance } from './travel'
import { traces } from './traces'

const amber = '#ff9d17',
  ice = '#3bf5ff',
  yellow = '#ffe32a'
const tau = 2 * Math.PI

export function markTurn(c: CanvasRenderingContext2D, camera: T.Camera) {
  const { project, line, dot, measure, trace, stroke } = traces(c, camera)
  return ({ name, u, s, at, contact, progress }: TurnFrame) => {
    c.save()
    const { roll, height, offset } = contact
    const cos = Math.cos(roll),
      sin = Math.sin(roll)
    // Wheel-local coordinates. Rotating the witness with the tread keeps
    // the two axle ends in phase, even when the camera moves across them.
    const local = (x: number, y: number, z: number) =>
      at(x * cos - y * sin - offset, height + x * sin + y * cos, z)
    if (name === 'locked') {
      const pulse = smooth(0.2, 0.36, u) * (1 - smooth(0.85, 1, u))
      c.globalAlpha = pulse
      const len = 0.55 * smooth(0.2, 0.43, u)
      stroke([project(local(-len, 0, 0.09)), project(local(len, 0, 0.09))], yellow, 43)
      for (const d of sides) {
        const phase = spin(s)
        dot(project(local(d * G, 0.51 * Math.cos(phase), 0.51 * Math.sin(phase))), yellow, 22)
      }
    }
    if (name === 'paths') {
      const reveal = smooth(0.08, 0.59, u)
      for (const d of sides) {
        const color = d === -1 ? amber : ice
        trace((f) => path(s + arcSpan * (f - 0.6), d * G, 0.025), reveal, color, 36)
        const [x, y] = project(path(s, d * G, 0))
        c.globalAlpha = smooth(0.51, 0.62, u)
        measure(railDistance(d * G, arcSpan).toFixed(2) + ' m', [x + d * 202, y], color, 61)
        c.globalAlpha = 1
      }
    }
    if (name === 'taper') {
      // The projected face edge is a straight conical generator.
      const edge = (x: number) => local(-G + x, -(tread + x * slope), 0)
      trace((f) => edge(-0.103 + f * 0.206), smooth(0.12, 0.59, u), yellow, 22)
      c.globalAlpha = smooth(0.43, 0.68, u)
      const [x, y] = project(edge(-0.103))
      const [right] = project(edge(0.103))
      c.setLineDash([16, 12])
      line(
        [
          [x, y],
          [right, y],
        ],
        'white',
        7,
      )
      c.setLineDash([])
      measure('Slope exaggerated', [540, 390], '#fff8e9', 58)
    }
    if (name === 'shift') {
      c.globalAlpha = smooth(0.12, 0.36, u) * (1 - smooth(0.86, 1, u))
      const [x, y] = project(at(0.1 - 0.26 * smooth(0.3, 0.83, u), 1.36, 0))
      c.translate(x, y)
      c.beginPath()
      c.moveTo(-185, 0)
      for (const [a, b] of [
        [-53, -98],
        [-53, -39],
        [174, -39],
        [174, 39],
        [-53, 39],
        [-53, 98],
      ])
        c.lineTo(a, b)
      c.closePath()
      c.lineWidth = 12
      c.lineJoin = 'round'
      c.strokeStyle = '#19101c'
      c.stroke()
      c.fillStyle = yellow
      c.fill()
    }
    if (name === 'outer' || name === 'inner' || name === 'revolve') {
      const outer = name !== 'inner'
      const p = outer ? contact.outer : contact.inner
      const color = outer ? amber : ice
      const intro = name === 'revolve'

      const circle = (f: number) => local(p.u, -p.radius * Math.cos(tau * f), -p.radius * Math.sin(tau * f))
      if (!intro) {
        c.globalAlpha = smooth(0, 0.18, u)
        const center = project(local(p.u, 0, 0))
        stroke([center, project(circle(progress))], color, 12)
        dot(center, color, 16)
      }
      trace(circle, progress, color, 26)
      if (!intro) {
        c.globalAlpha = smooth(0.56, 0.77, u)
        measure((tau * p.radius).toFixed(2) + ' m', [540, 357], color, 98)
      }
    }
    if (name === 'proof') {
      for (const d of sides) {
        const { x, radius } = d === -1 ? contact.outer : contact.inner
        const color = d === -1 ? amber : ice
        trace((f) => path(f * oneTurn, x, 0), progress, color, 28)
        c.globalAlpha = smooth(0.26, 0.53, u)
        measure((tau * radius).toFixed(2) + ' m', [540 + d * 237, 302], color, 80)
        c.globalAlpha = 1
      }
    }
    c.restore()
  }
}
