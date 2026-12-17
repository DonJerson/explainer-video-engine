export default {
  build: {
    target: 'es2022',
    ...(process.env.BEND
      ? {
          outDir: 'dist-bend',
          assetsInlineLimit: 20000000,
          copyPublicDir: false,
          rollupOptions: { input: 'bend.html' },
          chunkSizeWarningLimit: 19000,
        }
      : {}),
  },
}
