import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
import { film } from './film.mjs'
const read = (p) => readFileSync(p, 'utf8')
const base64 = (p) => readFileSync(p).toString('base64')
const { dist, page, audio, viewer } = film
const data = read(dist + '/' + page)
const script = read(dist + data.match(/src="(\/assets\/[^"]+\.js)"/)[1])
if (!script.includes(audio)) throw Error('Missing soundtrack reference ' + audio)
const code = script.replaceAll(audio, 'data:audio/wav;base64,' + base64('public' + audio))
const css = read(dist + data.match(/href="(\/assets\/[^"]+\.css)"/)[1]).replace(
  /url\((\/assets\/[^)]+)\)/g,
  (_, p) => 'url(data:font/' + p.split('.').pop() + ';base64,' + base64(dist + p) + ')',
)
const fonts = ['@fontsource/barlow-condensed', '@fontsource/ibm-plex-mono']
if (process.env.TURN) fonts.push('@fontsource/montserrat')
const license = ['three', ...fonts]
  .map((m) => m + '\n' + read('node_modules/' + m + '/LICENSE'))
  .join('\n')
const html = data
  .replace(
    /<script type="module".*?<\/script>/,
    () => '<script type="module">' + code.replaceAll('</script', '<\\/script') + '</script>',
  )
  .replace(/<link rel="stylesheet".*?>/, () => '<style>' + css + '</style>')
mkdirSync('output', { recursive: true })
writeFileSync(viewer, html + '\n<!--\n' + license + '\n-->')
