import { chromium } from 'playwright-core'
import { pathToFileURL } from 'node:url'
import { existsSync } from 'node:fs'
import assert from 'node:assert/strict'
const brave = '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser'
const b = await chromium.launch({
  executablePath: process.env.BROWSER || (existsSync(brave) ? brave : undefined),
  args: ['--enable-gpu', ...(process.platform === 'darwin' ? ['--use-angle=metal'] : [])],
})
try {
  const p = await b.newPage({ offline: true, viewport: { width: 390, height: 844 } })
  p.on('pageerror', (e) => console.error(e))
  await p.goto(pathToFileURL(process.env.BEND ? 'output/Bend.html' : 'output/Span.html').href)
  await p.waitForFunction(() => window.demo != null)
  await p.click('#play')
  await p.waitForFunction(() => Number(document.querySelector('input').value) > 7)
  await p.click('#play')
  await p.click('#labels')
  assert.equal(await p.innerText('#labels'), 'Text off')
  await p.locator('input').press('End')
  assert.equal(await p.innerText('#time'), '9.97 s')
  await p.click('#labels')
  assert.equal(await p.innerText('#labels'), 'Text on')
  const verified = await p.evaluate(() => {
    let a = window.demo.capture(248, 2, true)
    window.demo.capture(288, 2, true)
    return a === window.demo.capture(248, 2, true)
  })
  assert.equal(verified, true)
  console.log('Offline playback, seek, overlays and repeatable capture verified.')
} finally {
  await b.close()
}
