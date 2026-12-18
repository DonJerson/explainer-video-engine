import { film } from './tools/film.mjs'

export default {
  build: {
    target: 'es2022',
    ...(film.page !== 'index.html'
      ? {
          outDir: film.dist,
          assetsInlineLimit: 20000000,
          copyPublicDir: false,
          rollupOptions: { input: film.page },
          chunkSizeWarningLimit: 19000,
        }
      : {}),
  },
}
