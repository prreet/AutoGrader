import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: {
      '/auth': {
        target: 'http://localhost:8000',
        changeOrigin: true
      },
      '/grading': {
        target: 'http://localhost:8000',
        changeOrigin: true
      },
      '/references': {
        target: 'http://localhost:8000',
        changeOrigin: true
      },
      '/export': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
