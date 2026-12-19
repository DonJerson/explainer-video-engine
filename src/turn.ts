import { T, createStage, group, type XYZ } from './kit'
import { timeline } from './director'
import { lens } from './lens'
import { mountPlayer } from './player'
import { captions, captionFont } from './captions'
import { track } from './track'
import { alpine } from './alpine'
import { express } from './express'
import { wheelset } from './rail'
import { paperCup } from './cup'
import { R, G, path, spin, smooth, pose, running } from './geometry'
import { markTurn } from './turn-marks'
import { wheelTravel } from './travel'
import score from '../docs/turn.json'
import cues from '../docs/turn-cues.json'

const film = timeline(score)
const canvas = document.querySelector('canvas')!
const context = canvas.getContext('2d', { alpha: false })!
const width = Number(new URLSearchParams(location.search).get('width') || 540)
canvas.width = width
canvas.height = Math.round((width * 16) / 9)
context.scale(width / 1080, width / 1080)
const { scene, renderer, camera, light } = createStage(canvas.width, canvas.height)
const shoot = lens(renderer, scene, camera)
const railway = new T.Scene()
scene.add(railway)
alpine(railway)
const rockCount = track(railway)
const train = express(railway)
const base = group(railway)
const { tilt, axle } = wheelset(base)
const studio = group(scene)
const rollCup = paperCup(studio)
const marks = markTurn(context, camera)

function frame(t: number) {
  const { name, u, age } = film.at(t)
  const ease = smooth(0, 1, u)
  const desk = name === 'cup' || name === 'rim'
  const whole = name === 'approach' || name === 'depart'
  studio.visible = desk
  railway.visible = !desk
  scene.fog = desk ? null : railway.fog
  // Move the camera in coordinates tangent to the track. Wheel and train
  // poses always come from distance along the same centreline.
  let s = 0,
    progress = 0
  switch (name) {
    case 'approach':
      s = -14 + 13.4 * u
      break
    case 'locked':
      s = -2 + 4.1 * age
      break
    case 'paths':
      s = 2
      break
    case 'profile':
      s = -3 + 3 * u
      break
    case 'taper':
      s = 0.46 * u
      break
    case 'shift':
      s = 0.46 + u
      break
    case 'outer':
    case 'inner':
    case 'revolve':
    case 'proof': {
      const travel = wheelTravel(name, u)
      s = travel.distance
      progress = travel.progress
      break
    }
    case 'depart':
      s = -8 + 21 * u
      break
  }
  function at(x: number, y: number, z: number): XYZ {
    const [px, , pz] = path(s, x, y)
    return [px + z * Math.sin(s / R), y, pz + z * Math.cos(s / R)]
  }
  const shift = name === 'profile' || name === 'taper' ? 0 : name === 'shift' ? smooth(0.38, 0.91, u) : 1
  const contact = shift === 1 ? running : pose(shift * running.offset)
  train(s, whole)
  base.visible = !whole && name !== 'paths'
  base.position.set(...path(s))
  base.rotation.y = s / R
  tilt.position.set(-contact.offset, contact.height, 0)
  tilt.rotation.z = contact.roll
  axle.rotation.x = spin(s)
  const view = (eye: XYZ, target: XYZ, fov: number, aperture = 0.006, focus: XYZ = target) =>
    shoot(at(...eye), at(...target), fov, aperture, at(...focus))
  if (!desk) light(at(0, 0, whole ? -5 : 0), whole ? 24 : name === 'paths' ? 17 : name === 'proof' ? 6 : 3.1)
  switch (name) {
    case 'approach':
      view(
        [-6 + 4.9 * u, 4.9 - 4.26 * ease, 10 - 4.8 * u],
        [0, 2.2, -2 + 2 * u],
        49 + 14 * ease,
        0.004,
        [0, 2.25, 0],
      )
      break
    case 'locked':
      view([0.8 - 1.6 * u, 0.37 + 0.9 * u, 4.98 - 0.28 * u], [-0.04, 0.48, 0], 49 + 4 * u, 0.008)
      break
    case 'paths':
      view([1.6 - 0.9 * u, 20 + 6 * ease, 3.6 - 2 * u], [1, 0, 0], 53, 0.002)
      break
    case 'revolve': {
      const angle = 0.15 + 1.12 * smooth(0, 0.84, u)
      const range = 4.97 - 1.98 * smooth(0, 0.68, u)
      view(
        [-0.76 - range * Math.sin(angle), 0.51 + 1.05 * (1 - ease), range * Math.cos(angle)],
        [-0.045 - 0.83 * smooth(0, 0.65, u), 0.52, 0],
        52 - 3 * u,
        0.008,
        [-0.78, 0.53, 0],
      )
      break
    }
    case 'cup':
    case 'rim': {
      const first = name === 'cup'
      const cupProgress = first ? 0.21 * u : 0.21 + 0.79 * (u + 0.13 * Math.sin(u * Math.PI))
      const [x, y, z] = rollCup(cupProgress, first ? -1 : u)
      light([1, 0, 1.5], 5)
      if (first) {
        shoot([x - 2.54 + u, 3.52 + 0.45 * u, z - 2.91], [x, y, z], 52, 0.011)
      } else {
        // Climb to reveal the two complete paths as the cup rounds the corner.
        const k = smooth(0.02, 0.92, u)
        shoot(
          [x - 1.5 + 0.14 * k, 5.62 + 5.16 * k, z - 2.9 + 0.48 * k],
          [x - 1.36 * k, 0.35, z - 0.52 * k],
          49 - 3 * k,
          0.005,
          [x, y, z],
        )
      }
      break
    }
    case 'profile':
      view(
        [-3.4 + 1.89 * ease, 0.9 - 0.64 * u, 0.91 + 1.27 * ease],
        [-G, 0.48 - 0.24 * u, 0],
        54 - 6 * u,
        0.009,
      )
      break
    case 'taper':
      view([-0.83 + 0.14 * u, 0.126, 1.57 - 0.28 * u], [-G, 0.052, 0], 33, 0.013, [-G, 0.012, 0])
      break
    case 'shift':
      view([0, 1.19 - 0.77 * u, 4.96 - 0.24 * u], [0, 0.53, 0], 50 + 2 * u, 0.008)
      break
    case 'outer':
    case 'inner': {
      const d = name === 'outer' ? -1 : 1
      view(
        [d * (3.44 - 0.17 * u) - contact.offset, 0.78 - 0.35 * u, 1.06 - 0.89 * u],
        [d * G - contact.offset, 0.51, 0],
        56,
        0.008,
      )
      break
    }
    case 'proof':
      shoot([0.08, 8.52 - 0.5 * u, 3.46 - 0.4 * u], [0, 0, 1.95], 46, 0.002)
      break
    case 'depart':
      view(
        [-5.2 - 7.5 * u, 2.3 + 11 * ease, 7.4 + 7.5 * u],
        [0.18 + u, 1.82 - 0.48 * u, -1.6 - 6 * u],
        54,
        0.003,
      )
      break
  }
  return { name, u, at, t, s, contact, progress }
}
export type TurnFrame = ReturnType<typeof frame>

await mountPlayer({
  canvas,
  context,
  renderer,
  renderAt: frame,
  labels: (state) => {
    marks(state)
    captions(context, cues, state.t)
  },
  fps: film.fps,
  cuts: film.cuts,
  duration: film.duration,
  soundtrack: '/turn.wav',
  fonts: [captionFont],
  stats: { rockCount },
})
