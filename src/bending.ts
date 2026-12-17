// Schematic, enlarged deflection. All lengths in scene metres.
// The opening and slow-motion release are prescribed, not a strength calculation.
export const span = 1.35,
  h = 0.51,
  half = 1.64,
  depth = 0.62,
  r = 0.104,
  bed = -0.58
export const touch = 1.42,
  onset = 5.64,
  release = 7.68,
  landing = 8.89
export const limit = (t: number) => Math.max(0, Math.min(1, t))
export function ease(a: number, b: number, t: number) {
  const u = limit((t - a) / (b - a))
  return u * u * (3 - 2 * u)
}
export function seam(v: number) {
  return (
    Math.sin(Math.PI * v) *
    (0.028 * Math.sin(13 * v) +
      0.015 * Math.sin(39 * v) +
      0.008 * Math.sin(81 * v) +
      0.006 * Math.cos(65 * v))
  )
}
// Centre-loaded, simply supported elastic shape. Linear extensions outside the supports.
export function curve(x: number) {
  const q = (span - Math.abs(x)) / span
  return 1.5 * q - 0.5 * Math.max(0, q) ** 3
}
export function sample(t: number) {
  const pressure = ease(touch, 5.78, t)
  const crack = ease(onset, release, t)
  const u = limit((t - release) / (landing - release))
  const sag = 0.068 * pressure * (1 - ease(0, 0.76, u))
  const lift = 0.39 * (1 - ease(0.13, touch, t)) + 0.29 * ease(release, 9.48, t)
  const nose = h - 0.068 * pressure + lift
  // After the split each new inner tip falls and the face slides across the roller.
  const tipHeight = bed * u * u
  function contact(angle: number) {
    const s = Math.sin(angle),
      c = Math.cos(angle)
    const x = h * s + 0.039 * u * u
    // Account for loss of material at the lower edge when the jagged cut rotates.
    const y = tipHeight - 0.022 * crack * s
    return { x, y, s, c, gap: y * c - (x - span) * s + r * (c - 1) }
  }
  let lo = 0,
    hi = 0.85
  for (let i = 0; i < 34; i++) {
    const m = (lo + hi) / 2
    if (contact(m).gap > 0) hi = m
    else lo = m
  }
  const angle = u ? (lo + hi) / 2 : 0
  const { x, y, s, c } = contact(angle)
  const fade = ease(2.25, 3.1, t) * (1 - ease(4.94, 5.57, t))
  return { pressure, crack, u, sag, nose, x, y, s, c, angle, fade }
}
export type Bend = ReturnType<typeof sample>
export function point(p: Bend, d: number, dist: number, v: number): [number, number] {
  const split = seam(v) + d * 0.022 * Math.max(0, p.crack - v)
  const local = dist + d * split * Math.max(0, 1 - dist / 0.24)
  const a = local * p.c - h * v * p.s + p.x
  return [d * a, p.y + local * p.s + h * v * p.c - p.sag * curve(a)]
}
