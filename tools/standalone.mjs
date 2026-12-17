import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'
const read = (p) => readFileSync(p, 'utf8')
const base64 = (p) => readFileSync(p).toString('base64')
const bend = !!process.env.BEND
const dist = bend ? 'dist-bend' : 'dist'
const data = read(dist + (bend ? '/bend.html' : '/index.html'))
const soundtrack = bend ? '/bend/mix.wav' : '/mix.wav'
const code = read(dist + data.match(/src="(\/assets\/[^"]+\.js)"/)[1]).replaceAll(
  soundtrack,
  'data:audio/wav;base64,' + base64('public' + soundtrack),
)
const css = read(dist + data.match(/href="(\/assets\/[^"]+\.css)"/)[1]).replace(
  /url\((\/assets\/[^)]+)\)/g,
  (_, p) => 'url(data:font/' + p.split('.').pop() + ';base64,' + base64(dist + p) + ')',
)
const license = ['three', '@fontsource/barlow-condensed', '@fontsource/ibm-plex-mono']
  .map((m) => m + '\n' + read('node_modules/' + m + '/LICENSE'))
  .join('\n')
const html = data
  .replace(
    /<script type="module".*?<\/script>/,
    () => '<script type="module">' + code.replaceAll('</script', '<\\/script') + '</script>',
  )
  .replace(/<link rel="stylesheet".*?>/, () => '<style>' + css + '</style>')
mkdirSync('output', { recursive: true })
writeFileSync(bend ? 'output/Bend.html' : 'output/Span.html', html + '\n<!--\n' + license + '\n-->')
