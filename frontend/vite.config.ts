import { defineConfig, type Plugin } from 'vite';
import react from '@vitejs/plugin-react';

function applicationShellPrecache(): Plugin {
  return {
    name: 'vayu-application-shell-precache',
    apply: 'build' as const,
    generateBundle(_options, bundle) {
      const bundledAssets = Object.keys(bundle).filter((fileName) => fileName.startsWith('assets/'));
      const assets = [...new Set([
        '/', '/index.html', '/favicon.svg', '/manifest.webmanifest',
        ...bundledAssets.map((fileName) => `/${fileName}`),
      ])];
      this.emitFile({
        type: 'asset',
        fileName: 'precache-manifest.json',
        source: JSON.stringify({ schema_version: 1, assets }),
      });
    },
  };
}

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react(), applicationShellPrecache()],
  server: {
    port: 5173,
    host: '127.0.0.1',
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },
    },
  },
});
