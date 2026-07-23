import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';
import path from 'path';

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
	resolve: {
		alias: {
			'y-protocols/awareness': path.resolve('node_modules/y-protocols/awareness.js'),
			'y-protocols': path.resolve('node_modules/y-protocols'),
			// AG Grid 35+ uses package.json exports, no alias needed
			// Custom components overlay path (inside Docker container: /app/custom/components)
			$custom: path.resolve(__dirname, 'custom/components')
		}
	},
	optimizeDeps: {
		include: ['yjs', 'y-prosemirror'],
		esbuildOptions: {
			resolveExtensions: ['.js', '.mjs', '.ts']
		}
	},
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
		// ✅ Allow serving files from custom directory
		fs: {
			allow: ['.', '../custom', 'custom', '/app/custom'],
			strict: false
		},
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
				target: 'http://localhost:9090',  // Backend runs in same container
				changeOrigin: true,
				secure: false,
				rewrite: (path) => path,  // Giữ nguyên path
				// N9-CUSTOM: the terminal xterm session (/api/v1/terminals/{id}/api/terminals/{sid})
				// is a WebSocket upgrade under this same /api prefix. Without ws:true, Vite's dev
				// proxy never forwards the HTTP `upgrade` event for this route, so the browser's
				// WebSocket handshake just hangs forever (no onopen/onerror/onclose) — the only
				// other ws:true rule below is scoped to Socket.IO's dedicated /ws path.
				ws: true
			},
			'/ollama': {
				target: 'http://localhost:9090',
				changeOrigin: true,
				secure: false
			},
			'/openai': {
				target: 'http://localhost:9090',
				changeOrigin: true,
				secure: false
			},
			'/static': {
				target: 'http://localhost:9090',
				changeOrigin: true,
				secure: false
			},
			'/ws': {
				target: 'ws://localhost:9090',
				ws: true
			}
		}
	}
});
