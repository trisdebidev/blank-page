import { fileURLToPath, URL } from 'node:url';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

const apiProxy = process.env.VITE_API_PROXY || 'http://localhost:8000';
const hmrClientPort = Number(process.env.HMR_CLIENT_PORT || 0);

export default defineConfig({
  plugins: [react(), tailwindcss()],

  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },

  server: {
    port: 5173,
    strictPort: true,
    host: true,
    open: false,
    watch: {
      usePolling: true,
      interval: 200,
    },
    hmr: hmrClientPort > 0 ? { clientPort: hmrClientPort } : undefined,
    proxy: {
      '/api': {
        target: apiProxy,
      },
    },
  },

  build: {
    outDir: 'build',
    sourcemap: false,
  },
});
