<script lang="ts">
	/**
	 * CAD Viewer Plugin
	 *
	 * Uses Three.js to render CAD files (DXF, DWG, STL, OBJ).
	 * Supports pan, zoom, rotate controls.
	 */
	import { onMount, onDestroy } from 'svelte';
	import type { ViewerProps, PreviewState } from '../types';

	export let file: ViewerProps['file'];
	export let height: string = '100%';
	export let showToolbar: boolean = true;
	export let onLoadStart: ViewerProps['onLoadStart'] = undefined;
	export let onLoadComplete: ViewerProps['onLoadComplete'] = undefined;
	export let onError: ViewerProps['onError'] = undefined;

	let state: PreviewState = {
		loading: true,
		error: null,
		progress: 0
	};

	let containerEl: HTMLDivElement;
	let canvasEl: HTMLCanvasElement;

	let scene: any;
	let camera: any;
	let renderer: any;
	let controls: any;
	let animationId: number;

	// Load Three.js and required modules
	const loadThreeJs = async (): Promise<any> => {
		if ((window as any).THREE) {
			return (window as any).THREE;
		}

		// Load Three.js
		await new Promise<void>((resolve, reject) => {
			const script = document.createElement('script');
			script.src = 'https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';
			script.onload = () => resolve();
			script.onerror = () => reject(new Error('Failed to load Three.js'));
			document.head.appendChild(script);
		});

		// Load OrbitControls
		await new Promise<void>((resolve, reject) => {
			const script = document.createElement('script');
			script.src =
				'https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js';
			script.onload = () => resolve();
			script.onerror = () => reject(new Error('Failed to load OrbitControls'));
			document.head.appendChild(script);
		});

		return (window as any).THREE;
	};

	// Load DXF parser
	const loadDxfParser = async (): Promise<any> => {
		if ((window as any).DxfParser) {
			return (window as any).DxfParser;
		}

		await new Promise<void>((resolve, reject) => {
			const script = document.createElement('script');
			script.src = 'https://cdn.jsdelivr.net/npm/dxf-parser@1.1.2/dist/dxf-parser.min.js';
			script.onload = () => resolve();
			script.onerror = () => reject(new Error('Failed to load DXF parser'));
			document.head.appendChild(script);
		});

		return (window as any).DxfParser;
	};

	const initScene = (THREE: any) => {
		const width = containerEl.clientWidth;
		const height = containerEl.clientHeight;

		// Scene
		scene = new THREE.Scene();
		scene.background = new THREE.Color(0x1a1a1a);

		// Camera
		camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 10000);
		camera.position.set(0, 0, 500);

		// Renderer
		renderer = new THREE.WebGLRenderer({ canvas: canvasEl, antialias: true });
		renderer.setSize(width, height);
		renderer.setPixelRatio(window.devicePixelRatio);

		// Controls
		controls = new THREE.OrbitControls(camera, canvasEl);
		controls.enableDamping = true;
		controls.dampingFactor = 0.05;

		// Lights
		const ambientLight = new THREE.AmbientLight(0xffffff, 0.6);
		scene.add(ambientLight);

		const directionalLight = new THREE.DirectionalLight(0xffffff, 0.8);
		directionalLight.position.set(100, 100, 100);
		scene.add(directionalLight);

		// Grid helper
		const gridHelper = new THREE.GridHelper(1000, 50, 0x444444, 0x333333);
		gridHelper.rotation.x = Math.PI / 2;
		scene.add(gridHelper);

		// Start animation loop
		animate();
	};

	const animate = () => {
		animationId = requestAnimationFrame(animate);
		controls?.update();
		renderer?.render(scene, camera);
	};

	const loadDxf = async (THREE: any, content: string) => {
		const DxfParser = await loadDxfParser();
		const parser = new DxfParser();
		const dxf = parser.parseSync(content);

		if (!dxf || !dxf.entities) {
			throw new Error('Invalid DXF file');
		}

		const group = new THREE.Group();

		// Color map for DXF layers
		const getColor = (entity: any) => {
			const colors: Record<number, number> = {
				1: 0xff0000, // Red
				2: 0xffff00, // Yellow
				3: 0x00ff00, // Green
				4: 0x00ffff, // Cyan
				5: 0x0000ff, // Blue
				6: 0xff00ff, // Magenta
				7: 0xffffff // White
			};
			return colors[entity.colorIndex] || 0x00ff00;
		};

		for (const entity of dxf.entities) {
			const color = getColor(entity);
			const material = new THREE.LineBasicMaterial({ color });

			if (entity.type === 'LINE') {
				const geometry = new THREE.BufferGeometry().setFromPoints([
					new THREE.Vector3(entity.vertices[0].x, entity.vertices[0].y, entity.vertices[0].z || 0),
					new THREE.Vector3(entity.vertices[1].x, entity.vertices[1].y, entity.vertices[1].z || 0)
				]);
				const line = new THREE.Line(geometry, material);
				group.add(line);
			} else if (entity.type === 'LWPOLYLINE' || entity.type === 'POLYLINE') {
				const points = entity.vertices.map(
					(v: any) => new THREE.Vector3(v.x, v.y, v.z || 0)
				);
				if (entity.shape) {
					points.push(points[0]); // Close the shape
				}
				const geometry = new THREE.BufferGeometry().setFromPoints(points);
				const line = new THREE.Line(geometry, material);
				group.add(line);
			} else if (entity.type === 'CIRCLE') {
				const geometry = new THREE.CircleGeometry(entity.radius, 64);
				geometry.translate(entity.center.x, entity.center.y, entity.center.z || 0);
				const edges = new THREE.EdgesGeometry(geometry);
				const line = new THREE.LineSegments(edges, material);
				group.add(line);
			} else if (entity.type === 'ARC') {
				const curve = new THREE.EllipseCurve(
					entity.center.x,
					entity.center.y,
					entity.radius,
					entity.radius,
					THREE.MathUtils.degToRad(entity.startAngle),
					THREE.MathUtils.degToRad(entity.endAngle),
					false
				);
				const points = curve.getPoints(50);
				const geometry = new THREE.BufferGeometry().setFromPoints(
					points.map((p) => new THREE.Vector3(p.x, p.y, entity.center.z || 0))
				);
				const line = new THREE.Line(geometry, material);
				group.add(line);
			}
		}

		scene.add(group);

		// Fit to view
		const box = new THREE.Box3().setFromObject(group);
		const center = box.getCenter(new THREE.Vector3());
		const size = box.getSize(new THREE.Vector3());
		const maxDim = Math.max(size.x, size.y, size.z);

		camera.position.set(center.x, center.y, center.z + maxDim * 1.5);
		controls.target.copy(center);
		controls.update();
	};

	const loadCad = async () => {
		state.loading = true;
		state.error = null;
		onLoadStart?.();

		try {
			const THREE = await loadThreeJs();

			if (!containerEl || !canvasEl) {
				throw new Error('Container not ready');
			}

			initScene(THREE);

			// Extract token from URL for authorization
			const url = new URL(file.url, window.location.origin);
			const token = url.searchParams.get('token');

			const headers: HeadersInit = {};
			if (token) {
				headers['Authorization'] = `Bearer ${token}`;
			}

			// Fetch file content
			const response = await fetch(file.url, { headers });
			if (!response.ok) {
				throw new Error(`HTTP ${response.status}: ${response.statusText}`);
			}

			const ext = file.extension.toLowerCase();

			if (ext === 'dxf') {
				const content = await response.text();
				await loadDxf(THREE, content);
			} else if (ext === 'stl') {
				// STL support would go here
				throw new Error('STL support coming soon');
			} else if (ext === 'obj') {
				// OBJ support would go here
				throw new Error('OBJ support coming soon');
			} else {
				throw new Error(`Unsupported CAD format: ${ext}`);
			}

			state.loading = false;
			onLoadComplete?.();
		} catch (e: any) {
			state.loading = false;
			state.error = e.message || 'Failed to load CAD file';
			onError?.(e);
		}
	};

	const resetView = () => {
		if (camera && controls) {
			camera.position.set(0, 0, 500);
			controls.target.set(0, 0, 0);
			controls.update();
		}
	};

	const handleResize = () => {
		if (!containerEl || !camera || !renderer) return;

		const width = containerEl.clientWidth;
		const height = containerEl.clientHeight;

		camera.aspect = width / height;
		camera.updateProjectionMatrix();
		renderer.setSize(width, height);
	};

	onMount(() => {
		loadCad();
		window.addEventListener('resize', handleResize);
	});

	onDestroy(() => {
		window.removeEventListener('resize', handleResize);
		if (animationId) {
			cancelAnimationFrame(animationId);
		}
		if (renderer) {
			renderer.dispose();
		}
	});
</script>

<div class="cad-viewer" style="height: {height}">
	{#if showToolbar && !state.loading && !state.error}
		<div class="toolbar">
			<button on:click={resetView} title="Reset View">
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"
					/>
				</svg>
			</button>

			<div class="separator" />

			<span class="hint">🖱️ Drag to rotate • Scroll to zoom • Shift+drag to pan</span>

			<div class="spacer" />

			<button on:click={() => window.open(file.url, '_blank')} title="Download">
				<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
					<path
						stroke-linecap="round"
						stroke-linejoin="round"
						stroke-width="2"
						d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
					/>
				</svg>
			</button>
		</div>
	{/if}

	<div class="content" bind:this={containerEl}>
		{#if state.loading}
			<div class="loading">
				<div class="spinner" />
				<span>Loading CAD file...</span>
			</div>
		{:else if state.error}
			<div class="error">
				<span>📐</span>
				<span>{state.error}</span>
				<button class="download-btn" on:click={() => window.open(file.url, '_blank')}>
					Download file
				</button>
			</div>
		{/if}

		<canvas bind:this={canvasEl} class:hidden={state.loading || state.error} />
	</div>
</div>

<style>
	.cad-viewer {
		display: flex;
		flex-direction: column;
		background: #1a1a1a;
		border-radius: 8px;
		overflow: hidden;
	}

	.toolbar {
		display: flex;
		align-items: center;
		gap: 0.5rem;
		padding: 0.5rem 1rem;
		background: #252525;
		border-bottom: 1px solid #333;
	}

	.toolbar button {
		display: flex;
		align-items: center;
		justify-content: center;
		width: 32px;
		height: 32px;
		background: transparent;
		border: none;
		border-radius: 4px;
		color: #ccc;
		cursor: pointer;
		transition: all 0.2s;
	}

	.toolbar button:hover {
		background: #333;
		color: white;
	}

	.hint {
		font-size: 0.75rem;
		color: #888;
	}

	.separator {
		width: 1px;
		height: 20px;
		background: #333;
		margin: 0 0.5rem;
	}

	.spacer {
		flex: 1;
	}

	.content {
		flex: 1;
		position: relative;
		overflow: hidden;
	}

	canvas {
		width: 100%;
		height: 100%;
		display: block;
	}

	canvas.hidden {
		display: none;
	}

	.loading,
	.error {
		position: absolute;
		inset: 0;
		display: flex;
		flex-direction: column;
		align-items: center;
		justify-content: center;
		gap: 1rem;
		color: #888;
	}

	.spinner {
		width: 40px;
		height: 40px;
		border: 4px solid #333;
		border-top-color: #00ff00;
		border-radius: 50%;
		animation: spin 1s linear infinite;
	}

	@keyframes spin {
		to {
			transform: rotate(360deg);
		}
	}

	.error span:first-child {
		font-size: 3rem;
	}

	.download-btn {
		margin-top: 0.5rem;
		padding: 0.5rem 1rem;
		background: #00cc00;
		color: black;
		border: none;
		border-radius: 4px;
		cursor: pointer;
		font-weight: 500;
	}

	.download-btn:hover {
		background: #00ff00;
	}
</style>
