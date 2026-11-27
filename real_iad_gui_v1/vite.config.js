import { defineConfig, loadEnv } from 'vite';
export default defineConfig(({ mode }) => {
  const env=loadEnv(mode,process.cwd(),'');
  return {
    server: {
      host: '0.0.0.0',
      port: 5173,
      proxy: {
        '/backend': {
          target: env.VITE_API_BASE_URL || 'http://192.168.20.164:8000',
          changeOrigin: true,
          rewrite: (path) => path.replace(/^\/backend/, ''),
        },
      },
    },
  };
});
