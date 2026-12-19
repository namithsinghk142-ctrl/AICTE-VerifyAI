import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  server: {
    host: '127.0.0.1',
    // Serve the API from the same address as the page. Otherwise the browser treats them as
    // two sites and drops the login cookie.
    proxy: {
      '/api': process.env.BACKEND_URL ?? 'http://127.0.0.1:8000',
    },
  },
  plugins: [
    tailwindcss(),
    react(),
  ],
})
