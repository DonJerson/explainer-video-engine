import { T, type XYZ } from './kit'
export type XY = [number, number]
export function overlay(c: CanvasRenderingContext2D, camera: T.Camera) {
  const white = '#fff9e9'
  function project(p: XYZ): [number, number] {
    const v = new T.Vector3(...p).project(camera)
    return [(1 + v.x) * 540, (1 - v.y) * 960]
  }

  function line(pts: XY[], color: string, w = 5) {
    c.beginPath()
    pts.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y)))
    c.lineJoin = 'round'
    c.lineCap = 'round'
    c.strokeStyle = color
    c.lineWidth = w
    c.stroke()
  }
  function dot([x, y]: XY, color: string, r = 13) {
    c.beginPath()
    c.arc(x, y, r, 0, Math.PI * 2)
    c.fillStyle = color
    c.fill()
    c.strokeStyle = '#fff9ec'
    c.lineWidth = 4
    c.stroke()
  }
  function type(
    txt: string,
    x: number,
    y: number,
    size: number,
    color = white,
    mono = false,
    align: CanvasTextAlign = 'left',
  ) {
    c.font = mono ? '500 ' + size + 'px "IBM Plex Mono"' : '800 ' + size + 'px "Barlow Condensed"'
    c.textAlign = align
    c.fillStyle = color
    c.fillText(txt, x, y)
  }
  function tag(txt: string, x: number, y: number, color: string, size = 38) {
    c.font = '500 ' + size + 'px "IBM Plex Mono"'
    const w = c.measureText(txt).width + 44
    c.fillStyle = '#0a1821f5'
    c.fillRect(x - w / 2, y - 45, w, 66)
    type(txt, x, y, size, color, true, 'center')
  }

  return { project, line, dot, type, tag }
}
