import { chromium } from 'playwright-core'
import { pathToFileURL } from 'node:url'
import { existsSync, readFileSync, mkdirSync } from 'node:fs'
import assert from 'node:assert/strict'
const brave = '/Applications/Brave Browser.app/Contents/MacOS/Brave Browser'
const browser = await chromium.launch({
  executablePath: process.env.BROWSER || (existsSync(brave) ? brave : undefined),
})
mkdirSync('work', { recursive: true })
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 845 } })
  page.on('pageerror', (e) => console.error(e.message))
  page.setDefaultTimeout(12000)
  await page.goto(process.env.CATALOG || pathToFileURL('output/Library.html').href, {
    waitUntil: 'domcontentloaded',
  })
  await page.waitForFunction(() => document.querySelector('img')?.naturalWidth > 0)
  await page.screenshot({ path: 'work/library-desktop.jpg' })
  const search = page.getByRole('searchbox')
  await search.fill('rough concrete')
  assert.ok((await page.innerText('#grid')).includes('Rough Concrete'))
  await page.locator('#slots button').nth(4).click()
  await search.fill('smoke 02')
  await page.locator('#grid button').first().click()
  await page.setViewportSize({ width: 390, height: 844 })
  await page.screenshot({ path: 'work/library-mobile.jpg' })
  const [download] = await Promise.all([page.waitForEvent('download'), page.click('#save')])
  const recipe = JSON.parse(readFileSync(await download.path(), 'utf8'))
  assert.equal(recipe.dust.id, 'smoke_02')
  await download.saveAs('work/bend.assets.json')
  await page.click('#reset')
  assert.equal(await page.evaluate(() => document.body.scrollWidth <= innerWidth), true)
  console.log('Preview, search, replacement, recipe download and mobile layout passed.')
} finally {
  await browser.close()
}
