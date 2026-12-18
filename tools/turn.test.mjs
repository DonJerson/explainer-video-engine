import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { cueAt, timeline } from '../src/director.ts'
import { G, running, spin } from '../src/geometry.ts'
import { arcSpan, oneTurn, railDistance, wheelTravel } from '../src/travel.ts'
import { angle, length, wide, narrow, orbit, rollingRadius, rollingCup } from '../src/rolling.ts'

const read = (path) => readFileSync(new URL('../' + path, import.meta.url))
const score = JSON.parse(read('docs/turn.json'))
const cues = JSON.parse(read('docs/turn-cues.json'))
const film = timeline(score)
const close = (a, b) => assert.ok(Math.abs(a - b) < 1e-8, a + ' and ' + b + ' differ')

test('Cuts start a new shot exactly on the designated frame', () => {
  const names = Object.keys(score.shots)
  for (const [i, name] of names.entries()) {
    const t = score.shots[name] / score.fps
    assert.equal(film.cuts[i], t)
    if (i) assert.equal(film.at(t - 0.5 / score.fps).name, names[i - 1])
    const shot = film.at(t)
    assert.equal(shot.name, name)
    close(shot.age, 0)
    close(shot.u, 0)
  }
  assert.equal(film.at((score.frames - 1) / score.fps).name, names.at(-1))
  assert.throws(() => film.at(-1 / score.fps), RangeError)
  assert.throws(() => film.at(film.duration), RangeError)
  for (const shots of [{ a: 1 }, { a: 0, b: 0 }, { a: 0, b: 1.5 }, { a: 0, b: score.frames }])
    assert.throws(() => timeline({ ...score, shots }))
})

test('Narration cues select each word at its onset and clear during gaps', () => {
  const phrases = []
  for (const [name, line] of Object.entries(score.narration)) {
    assert.equal(film.at(cues[phrases.length].starts[0]).name, name)
    phrases.push(...line.split(' | '))
  }
  assert.deepEqual(
    cues.map((c) => c.text),
    phrases,
  )
  let end = 0
  for (const cue of cues) {
    assert.ok(cue.starts[0] >= end && cue.end <= film.duration)
    if (cue.starts[0] > end) assert.equal(cueAt(cues, end), undefined)
    assert.equal(cue.starts.length, cue.text.split(' ').length)
    for (const [index, start] of cue.starts.entries()) {
      assert.ok(start < (cue.starts[index + 1] ?? cue.end))
      assert.deepEqual(cueAt(cues, start), { cue, index, age: start - cue.starts[0] })
    }
    end = cue.end
  }
  assert.equal(cueAt(cues, end), undefined)
})

test('Turn subtitles and the stereo PCM mix match the film clock', () => {
  const stamp = (t) => new Date(Math.round(1000 * t)).toISOString().slice(11, 23).replace('.', ',')
  const lines = cues.map(({ text, starts, end }, i) =>
    [i + 1, stamp(starts[0]) + ' --> ' + stamp(end), text].join('\n'),
  )
  assert.equal(read('output/Turn.srt').toString().replaceAll('\r\n', '\n').trim(), lines.join('\n\n'))
  // turn-sound.py writes a canonical 44-byte WAV header.
  const wav = read('public/turn.wav')
  assert.equal(wav.toString('ascii', 8, 16), 'WAVEfmt ')
  assert.equal(wav.readUInt16LE(20), 1)
  assert.equal(wav.readUInt16LE(22), 2)
  assert.equal(wav.toString('ascii', 36, 40), 'data')
  assert.equal(wav.readUInt32LE(40), wav.length - 44)
  close((wav.length - 44) / wav.readUInt32LE(28), film.duration)
})

test('Both cup rims touch the desk and roll their marked arcs without slipping', () => {
  const c = Math.cos(angle),
    s = Math.sin(angle)
  for (const [r, along] of [
    [wide, -length / 2],
    [narrow, length / 2],
  ]) {
    for (let i = 0; i <= 60; i++) {
      const yaw = (i * Math.PI) / 120
      const { x, z, height, spin } = rollingCup(yaw)
      close(height - along * s - r * c, 0)
      const dx = along * c - r * s
      const radius = Math.hypot(x + dx * Math.cos(yaw) - orbit, z - dx * Math.sin(yaw))
      close(radius, rollingRadius(r))
      close(radius * yaw, r * spin)
    }
  }
})

test('Track and contact measurements use their own radii', () => {
  assert.equal(railDistance(-G, arcSpan).toFixed(2), '16.47')
  assert.equal(railDistance(G, arcSpan).toFixed(2), '15.53')
  for (const contact of [running.outer, running.inner]) {
    close(railDistance(contact.x, oneTurn), 2 * Math.PI * contact.radius)
  }
})

test('Each circumference trace follows the angle of the moving axle for one rotation', () => {
  for (const shot of ['revolve', 'outer', 'inner', 'proof']) {
    const start = shot === 'revolve' ? 0.32 : 0
    const stop = shot === 'revolve' ? 0.86 : 1
    const initial = wheelTravel(shot, start).distance
    for (let i = 0; i <= 100; i++) {
      const { progress, distance } = wheelTravel(shot, start + (i / 100) * (stop - start))
      close(progress * 2 * Math.PI, spin(distance - initial))
    }
    close(wheelTravel(shot, stop).progress, 1)
  }
  close(wheelTravel('outer', 1).distance, wheelTravel('inner', 0).distance)
})
