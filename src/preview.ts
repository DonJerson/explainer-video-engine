// Ephemeral replacements for the catalog preview. The local film stays pinned.
type Remote = { url: string; size: number; include?: Record<string, Remote> }
interface Lock {
  kind: string
  id: string
  files: Record<string, { file: string }>
}
export async function replacements(source: Record<string, Lock>, urls: Record<string, string>) {
  const selected = JSON.parse(sessionStorage.getItem('span-preview-v2') || 'null')
  if (!selected) throw Error('Return to the catalog to pick assets.')
  const result = structuredClone(source)
  let budget = 42 * 1024 * 1024
  async function download(f: Remote) {
    if (
      !f ||
      !Number.isSafeInteger(f.size) ||
      f.size < 1 ||
      f.size > 16 * 1024 * 1024 ||
      (budget -= f.size) < 0
    )
      throw Error('Choose a smaller asset for live preview.')
    const u = new URL(f.url)
    if (
      u.origin !== 'https://dl.polyhaven.org' ||
      !u.pathname.startsWith('/file/ph-assets/') ||
      !/[.](hdr|png|jpg|bin|gltf)$/.test(u.pathname)
    )
      throw Error('Unsupported file in preview.')
    const res = await fetch(u, {
      credentials: 'omit',
      referrerPolicy: 'no-referrer',
      redirect: 'error',
      signal: AbortSignal.timeout(30000),
    })
    if (!res.ok) throw Error('Download failed. Try another asset.')
    const data = await res.blob()
    if (data.size !== f.size) throw Error('The asset size changed. Choose another asset.')
    return data
  }
  for (const [slot, a] of Object.entries(result)) {
    const entry = selected[slot]
    if (!entry || entry.id === a.id) continue
    const id = entry.id
    if (typeof id !== 'string' || !/^[-\w]{1,100}$/.test(id)) throw Error('Invalid asset ID')
    a.id = id
    a.files = {}
    function bind(key: string, src: string) {
      const file = 'preview-' + slot + '-' + Object.keys(a.files).length
      a.files[key] = { file }
      urls[file] = src
    }
    if (a.kind === 'effect') {
      if (!/^data:image\/png;base64,[a-zA-Z0-9+/=]{1,1500000}$/.test(entry.sprite))
        throw Error('Invalid particle texture')
      bind('sprite', entry.sprite)
      continue
    }
    const response = await fetch('https://api.polyhaven.com/files/' + id, {
      credentials: 'omit',
      referrerPolicy: 'no-referrer',
      redirect: 'error',
      signal: AbortSignal.timeout(16000),
    })
    if (!response.ok) throw Error('Poly Haven metadata unavailable.')
    const meta = await response.json()
    const attach = async (role: string, f: Remote) => bind(role, URL.createObjectURL(await download(f)))
    if (a.kind === 'material') {
      await Promise.all(
        [
          ['albedo', 'Diffuse'],
          ['normal', 'nor_gl'],
          ['arm', 'arm'],
        ].map(([k, name]) => attach(k, meta[name]?.['1k']?.jpg)),
      )
    } else if (a.kind === 'hdri') await attach('environment', meta.hdri?.['1k']?.hdr)
    else if (a.kind === 'model') {
      const root = meta.gltf?.['1k']?.gltf
      const blob = await download(root)
      const model = JSON.parse(await blob.text())
      const uris = new Set<string>(
        [...(model.buffers ?? []), ...(model.images ?? [])].map((e) => e.uri).filter(Boolean),
      )
      if (model.asset?.version !== '2.0' || uris.size > 20) throw Error('Choose a simpler glTF model.')
      bind('model', URL.createObjectURL(blob))
      for (const uri of uris) {
        if (!/^(textures\/)?[\w.-]+\.(bin|jpg|png)$/.test(uri) || !Object.hasOwn(root.include, uri))
          throw Error('Unsupported glTF dependency.')
        await attach(uri, root.include[uri])
      }
    }
  }
  return result
}
