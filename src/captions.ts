import { cueAt, type Cue } from './director'
import '@fontsource/montserrat/latin-900.css'

export const captionFont = '900 90px Montserrat'

// Draw after shutter integration. Paint the outline for the entire phrase first
// so a neighbouring word never covers a letter. All coordinates are 1080p.
export function captions(c: CanvasRenderingContext2D, cues: Cue[], t: number) {
  const active = cueAt(cues, t + 0.05)
  if (!active) return
  const { cue, age, index } = active
  c.save()
  c.font = captionFont
  const words = cue.text.split(' ')
  const widths = words.map((s) => c.measureText(s).width)
  const space = c.measureText(' ').width
  const span = widths.reduce((a, b) => a + b) + space * (words.length - 1)
  const size = Math.min(1, 922 / span) * (1 - 0.06 * Math.exp(-age * 26) * Math.cos(age * 42))
  c.translate(540, 1490)
  c.scale(size, size)
  c.lineJoin = 'round'
  c.lineWidth = 19
  c.strokeStyle = '#121215'
  c.shadowColor = '#090611aa'
  c.shadowBlur = c.canvas.width * 0.014
  c.shadowOffsetY = c.canvas.width * 0.008
  let x = -span / 2
  const positions = widths.map((width) => {
    const left = x
    x += width + space
    return left
  })
  words.forEach((s, i) => c.strokeText(s, positions[i], 0))
  c.shadowColor = 'transparent'
  words.forEach((s, i) => {
    c.fillStyle = i === index ? '#ffe421' : 'white'
    c.fillText(s, positions[i], 0)
  })
  c.restore()
}
