import { overlay, type XY } from './overlay'
import type { T, XYZ } from './kit'

// Screen-space illustrations follow the current lens, but stay crisp after
// the shutter samples have been combined. All sizes are in portrait pixels.
export function traces(c: CanvasRenderingContext2D, camera: T.Camera) {
  const { project, line, dot } = overlay(c, camera)
  function stroke(p: XY[], color: string, width: number) {
    c.save()
    c.shadowColor = '#11132388'
    c.shadowBlur = c.canvas.width * 0.008
    line(p, '#1c172385', width + 8)
    c.shadowColor = color
    c.shadowBlur = c.canvas.width * 0.017
    line(p, color, width)
    c.shadowColor = 'transparent'
    line(p, '#fffde4b0', width * 0.19)
    c.restore()
  }
  function trace(point: (u: number) => XYZ, progress: number, color: string, width = 24) {
    if (progress <= 0) return
    const n = Math.max(1, Math.ceil(progress * 100))
    const points = Array.from({ length: n + 1 }, (_, i) => project(point((i * progress) / n)))
    stroke(points, color, width)
    dot(points[0], color, width * 0.55)
    dot(points[n], color, width * 0.78)
  }
  function measure(text: string, [x, y]: XY, color: string, size: number) {
    c.save()
    c.textAlign = 'center'
    c.textBaseline = 'middle'
    c.font = '900 ' + size + 'px Montserrat'
    c.lineJoin = 'round'
    c.lineWidth = size * 0.21
    c.strokeStyle = '#13131b'
    c.shadowColor = '#13131bb0'
    c.shadowBlur = c.canvas.width * 0.007
    c.shadowOffsetY = c.canvas.width * 0.006
    c.strokeText(text, x, y)
    c.shadowColor = 'transparent'
    c.fillStyle = color
    c.fillText(text, x, y)
    c.restore()
  }
  return { project, line, dot, trace, stroke, measure }
}
