// Network access belongs to the importer only. A renderer uses a locked local bundle.
import { readFileSync, writeFileSync, existsSync, mkdirSync, statSync, renameSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { basename, join } from 'node:path'
import { unzipSync } from 'fflate'
const [verb, option, ...terms] = process.argv.slice(2)
const cache = 'work/library',
  zipURL = 'https://opengameart.org/sites/default/files/kenney_particlePack.zip'
const kenney = 'https://opengameart.org/content/particle-pack-80-sprites'
const zipSha = '163b839ba7f62f8a420da93a62beaa80013588d5d6b1eb30841e1a553635ad70'
const digest = (b, algo = 'sha256') => createHash(algo).update(b).digest('hex')
const valid = (s) => typeof s === 'string' && /^[a-zA-Z0-9_-]{1,100}$/.test(s)
const json = (path) => JSON.parse(readFileSync(path, 'utf8'))
const store = (file, data) => {
  writeFileSync(file + '.tmp', data)
  renameSync(file + '.tmp', file)
}
mkdirSync(cache, { recursive: true })
async function get(url, file, { md5, sha, size, ttl = Infinity } = {}) {
  const path = join(cache, file)
  const check = (b) =>
    b.length <= 32 * 1024 * 1024 &&
    (!size || b.length === size) &&
    (!md5 || digest(b, 'md5') === md5) &&
    (!sha || digest(b) === sha)
  if (existsSync(path) && Date.now() - statSync(path).mtimeMs < ttl) {
    const b = readFileSync(path)
    if (check(b)) return b
  }
  if (
    !['https://dl.polyhaven.org', 'https://api.polyhaven.com', 'https://opengameart.org'].includes(
      new URL(url).origin,
    )
  )
    throw Error('Unsupported asset host')
  if (size > 32 * 1024 * 1024) throw Error('File over 32 MiB, choose a lower resolution')
  const r = await fetch(url, {
    headers: { 'User-Agent': 'SpanExplainer/0.2' },
    redirect: 'error',
    signal: AbortSignal.timeout(65000),
  })
  if (!r.ok) throw Error(url + ' returned ' + r.status)
  let total = 0,
    parts = []
  for await (const part of r.body) {
    total += part.length
    if (total > 32 * 1024 * 1024) throw Error('Asset too large')
    parts.push(part)
  }
  const b = Buffer.concat(parts)
  if (!check(b)) throw Error('Verification failed for ' + url)
  store(path, b)
  return b
}
let catalog, particles
async function list(kind) {
  if (kind === 'effect') {
    particles ??= unzipSync(await get(zipURL, 'particles.zip', { sha: zipSha }), {
      filter: (f) => /^PNG\/[a-z]+_\d+\.png$/.test(f.name) && f.originalSize < 2e6,
    })
    return Object.keys(particles)
      .sort()
      .map((file) => {
        const id = basename(file, '.png'),
          key = id.split('_')[0]
        const tags = {
          smoke: 'dust cloud haze fog puff plume',
          dirt: 'debris rubble dust gravel',
          spark: 'welding steel impact sparks',
          light: 'glow flare',
          trace: 'streak speed rain',
          fire: 'flame burn',
          scorch: 'burn impact',
        }
        return {
          kind,
          id,
          name: id.replace('_', ' '),
          file,
          tags: tags[key] || '',
          source: kenney,
          authors: ['Kenney'],
          provider: 'Kenney',
        }
      })
  }
  const t = ['hdri', 'material', 'model'].indexOf(kind)
  if (t < 0) throw Error('Choose material, model, hdri or effect')
  catalog ??= JSON.parse(await get('https://api.polyhaven.com/assets', 'catalog.json', { ttl: 86400000 }))
  return Object.entries(catalog)
    .filter(([id, v]) => v.type === t && valid(id))
    .map(([id, v]) => ({
      kind,
      id,
      name: v.name,
      source: 'https://polyhaven.com/a/' + id,
      provider: 'Poly Haven',
      authors: Object.keys(v.authors ?? {}),
      tags: [...(v.tags ?? []), ...(v.categories ?? [])].join(' '),
      description: v.description,
      dimensionsMM: v.dimensions,
      triangles: v.polycount,
      preview:
        v.thumbnail_url || 'https://cdn.polyhaven.com/asset_img/thumbs/' + id + '.png?width=256&height=256',
      downloads: v.download_count,
    }))
}
function rank(rows, query) {
  const words = query.toLowerCase().match(/[a-z0-9]+/g) ?? []
  if (!words.length) throw Error('Supply search terms')
  return rows
    .map((a) => {
      const title = (a.name + ' ' + a.id).toLowerCase().replaceAll('_', ' ')
      let score = 0
      for (const w of words) {
        const points = title.includes(w)
          ? 10
          : a.tags.toLowerCase().includes(w)
            ? 4
            : a.description?.toLowerCase().includes(w)
              ? 1
              : 0
        if (!points) return null
        score += points
      }
      if (a.id.toLowerCase() === words.join('_')) score += 50
      return { a, score }
    })
    .filter(Boolean)
    .sort(
      (l, r) =>
        r.score - l.score || (r.a.downloads || 0) - (l.a.downloads || 0) || l.a.id.localeCompare(r.a.id),
    )
    .map((v) => v.a)
}
async function load(slot, request, folder) {
  const { kind, id, query, quality = '1k' } = request
  if (!valid(slot) || !['1k', '2k', '4k'].includes(quality)) throw Error('Invalid slot or quality')
  const rows = await list(kind)
  const selected = id ? rows.find((a) => a.id === id) : rank(rows, query)[0]
  if (!selected) throw Error('No match for ' + slot + ' ' + (id || query))
  const { name, provider, source, authors, dimensionsMM, triangles } = selected
  const files = {}
  const put = (role, b, ext, url, member) => {
    const sha256 = digest(b),
      file = slot + '-' + sha256.slice(0, 16) + '.' + ext
    store(join(folder, file), b)
    files[role] = { file, sha256, bytes: b.length, url, member }
  }
  console.log(slot, '←', provider, selected.id)
  if (kind === 'effect') {
    put('sprite', Buffer.from(particles[selected.file]), 'png', zipURL, selected.file)
  } else {
    const key = selected.id
    const meta = JSON.parse(
      await get('https://api.polyhaven.com/files/' + key, key + '.json', { ttl: 86400000 }),
    )
    const fetchPart = async (role, f) => {
      if (!f?.url || !f.md5 || !Number.isInteger(f.size))
        throw Error('Missing ' + role + ' at ' + quality + ' for ' + key)
      const ext = f.url.split('.').pop()
      if (!['jpg', 'png', 'bin', 'gltf', 'hdr'].includes(ext)) throw Error('Unsupported asset type ' + ext)
      const b = await get(f.url, digest(f.url) + '.' + ext, f)
      put(role, b, ext, f.url)
      return b
    }
    if (kind === 'hdri') await fetchPart('environment', meta.hdri?.[quality]?.hdr)
    if (kind === 'material') {
      await Promise.all(
        [
          ['albedo', 'Diffuse'],
          ['normal', 'nor_gl'],
          ['arm', 'arm'],
        ].map(([role, map]) => fetchPart(role, meta[map]?.[quality]?.jpg)),
      )
    }
    if (kind === 'model') {
      const root = meta.gltf?.[quality]?.gltf,
        model = JSON.parse(await fetchPart('model', root))
      if (model.asset.version !== '2.0') throw Error('Expected glTF 2.0')
      const uris = new Set(
        [...(model.buffers ?? []), ...(model.images ?? [])].map((e) => e.uri).filter(Boolean),
      )
      for (const uri of uris) {
        if (!/^(textures\/)?[\w.-]+\.(bin|jpg|png)$/.test(uri) || !Object.hasOwn(root.include, uri))
          throw Error('Unlisted dependency ' + uri)
        await fetchPart(uri, root.include[uri])
      }
    }
  }
  return {
    kind,
    id: selected.id,
    query,
    name,
    provider,
    source,
    authors,
    license: 'CC0-1.0',
    quality: kind === 'effect' ? undefined : quality,
    dimensionsMM,
    triangles,
    files,
  }
}
if (verb === 'catalog') {
  const items = []
  for (const kind of ['material', 'model', 'hdri', 'effect']) {
    const entries = await list(kind)
    for (const a of entries.sort((a, b) => (b.downloads || 0) - (a.downloads || 0))) {
      const { id, name, source, provider, tags } = a
      const preview =
        kind === 'effect'
          ? 'data:image/png;base64,' + Buffer.from(particles[a.file]).toString('base64')
          : a.preview
      if (kind !== 'effect' && new URL(preview).origin !== 'https://cdn.polyhaven.com') continue
      items.push({ id, name, kind, provider, source, tags, preview })
    }
  }
  const data = JSON.stringify({ items, defaults: json('docs/bend.assets.json') }).replaceAll('<', '\\u003c')
  mkdirSync('output', { recursive: true })
  store(
    'output/Library.html',
    readFileSync('tools/catalog.html', 'utf8').replace('/*DATA*/', () => data),
  )
  console.log(items.length, 'choices in output/Library.html')
} else if (verb === 'search') {
  const rows = rank(await list(option), terms.join(' ')).slice(0, 12)
  if (!rows.length) throw Error('No matches. Try fewer words.')
  for (const a of rows) console.log(a.id, '·', a.name, '·', a.provider, '·', a.source)
} else if (['import', 'verify'].includes(verb)) {
  const name = basename(option, '.assets.json')
  if (!valid(name)) throw Error('Use a filename like bend.assets.json')
  const dir = 'assets/' + name,
    lock = dir + '/manifest.json'
  if (verb === 'import') {
    mkdirSync(dir, { recursive: true })
    const bundle = Object.create(null),
      recipe = json(option)
    if (name === 'bend') {
      const want = {
        beam: 'material',
        bench: 'material',
        lamp: 'model',
        lighting: 'hdri',
        dust: 'effect',
        haze: 'effect',
      }
      if (
        Object.keys(recipe).length !== 6 ||
        Object.entries(want).some(([k, kind]) => recipe[k]?.kind !== kind)
      )
        throw Error('Expected all six beam scene inputs')
    }
    for (const [slot, request] of Object.entries(recipe)) bundle[slot] = await load(slot, request, dir)
    const files = [
      ...new Set(Object.values(bundle).flatMap((a) => Object.values(a.files).map((f) => f.file))),
    ]
    store(
      dir + '/urls.ts',
      files.map((f, i) => 'import url' + i + " from './" + f + "?url'").join('\n') +
        '\nexport default {\n' +
        files.map((f, i) => JSON.stringify(f) + ':url' + i).join(',\n') +
        '\n}\n',
    )
    store(lock, JSON.stringify(bundle, null, 2) + '\n')
  }
  let bytes = 0,
    n = 0
  for (const a of Object.values(json(lock)))
    for (const f of Object.values(a.files)) {
      if (!/^[\w-]+\.(jpg|png|gltf|hdr|bin)$/.test(f.file)) throw Error('Invalid file')
      const b = readFileSync(join(dir, f.file))
      if (b.length !== f.bytes || digest(b) !== f.sha256) throw Error('Damaged file ' + f.file)
      bytes += b.length
      n++
    }
  console.log('Verified', n, 'files,', (bytes / 1e6).toFixed(2), 'MB in', dir)
} else
  throw Error(
    'Usage: npm run assets -- search <kind> <words> | import <recipe.assets.json> | verify <recipe.assets.json>',
  )
