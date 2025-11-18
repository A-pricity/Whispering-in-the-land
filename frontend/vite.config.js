import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { fileURLToPath, URL } from 'node:url'
import autoprefixer from 'autoprefixer'

// https://vite.dev/config/
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': fileURLToPath(new URL('./src', import.meta.url))
    }
  },
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      },
      '/ws': {
        target: 'ws://localhost:8000',
        ws: true
      }
    }
  },
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    sourcemap: false,
    chunkSizeWarningLimit: 1500,
    // 添加浏览器兼容性配置
    target: ['es2015', 'chrome63', 'firefox67', 'safari12', 'edge79'],
    // 确保CSS兼容性
    cssTarget: ['chrome63', 'firefox67', 'safari12', 'edge79']
  },
  // 添加CSS预处理器配置以确保兼容性
  css: {
    postcss: {
      plugins: [
        // 自动添加浏览器前缀
        autoprefixer({
          overrideBrowserslist: [
            'Chrome >= 63',
            'Firefox >= 67', 
            'Safari >= 12',
            'Edge >= 79',
            'iOS >= 12',
            'Android >= 7'
          ]
        })
      ]
    }
  }
})