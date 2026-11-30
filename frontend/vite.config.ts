import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue()],
  server: {
    // El backend (FastAPI) corre en el puerto 8000
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
  build: {
    // MapLibre pesa ~1 MB y se carga recién al entrar a /mapa
    chunkSizeWarningLimit: 1200,
  },
})
