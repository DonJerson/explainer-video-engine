import { R, smooth, spin } from './geometry.ts'

// Keep the witness, the traced circumference and the train's forward travel
// on a single clock. Distances are along the track centreline, in metres.
export const oneTurn = (2 * Math.PI) / spin(1)
export const arcSpan = 16
export const railDistance = (x: number, distance: number) => (distance * (R - x)) / R

export function wheelTravel(shot: 'outer' | 'inner' | 'proof' | 'revolve', u: number) {
  if (shot === 'revolve') {
    // Ease down from the fast tracking shot to one measured rotation.
    const f = (u - 0.32) / 0.54 - 0.9 * Math.max(0, 1 - u / 0.32) ** 2
    return { distance: -2 + oneTurn * f, progress: Math.max(0, Math.min(f, 1)) }
  }
  const progress = smooth(0, shot === 'proof' ? 0.82 : 0.84, u)
  const start = shot === 'proof' ? 0 : 1.46 + (shot === 'inner' ? oneTurn : 0)
  return { distance: start + oneTurn * progress, progress }
}
