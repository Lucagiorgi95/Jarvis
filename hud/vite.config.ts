import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  build: { target: 'es2022', assetsInlineLimit: 0 },
  // sviluppo: `npm run dev` con Jarvis acceso (JARVIS__API__DEV_ORIGINS=["http://localhost:5173"])
  server: { proxy: { '/ws': { target: 'ws://127.0.0.1:8765', ws: true } } },
  test: { environment: 'node' },
})
