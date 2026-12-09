/// <reference types="vitest/config" />
import path from 'node:path';
import react from '@vitejs/plugin-react';
import { defineConfig, loadEnv } from 'vite';

// Environment variables are read from the repository-level .env file so a single
// file configures both the backend and the frontend for a given worktree.
const repositoryRoot = path.resolve(__dirname, '..');

export default defineConfig(({ mode }) => {
  const env = { ...loadEnv(mode, repositoryRoot, ''), ...process.env };
  const backendHost = env.BACKEND_HOST || '127.0.0.1';
  const backendPort = env.BACKEND_PORT || '8000';
  const apiProxyTarget = env.API_PROXY_TARGET || `http://${backendHost}:${backendPort}`;
  const frontendPort = Number(env.FRONTEND_PORT || '5173');

  return {
    envDir: repositoryRoot,
    plugins: [react()],
    server: {
      host: env.FRONTEND_HOST || '127.0.0.1',
      port: frontendPort,
      strictPort: true,
      proxy: {
        '/api': { target: apiProxyTarget, changeOrigin: false },
      },
    },
    preview: {
      host: env.FRONTEND_HOST || '127.0.0.1',
      port: frontendPort,
      strictPort: true,
      proxy: {
        '/api': { target: apiProxyTarget, changeOrigin: false },
      },
    },
    test: {
      environment: 'jsdom',
      setupFiles: ['./src/test/setup.ts'],
      include: ['src/**/*.test.{ts,tsx}'],
      restoreMocks: true,
      env: { VITE_API_BASE_URL: '/api' },
    },
  };
});
