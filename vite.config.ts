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
		// N9-CUSTOM: bind-mounted source on this host doesn't deliver inotify events to
		// Vite's watcher (inode drift) → edits weren't hot-reloaded. Poll instead.
		watch: { usePolling: true, interval: 400 },
		// ✅ 20251020: Thêm dòng này
		allowedHosts: true,
		// ✅ Allow serving files from custom directory
		fs: {
			allow: ['.', '../custom', 'custom', '/app/custom'],
			strict: false
		},
		// ✅ Origin matches the public URL (HTTPS tunnel via Cloudflare)
		origin: 'https://webai.proj.vn',
		// ✅ HMR WebSocket must use wss:// when page is loaded over HTTPS
		hmr: {
			host: 'webai.proj.vn',
			clientPort: 443,
			protocol: 'wss'
		},
		// hoặc nếu Vite không nhận allowedHosts, thêm dòng này:
		strictPort: false,
		cors: true,
		proxy: {
			'/api': {
				target: 'http://localhost:9090',  // Backend runs in same container
				changeOrigin: true,
				secure: false,
				xfwd: true,  // Forward X-Forwarded-* headers so backend sees real Host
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
				secure: false,
				xfwd: true
			},
			'/openai': {
				target: 'http://localhost:9090',
				changeOrigin: true,
				secure: false,
				xfwd: true
			},
			'/static': {
				target: 'http://localhost:9090',
				changeOrigin: true,
				secure: false,
				xfwd: true
			},
			// OAuth/OIDC routes (login + callback handled by backend)
			// changeOrigin:false → backend sees real Host (e.g. webai.proj.vn)
			// so redirect_uri uses public URL, not localhost:9090
			'/oauth': {
				target: 'http://localhost:9090',
				changeOrigin: false,
				secure: false,
				xfwd: true
			},
			// Health + auth callbacks
			'/health': {
				target: 'http://localhost:9090',
				changeOrigin: true,
				secure: false,
				xfwd: true
			},
			// N9 platform cross-app URL config (D5.7 + D10.3)
			'/n9-config.js': {
				target: 'http://localhost:9090',
				changeOrigin: true,
				secure: false,
				xfwd: true
			},
			'/ws': {
				target: 'ws://localhost:9090',
				ws: true
			}
		}
	}
});
