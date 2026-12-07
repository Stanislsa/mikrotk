import { defineConfig } from 'vitest/config';
import { resolve } from 'path';
import { fileURLToPath } from 'url';

const root = fileURLToPath(new URL('.', import.meta.url));

export default defineConfig({
  root,
  publicDir: resolve(root, 'public'),
  server: {
    host: '127.0.0.1',
    port: 5173,
    open: false,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      }
    }
  },
  build: {
    outDir: 'dist',
    sourcemap: true,
    rollupOptions: {
      input: {
        main: resolve(root, 'index.html')
      }
    }
  },
  resolve: {
    alias: {
      '@': resolve(root, 'src'),
      '@assets': resolve(root, 'src/assets'),
      '@styles': resolve(root, 'src/styles'),
      '@components': resolve(root, 'src/components'),
      '@layouts': resolve(root, 'src/layouts'),
      '@pages': resolve(root, 'src/pages'),
      '@services': resolve(root, 'src/services'),
      '@modules': resolve(root, 'src/modules'),
      '@utils': resolve(root, 'src/utils')
    }
  },
  test: { include: ['tests/unit/**/*.test.js'], environment: 'node', restoreMocks: true },
});
