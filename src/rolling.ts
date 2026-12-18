// A tapered cup lying on a plane. Its axis dips by the half-angle a.
// Both rims touch the plane and roll around the same virtual cone apex.
export const length = 1.62,
  wide = 0.76,
  narrow = 0.39
export const angle = Math.atan((wide - narrow) / length)
const radius = (wide + narrow) / 2
export const orbit = (radius * Math.cos(angle) ** 2) / Math.sin(angle)
export const rollingRadius = (r: number) => r / Math.sin(angle)

export function rollingCup(yaw: number) {
  return {
    x: orbit * (1 - Math.cos(yaw)),
    z: orbit * Math.sin(yaw),
    height: radius * Math.cos(angle),
    spin: yaw / Math.sin(angle),
  }
}
