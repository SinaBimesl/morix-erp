import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { fileURLToPath } from 'node:url';
// @ts-expect-error The asset preflight is also a standalone Node deployment script.
import { ownerAssets } from './scripts/assets.mjs';

export default defineConfig({
  plugins: [react(), tailwindcss(), ownerAssets()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  cacheDir: process.env.MORIX_VITE_CACHE_DIR || 'node_modules/.vite',
  server: {
    port: 5173,
    proxy: {
      '/api': { target: process.env.MORIX_API_TARGET || 'http://127.0.0.1:8000' },
      '/health': { target: process.env.MORIX_API_TARGET || 'http://127.0.0.1:8000' },
    },
  },
  test: {
    environment: 'jsdom',
    setupFiles: './tests/setup.ts',
    exclude: ['tests/e2e/**', 'node_modules/**'],
  },
});
