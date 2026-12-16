import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  // Та же раскладка, что у прежней сборки: Django берёт статику из build/static.
  build: { outDir: 'build', assetsDir: 'static' },
  // Порт 3000 разрешён в CORS_ALLOWED_ORIGINS.
  server: { port: 3000 },
  test: { environment: 'jsdom', globals: true, setupFiles: './src/setupTests.js' },
});
