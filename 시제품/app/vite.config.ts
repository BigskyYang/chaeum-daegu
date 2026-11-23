/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// 한 파일짜리 시연본을 만들기 위해 경로를 상대 경로로 두고, CSS와 JS를 각각 한 덩어리로 묶는다.
export default defineConfig({
  base: './',
  plugins: [react()],
  build: { cssCodeSplit: false, assetsInlineLimit: 100000000 },
  test: { environment: 'jsdom', setupFiles: ['./src/setupTests.ts'], css: false },
})
