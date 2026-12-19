import type { WebGLRenderer } from 'three'
interface Film<State> {
  canvas: HTMLCanvasElement
  context: CanvasRenderingContext2D
  renderer: WebGLRenderer
  fps: number
  duration: number
  cuts: number[]
  renderAt: (seconds: number) => State
  labels: (state: State) => void
  soundtrack: string
  fonts?: string[]
  stats?: Record<string, number>
}
// A frame can be rendered in isolation. Subframes never mix two camera cuts.
export async function mountPlayer<State>(film: Film<State>) {
  const { canvas, context, renderer, renderAt, labels, fps, duration, cuts } = film
  const last = Math.round(duration * fps) - 1
  const boundaries = cuts.map((t) => Math.round(t * fps)).sort((a, b) => b - a)
  let graphics = true
  function draw(id: number, samples = 1, annotated = graphics) {
    if (id < 0 || id > last || !(samples >= 1)) throw Error('Invalid capture range')
    const cut = boundaries.find((frame) => frame <= id) ?? 0
    let state: State
    for (let i = 0; i < samples; i++) {
      state = renderAt(Math.max(cut, id - ((samples - 1 - i) * 0.52) / samples) / fps)
      context.globalAlpha = 1 / (i + 1)
      context.drawImage(renderer.domElement, 0, 0, 1080, 1920)
    }
    context.globalAlpha = 1
    if (annotated) labels(state!)
  }
  const fonts = film.fonts ?? ['800 120px "Barlow Condensed"', '500 36px "IBM Plex Mono"']
  await Promise.all(fonts.map((font) => document.fonts.load(font)))
  const gl = renderer.getContext(),
    debug = gl.getExtension('WEBGL_debug_renderer_info')
  const gpu = debug ? gl.getParameter(debug.UNMASKED_RENDERER_WEBGL) : 'unknown'
  const audio = new Audio(film.soundtrack)
  const range = document.querySelector('input')!,
    play = document.querySelector<HTMLButtonElement>('#play')!,
    time = document.querySelector('#time')!,
    toggle = document.querySelector<HTMLButtonElement>('#labels')!
  range.max = String(last)
  function seek(i: number) {
    range.value = String(i)
    time.textContent = (i / fps).toFixed(2) + ' s'
    draw(i)
  }
  let request = 0,
    playing = false,
    silent = false,
    lastTime = 0,
    lastTick = 0
  function pause() {
    playing = false
    cancelAnimationFrame(request)
    audio.pause()
    play.textContent = 'Play'
  }
  function tick() {
    if (!playing) return
    // The audio clock can start several frames after a click. Following it
    // through startup, seeking and buffering keeps the words on their beats.
    const now = performance.now()
    if (!silent && audio.currentTime !== lastTime) {
      lastTime = audio.currentTime
      lastTick = now
    }
    if (!silent && (audio.error || now - lastTick > 2000)) {
      // A headless browser can have an audio track with no working clock.
      silent = true
      audio.pause()
      lastTick = now
      console.warn('Audio unavailable. Playing silently.')
    }
    const t = lastTime + (silent ? (now - lastTick) / 1000 : 0)
    if (t >= duration) {
      pause()
      seek(last)
      return
    }
    const id = Math.min(last, Math.floor(t * fps))
    if (id !== +range.value) seek(id)
    request = requestAnimationFrame(tick)
  }
  play.onclick = () => {
    if (playing) {
      pause()
      return
    }
    lastTime = +range.value >= last ? 0 : +range.value / fps
    audio.currentTime = lastTime
    lastTick = performance.now()
    silent = false
    playing = true
    void audio.play().catch((error) => {
      if (playing && error.name !== 'AbortError') {
        silent = true
        lastTick = performance.now()
        console.warn('Audio unavailable. Playing silently.')
      }
    })
    play.textContent = 'Pause'
    tick()
  }
  audio.onended = () => {
    pause()
    seek(last)
  }
  range.oninput = () => {
    pause()
    seek(+range.value)
  }
  toggle.onclick = () => {
    graphics = !graphics
    toggle.textContent = graphics ? 'Text on' : 'Text off'
    seek(+range.value)
  }
  seek(0)
  Object.assign(window, {
    demo: {
      gpu,
      ...film.stats,
      last,
      capture: (id: number, n: number, g: boolean) => {
        draw(id, n, g)
        return canvas.toDataURL('image/jpeg', 0.977).split(',')[1]
      },
    },
  })
}
