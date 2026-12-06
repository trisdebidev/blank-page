import { fileURLToPath, URL } from 'node:url';
import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

const apiProxy = process.env.VITE_API_PROXY || 'http://localhost:8000';
const hmrClientPort = Number(process.env.HMR_CLIENT_PORT || 0);

function posixPath(file: string): string {
  return file.replaceAll('\\', '/');
}

function isDevTestFile(file: string): boolean {
  const normalized = posixPath(file);
  return /(?:^|\/)tests\//.test(normalized) || /\.(?:test|spec)\.[cm]?[jt]sx?$/.test(normalized);
}

/** Ignore tests. Reconnect the HMR socket without reloading the document. */
function quietNonAppHmr(): Plugin {
  return {
    name: 'quiet-non-app-hmr',
    handleHotUpdate({ file }) {
      if (isDevTestFile(file)) {
        return [];
      }
    },
    transform(code, id) {
      const normalized = posixPath(id);
      const isViteClient =
        normalized.includes('/@vite/client') || normalized.endsWith('vite/dist/client/client.mjs');
      if (!isViteClient || !code.includes('waitForSuccessfulPing')) {
        return null;
      }
      const next = code.replace(
        /await waitForSuccessfulPing\(url\.href\);\s*location\.reload\(\);/,
        'await waitForSuccessfulPing(url.href); await transport.connect(createHMRHandler(handleMessage));',
      );
      if (next === code) {
        return null;
      }
      return { code: next, map: null };
    },
  };
}

export default defineConfig({
  plugins: [quietNonAppHmr(), react(), tailwindcss()],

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
      ignored: ['**/src/**/tests/**', '**/*.{test,spec}.{js,jsx,ts,tsx,mjs,cjs}'],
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
