// Keep editorial decisions on integer frames. Only the shutter samples use fractions.
export function timeline<Name extends string>(spec: {
  fps: number
  frames: number
  shots: Record<Name, number>
}) {
  const { fps, frames, shots } = spec
  const names = Object.keys(shots) as Name[]
  const cuts = names.map((key) => shots[key])
  if (
    !(fps > 0 && Number.isInteger(frames) && cuts[0] === 0) ||
    cuts.some((f, i) => !Number.isInteger(f) || f >= frames || (i && f <= cuts[i - 1]))
  )
    throw Error('Shots must start at frame zero and increase within the film')
  const at = (seconds: number) => {
    const frame = seconds * fps
    if (!(frame >= 0 && frame < frames)) throw RangeError('Outside film')
    const next = cuts.findIndex((f) => f > frame + 1e-7)
    const i = (next < 0 ? names.length : next) - 1
    const age = Math.max(0, frame - cuts[i])
    return { name: names[i], age: age / fps, u: age / ((cuts[i + 1] ?? frames) - cuts[i]) }
  }
  return { at, duration: frames / fps, fps, cuts: cuts.map((f) => f / fps) }
}

export interface Cue {
  text: string
  starts: number[]
  end: number
}

export function cueAt(cues: Cue[], seconds: number) {
  const cue = cues.find((c) => seconds >= c.starts[0] && seconds < c.end)
  if (!cue) return
  const next = cue.starts.findIndex((t) => t > seconds)
  const index = (next === -1 ? cue.starts.length : next) - 1
  return { cue, index, age: seconds - cue.starts[0] }
}
