import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

import { viteStaticCopy } from 'vite-plugin-static-copy';

export default defineConfig({
	plugins: [
		sveltekit(),
		viteStaticCopy({
			targets: [
				{
					src: 'node_modules/onnxruntime-web/dist/*.jsep.*',

					dest: 'wasm'
				}
			]
		})
	],
	define: {
		APP_VERSION: JSON.stringify(process.env.npm_package_version),
		APP_BUILD_HASH: JSON.stringify(process.env.APP_BUILD_HASH || 'dev-build')
	},
	build: {
		sourcemap: true
	},
	worker: {
		format: 'es'
	},
	esbuild: {
		pure: process.env.ENV === 'dev' ? [] : ['console.log', 'console.debug', 'console.error']
	},
	// 🔥 Thêm phần này để proxy FE → BE trong dev
	server: {
		host: '0.0.0.0',
		port: 5173,
		// ✅ 20251020: Thêm dòng này
		allowedHosts: true,
		// ✅ Khi truy cập qua domain/proxy, set origin khớp URL public
		origin: 'http://webai.hbcg.vn:7900',
		// ✅ Đảm bảo HMR websocket trỏ đúng về domain ngoài
		hmr: {
			host: 'webai.hbcg.vn',
			clientPort: 7900,
			protocol: 'ws'
		},
		// hoặc nếu Vite không nhận allowedHosts, thêm dòng này:
		strictPort: false,
		cors: true,
		proxy: {
			'/api': {
				target: 'http://open-webui:9090',  // Internal container port
				changeOrigin: true,
				secure: false,
				rewrite: (path) => path  // Giữ nguyên path
			},
			'/static': {
				target: 'http://open-webui:9090',
				changeOrigin: true,
				secure: false
			},
			'/ws': {
				target: 'ws://open-webui:9090',
				ws: true
			}
		}
	}
});
