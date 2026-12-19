import { chromium } from 'playwright-core'
import { pathToFileURL } from 'node:url'
import { existsSync } from 'node:fs'
import assert from 'node:assert/strict'
import { film } from './film.mjs'
import turn from '../docs/turn.json' with { type: 'json' }
const brave = '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser'
const b = await chromium.launch({
  executablePath: process.env.BROWSER || (existsSync(brave) ? brave : undefined),
  args: ['--enable-gpu', ...(process.platform === 'darwin' ? ['--use-angle=metal'] : [])],
})
try {
  const p = await b.newPage({ offline: true, viewport: { width: 390, height: 844 } })
  const errors = []
  p.on('pageerror', (e) => errors.push(e.message))
  p.on('console', (m) => {
    if (m.type() === 'error') errors.push(m.text().slice(0, 350))
  })
  await p.addInitScript(() => {
    window.Audio = class extends Audio {
      constructor(...args) {
        super(...args)
        window.soundtrack = this
      }
    }
  })
  await p.goto(pathToFileURL(film.viewer).href)
  await p.waitForFunction(() => window.demo != null)
  const last = process.env.TURN ? turn.frames - 1 : 299
  const fps = process.env.TURN ? turn.fps : 30
  assert.equal(await p.evaluate(() => window.demo.last), last)
  await p.click('#play')
  await p.waitForFunction(() => Number(document.querySelector('input').value) > 7)
  await p.waitForFunction(() => window.soundtrack.currentTime > 0.35)
  const drift = await p.evaluate((fps) => {
    return Math.abs(Number(document.querySelector('input').value) / fps - window.soundtrack.currentTime)
  }, fps)
  assert.ok(drift < 0.16, 'Picture and audio clocks differ by ' + drift + ' seconds')
  await p.click('#play')
  const seconds = await p.evaluate(() => window.soundtrack.duration)
  assert.ok(Math.abs(seconds - (last + 1) / fps) < 0.05, 'Audio length differs from video length')
  await p.click('#labels')
  assert.equal(await p.innerText('#labels'), 'Text off')
  await p.locator('input').press('End')
  assert.equal(await p.innerText('#time'), (last / fps).toFixed(2) + ' s')
  await p.click('#labels')
  assert.equal(await p.innerText('#labels'), 'Text on')
  const verified = await p.evaluate((frames) => {
    const a = window.demo.capture(248, 2, true)
    if (a === window.demo.capture(248, 2, false)) return false
    for (const id of frames) window.demo.capture(id, 2, true)
    return a === window.demo.capture(248, 2, true)
  }, process.env.TURN ? Object.values(turn.shots) : [288])
  assert.equal(verified, true)
  assert.deepEqual(errors, [])
  console.log('Offline playback, soundtrack, seeking, overlays and repeatable capture verified.')
} finally {
  await b.close()
}
