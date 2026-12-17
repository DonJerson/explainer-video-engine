// Metres. Track centreline turns toward +X. -X is the outside rail.
export const R = 26,
  G = 0.76,
  tread = 0.525,
  slope = 0.25,
  crown = 0.054
export const sides = [-1, 1] as const
export const clamp = (x: number) => Math.max(0, Math.min(1, x))
export function smooth(a: number, b: number, x: number) {
  const t = clamp((x - a) / (b - a))
  return t * t * (3 - 2 * t)
}
export function path(s: number, x = 0, y = 0): [number, number, number] {
  const a = s / R
  return [R - (R - x) * Math.cos(a), y, (R - x) * Math.sin(a)]
}
// Tangency of two straight tread profiles and two circular rail crowns.
// Solve for roll at each lateral displacement, then transform contact back to axle space.
export function pose(offset: number) {
  const l = Math.hypot(1, slope)
  function rail(d: number, b: number) {
    const c = Math.cos(b),
      s = Math.sin(b)
    const nx = (-d * slope * c - s) / l,
      ny = (c - d * slope * s) / l
    const height = ((tread + G * slope) / l + crown + nx * (d * G + offset)) / ny - crown
    const x = d * G + crown * nx,
      y = crown * (ny - 1)
    const u = (x + offset) * c + (y - height) * s
    const radius = (x + offset) * s - (y - height) * c
    return { height, x, y, u, radius }
  }
  let lo = -0.2,
    hi = 0.2
  for (let i = 0; i < 40; i++) {
    const a = (lo + hi) / 2
    if (rail(-1, a).height > rail(1, a).height) hi = a
    else lo = a
  }
  const roll = (lo + hi) / 2,
    outer = rail(-1, roll),
    inner = rail(1, roll)
  return { offset, roll, outer, inner, height: outer.height }
}
// In the established curve, choose a shift giving equal angular speed on both sides.
export const running = (() => {
  let lo = 0,
    hi = 0.09
  for (let i = 0; i < 40; i++) {
    const m = (lo + hi) / 2,
      { outer: o, inner: i } = pose(m)
    if (o.radius / i.radius > (R - o.x) / (R - i.x)) hi = m
    else lo = m
  }
  return pose((lo + hi) / 2)
})()
export const spin = (s: number) => (s * (R - running.outer.x)) / (R * running.outer.radius)
