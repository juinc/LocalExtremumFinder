import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'

export default defineConfig({
  plugins: [
    vue({
    })
  ],
  base: "/LocalExtremumFinder/",

  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },

  optimizeDeps:{
    exclude: ['pyodide']
  },

  build: {
    chunkSizeWarningLimit: 1500,
  },
})
