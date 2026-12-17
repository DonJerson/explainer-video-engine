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
  await Promise.all([
    document.fonts.load('800 120px "Barlow Condensed"'),
    document.fonts.load('500 36px "IBM Plex Mono"'),
  ])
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
    start = 0
  function pause() {
    playing = false
    cancelAnimationFrame(request)
    audio.pause()
    play.textContent = 'Play'
  }
  function tick() {
    if (!playing) return
    // Some headless browsers expose an audio track but no advancing audio clock.
    const wall = (performance.now() - start) / 1000
    const t = Math.abs(audio.currentTime - wall) < 0.16 ? audio.currentTime : wall
    if (wall >= duration + 0.16 || t >= duration) {
      pause()
      seek(last)
      return
    }
    const id = Math.min(last, Math.floor(t * fps))
    if (id !== +range.value) seek(id)
    request = requestAnimationFrame(tick)
  }
  play.onclick = async () => {
    if (playing) {
      pause()
      return
    }
    audio.currentTime = +range.value >= last ? 0 : +range.value / fps
    start = performance.now() - 1000 * audio.currentTime
    playing = true
    void audio.play().catch(() => {
      if (playing) console.warn('Audio unavailable. Playing silently.')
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
