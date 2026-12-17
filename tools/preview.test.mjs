import { chromium } from 'playwright-core'
import assert from 'node:assert/strict'
import { existsSync, mkdirSync } from 'node:fs'
const app = '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser'
const b = await chromium.launch({
  executablePath: process.env.BROWSER || (existsSync(app) ? app : undefined),
  args: ['--enable-gpu', ...(process.platform === 'darwin' ? ['--use-angle=metal'] : [])],
})
try {
  mkdirSync('work', { recursive: true })
  const p = await b.newPage({ viewport: { width: 390, height: 844 } })
  p.on('pageerror', (e) => console.error(e.message.slice(0, 200)))
  p.on('requestfailed', (r) => {
    if (r.url().includes('dl.polyhaven')) console.log(r.url().slice(0, 150), r.failure())
  })
  const loaded = new Set()
  p.on('response', (r) => {
    if (r.url().startsWith('https://dl.polyhaven.org/') && r.status() === 200) loaded.add(r.url())
  })
  await p.goto(process.env.CATALOG || 'http://127.0.0.1:8148/Library.html', { waitUntil: 'domcontentloaded' })
  for (const [slot, id] of [
    [0, 'granular_concrete'],
    [2, 'empty_workshop'],
    [3, 'industrial_wall_lamp'],
    [4, 'smoke_02'],
  ]) {
    await p.locator('#slots button').nth(slot).click()
    await p.getByRole('searchbox').fill(id)
    await p.locator('#grid button').first().click()
  }
  await p.click('#try')
  await p.waitForFunction(
    () => !!window.demo || document.querySelector('#notice')?.textContent?.startsWith('Choose'),
    null,
    { timeout: 45000 },
  )
  console.log(await p.innerText('#notice'), loaded.size)
  assert.ok(loaded.size >= 6)
  await p.evaluate(() => window.demo.capture(193, 1, true))
  await p.screenshot({ path: 'work/replaced.jpg' })
  await p.click('#back')
  await p.waitForSelector('#slots button')
  assert.match(await p.innerText('#slots'), /Granular Concrete/i)
} finally {
  await b.close()
}
