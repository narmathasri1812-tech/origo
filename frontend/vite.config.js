import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  return {
    plugins: [react()],
    define: { 'import.meta.env.VITE_BACKEND_PENDING': JSON.stringify(env.NETLIFY === 'true' && !env.BACKEND_ORIGIN) },
    server: {
      port: 5173,
      strictPort: true,
      proxy: { '/api': { target: env.VITE_PROXY_TARGET || 'http://127.0.0.1:8000', changeOrigin: true } }
    },
    test: { environment: 'jsdom' }
  };
});
