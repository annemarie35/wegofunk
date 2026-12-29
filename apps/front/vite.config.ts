import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue()],
  server: {
    // En développement, /api est servi par apps/api (hapi).
    proxy: {
      '/api': process.env.API_URL ?? 'http://127.0.0.1:3000',
    },
  },
})
