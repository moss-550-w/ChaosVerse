import { defineConfig } from 'vitest/config';
import vue from '@vitejs/plugin-vue';
import { fileURLToPath, URL } from 'node:url';
export default defineConfig({
    plugins: [vue()],
    resolve: {
        alias: {
            '@': fileURLToPath(new URL('./src', import.meta.url)),
        },
    },
    server: {
        port: 5173,
        proxy: {
            '/api': {
                target: 'http://localhost:8000',
                changeOrigin: true,
            },
        },
    },
    build: {
        rollupOptions: {
            output: {
                // 把体积最大的 three.js 与 naive-ui 拆为独立 vendor chunk，改善缓存与首屏。
                // 用函数式写法（而非对象字面量）规避 vitest/config 下 manualChunks 的 TS 重载冲突。
                manualChunks(id) {
                    if (id.includes('node_modules/three'))
                        return 'three';
                    if (id.includes('node_modules/naive-ui'))
                        return 'naive-ui';
                },
            },
        },
    },
    test: {
        environment: 'jsdom',
        globals: true,
        include: ['src/**/*.{test,spec}.ts'],
    },
});
