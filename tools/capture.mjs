import { chromium } from 'playwright-core'
import { createServer } from 'vite'
import { mkdirSync, existsSync, writeFileSync } from 'node:fs'
import { film } from './film.mjs'
const {
  WIDTH = '540',
  SAMPLES = '1',
  DIR = 'work/test',
  FRAMES = '',
  CLEAN = '',
  RESUME = '',
  BROWSER,
} = process.env
const server = await createServer({ server: { host: '127.0.0.1', port: 5215, hmr: false, watch: null }, logLevel: 'error' })
await server.listen()
const brave = '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser'
const browser = await chromium.launch({
  executablePath: BROWSER || (existsSync(brave) ? brave : undefined),
  args: ['--enable-gpu', ...(process.platform === 'darwin' ? ['--use-angle=metal'] : [])],
})
try {
  const p = await browser.newPage()
  p.on('pageerror', (e) => console.error(e))
  p.on('console', (m) => {
    if (['warning', 'error'].includes(m.type())) console.log(m.text().slice(0, 350))
  })
  await p.goto(server.resolvedUrls.local[0] + film.page + '?width=' + WIDTH)
  await p.waitForFunction(() => window.demo != null, null, { timeout: 35000 })
  const info = await p.evaluate(() => ({
    gpu: window.demo.gpu,
    rocks: window.demo.rockCount,
    last: window.demo.last,
  }))
  console.log(info)
  const frames = FRAMES
    ? FRAMES.split(',').flatMap((s) => {
        const [a, b] = s.split('-').map(Number)
        return Array.from({ length: (b ?? a) - a + 1 }, (_, i) => a + i)
      })
    : Array.from({ length: info.last + 1 }, (_, i) => i)
  if (frames.some((i) => i < 0 || i > info.last || !Number.isInteger(i)) || !frames.length)
    throw Error('Expected frame numbers 0 to ' + info.last)

  mkdirSync(DIR, { recursive: true })
  const times = []
  const start = performance.now()
  for (const id of frames) {
    const filename = DIR + '/' + String(id).padStart(4, '0') + '.jpg'
    if (RESUME && existsSync(filename)) continue
    const t = performance.now()
    const base64 = await p.evaluate(([id, n, g]) => window.demo.capture(id, n, g), [id, +SAMPLES, !CLEAN])
    writeFileSync(filename, Buffer.from(base64, 'base64'))
    times.push(performance.now() - t)
    if (times.length % 30 === 0) console.log(id, Math.round((performance.now() - start) / 1000) + ' s')
  }
  const result = {
    ...info,
    width: +WIDTH,
    samples: +SAMPLES,
    frames: times.length,
    medianMS: times.sort((a, b) => a - b)[Math.floor(times.length / 2)],
    totalSeconds: (performance.now() - start) / 1000,
  }
  console.log(result)
  writeFileSync(DIR + '/stats.json', JSON.stringify(result, null, 2))
} finally {
  await browser.close()
  await server.close()
}
