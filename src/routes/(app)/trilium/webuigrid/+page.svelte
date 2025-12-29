<script lang="ts">
import { WEBUI_NAME } from "$lib/stores";
let sidebarOpen = true;
</script>

<svelte:head>
	<title>WebUI Grid Documentation - {$WEBUI_NAME}</title>
</svelte:head>

<div class="docs-page">
	<aside class="sidebar">
		<h2>📊 WebUI Grid</h2>
		<nav>
			<a href="#intro">Introduction</a>
			<a href="#start">Getting Started</a>
			<a href="#renderers">Cell Renderers</a>
			<a href="#features">Features</a>
		</nav>
	</aside>

	<main class="content">
		<section id="intro">
			<h1>🎉 AG Grid Community - Enterprise Features</h1>
			<p>Build powerful grids without the $1,895/dev Enterprise license.</p>
			<a href="/admin/grid-demo" class="btn">🚀 View Live Demo</a>
		</section>

		<section id="start">
			<h2>🚀 Getting Started</h2>
			<pre>npm install ag-grid-community@latest xlsx</pre>
		</section>

		<section id="renderers">
			<h2>🎨 Cell Renderers</h2>
			<p>Avatar, Badge, Progress, Rating, and more.</p>
		</section>

		<section id="features">
			<h2>✨ Features</h2>
			<p>Quick Filter, Context Menu, Master-Detail, Excel Export.</p>
		</section>
	</main>
</div>

<style>
	.docs-page { display: flex; min-height: 100vh; background: #fafbfc; }
	.sidebar { width: 280px; background: white; border-right: 1px solid #e5e7eb; padding: 20px; }
	.sidebar h2 { color: #d97706; margin-bottom: 20px; }
	.sidebar nav { display: flex; flex-direction: column; gap: 10px; }
	.sidebar a { padding: 10px; border-radius: 6px; text-decoration: none; color: #374151; }
	.sidebar a:hover { background: #f3f4f6; }
	.content { flex: 1; max-width: 1000px; margin: 0 auto; padding: 40px; }
	section { margin-bottom: 60px; }
	h1 { font-size: 32px; margin-bottom: 20px; }
	h2 { font-size: 24px; margin-bottom: 16px; }
	.btn { display: inline-block; padding: 12px 24px; background: #d97706; color: white; border-radius: 8px; text-decoration: none; font-weight: 600; }
	.btn:hover { background: #b45309; }
	pre { background: #1f2937; color: #f3f4f6; padding: 16px; border-radius: 8px; font-family: Monaco, monospace; }
</style>
