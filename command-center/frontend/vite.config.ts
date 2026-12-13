import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import path from 'node:path'

const nm = (pkg: string) => path.resolve(__dirname, 'node_modules', pkg)

export default defineConfig({
  plugins: [react()],
  base: './',
  resolve: {
    alias: {
      '@cc': path.resolve(__dirname, '..'),
      react: nm('react'),
      'react-dom': nm('react-dom'),
      'lucide-react': nm('lucide-react'),
      'framer-motion': nm('framer-motion'),
      '@xterm/xterm': nm('@xterm/xterm'),
      '@xterm/addon-fit': nm('@xterm/addon-fit'),
      '@monaco-editor/react': nm('@monaco-editor/react'),
      '@xyflow/react': nm('@xyflow/react'),
      '@tauri-apps/api': nm('@tauri-apps/api'),
    },
  },
  server: {
    port: 1420,
    strictPort: true,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/ws': { target: 'ws://127.0.0.1:8000', ws: true },
    },
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
    rollupOptions: {
      output: {
        manualChunks: {
          'react-vendor': ['react', 'react-dom'],
          'ui-vendor': ['lucide-react', 'framer-motion'],
        },
      },
    },
  },
})
