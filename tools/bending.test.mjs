import { test } from 'node:test'
import assert from 'node:assert/strict'
import { span, r, h, bed, point, sample, release, landing, touch, onset } from '../src/bending.ts'
test('Loading head meets the beam before it bends', () => {
  assert.ok(sample(0).nose > h)
  assert.equal(sample(touch).nose, h)
  for (let i = 0; i <= 150; i++) {
    const p = sample(touch + ((release - touch) * i) / 150)
    assert.ok(Math.abs(point(p, 1, 0, 1)[1] - p.nose) < 1e-8)
  }
})
test('Crack opens from below, stays connected above the tip, and separates before landing', () => {
  assert.equal(sample(onset).crack, 0)
  assert.equal(sample(release).crack, 1)
  for (let i = 0; i <= 300; i++) {
    const t = i / 30,
      p = sample(t)
    for (let k = 0; k <= 42; k++) {
      const v = k / 42,
        a = point(p, -1, 0, v),
        b = point(p, 1, 0, v)
      assert.ok(a[0] <= b[0] + 1e-9)
      if (t <= release && v >= p.crack) assert.ok(Math.abs(b[0] - a[0]) < 1e-8)
      assert.ok(Math.min(a[1], b[1]) >= bed - 1e-9)
    }
  }
  for (const d of [-1, 1]) assert.ok(Math.abs(point(sample(landing), d, 0, 0)[1] - bed) < 1e-8)
})
test('Roller clearance remains within 0.5 mm in the enlarged diagram', () => {
  for (let i = 0; i <= 300; i++) {
    const p = sample(i / 30)
    let min = Infinity
    for (let j = 0; j <= 650; j++) {
      const [x, y] = point(p, 1, 0.75 + j * 0.001, 0)
      min = Math.min(min, Math.hypot(x - span, y + r) - r)
    }
    assert.ok(Math.abs(min) < 0.0005, 'clearance at frame ' + i + ' is ' + min)
  }
})
