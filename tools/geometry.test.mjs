import { test } from 'node:test'
import assert from 'node:assert/strict'
import { pose, running, tread, slope, crown, R, G, path, spin } from '../src/geometry.ts'
const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-8, a + ' and ' + b + ' differ')
test('Both wheels stay tangent and on the usable tread throughout the replay', () => {
  let last = 0
  for (let i = 0; i <= 100; i++) {
    const { outer, inner, height } = pose((running.offset * i) / 100)
    for (const p of [outer, inner]) {
      close(height, p.height)
      close(p.radius, tread - slope * (Math.abs(p.u) - G))
      close(Math.hypot(Math.abs(p.x) - G, p.y + crown), crown)
      assert.ok(Math.abs(Math.abs(p.u) - G) < 0.109)
    }
    assert.ok(outer.radius > last)
    last = outer.radius
  }
})
test('The same angle gives the proper travel on both contact paths', () => {
  for (const rail of [running.outer, running.inner]) {
    close(spin(6) * rail.radius, (6 * (R - rail.x)) / R)
  }
})
test('Arc labels measure the center of each rail', () => {
  for (const d of [-1, 1]) {
    let dist = 0
    for (let i = 1; i <= 300; i++) {
      const p = path(i / 50, d * G),
        q = path((i - 1) / 50, d * G)
      dist += Math.hypot(p[0] - q[0], p[2] - q[2])
    }
    assert.equal(dist.toFixed(2), d < 0 ? '6.18' : '5.82')
  }
})
