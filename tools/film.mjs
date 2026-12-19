// Keep the capture page, Vite entry, and offline viewer on the same film.
if (process.env.TURN && process.env.BEND) throw Error('Select only one of TURN or BEND')
export const film = process.env.TURN
  ? { page: 'turn.html', dist: 'dist-turn', viewer: 'output/Turn.html', audio: '/turn.wav' }
  : process.env.BEND
    ? { page: 'bend.html', dist: 'dist-bend', viewer: 'output/Bend.html', audio: '/bend/mix.wav' }
    : { page: 'index.html', dist: 'dist', viewer: 'output/Span.html', audio: '/mix.wav' }
