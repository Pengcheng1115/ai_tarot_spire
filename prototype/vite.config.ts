import { defineConfig } from 'vite';

export default defineConfig({
  base: './',
  server: { fs: { allow: ['..'] }, port: 5178 },
  build: { outDir: 'dist', chunkSizeWarningLimit: 2000 },
});
