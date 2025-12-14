<script lang="ts">
	/**
	 * ArtifactDetector.svelte
	 *
	 * Auto-detects code, diagrams, and documents in AI responses
	 * and extracts them for artifact panel rendering.
	 *
	 * Detection Patterns:
	 * - Code blocks: ```language\n...```
	 * - Mermaid diagrams: ```mermaid\n...```
	 * - Tables: Markdown tables
	 * - JSON/XML: Structured data
	 */

	export let content: string = '';
	export let onArtifactsDetected: (artifacts: Artifact[]) => void = () => {};

	interface Artifact {
		id: string;
		type: 'code' | 'diagram' | 'table' | 'document' | 'json' | 'xml';
		language?: string;
		title?: string;
		content: string;
		startIndex: number;
		endIndex: number;
	}

	// Detection regex patterns
	const patterns = {
		// Code blocks: ```python\ncode```
		codeBlock: /```(\w+)?\n([\s\S]*?)```/g,

		// Mermaid diagrams: ```mermaid\ndiagram```
		mermaid: /```mermaid\n([\s\S]*?)```/g,

		// Markdown tables: | Header | Header |
		table: /\|(?:[^\n|]*\|)+\n\|(?:\s*:?-+:?\s*\|)+\n(?:\|(?:[^\n|]*\|)+\n?)+/g,

		// JSON objects/arrays
		json: /```json\n([\s\S]*?)```/g,

		// XML documents
		xml: /```xml\n([\s\S]*?)```/g
	};

	// Auto-detect artifacts in content
	function detectArtifacts(text: string): Artifact[] {
		const artifacts: Artifact[] = [];
		let artifactCounter = 0;

		// Detect Mermaid diagrams first (before generic code blocks)
		let match;
		while ((match = patterns.mermaid.exec(text)) !== null) {
			artifacts.push({
				id: `artifact-${++artifactCounter}`,
				type: 'diagram',
				language: 'mermaid',
				title: 'Diagram',
				content: match[1].trim(),
				startIndex: match.index,
				endIndex: match.index + match[0].length
			});
		}

		// Reset regex
		patterns.mermaid.lastIndex = 0;

		// Detect JSON
		while ((match = patterns.json.exec(text)) !== null) {
			artifacts.push({
				id: `artifact-${++artifactCounter}`,
				type: 'json',
				language: 'json',
				title: 'JSON Data',
				content: match[1].trim(),
				startIndex: match.index,
				endIndex: match.index + match[0].length
			});
		}

		patterns.json.lastIndex = 0;

		// Detect XML
		while ((match = patterns.xml.exec(text)) !== null) {
			artifacts.push({
				id: `artifact-${++artifactCounter}`,
				type: 'xml',
				language: 'xml',
				title: 'XML Document',
				content: match[1].trim(),
				startIndex: match.index,
				endIndex: match.index + match[0].length
			});
		}

		patterns.xml.lastIndex = 0;

		// Detect code blocks (skip mermaid, json, xml already detected)
		while ((match = patterns.codeBlock.exec(text)) !== null) {
			const language = match[1] || 'plaintext';
			const codeContent = match[2].trim();

			// Skip if already detected as mermaid/json/xml
			if (language === 'mermaid' || language === 'json' || language === 'xml') {
				continue;
			}

			// Determine if it's a document or code
			const isDocument = language === 'markdown' || language === 'md' || language === 'txt';

			artifacts.push({
				id: `artifact-${++artifactCounter}`,
				type: isDocument ? 'document' : 'code',
				language: language,
				title: isDocument ? 'Document' : `${language.toUpperCase()} Code`,
				content: codeContent,
				startIndex: match.index,
				endIndex: match.index + match[0].length
			});
		}

		patterns.codeBlock.lastIndex = 0;

		// Detect tables
		while ((match = patterns.table.exec(text)) !== null) {
			artifacts.push({
				id: `artifact-${++artifactCounter}`,
				type: 'table',
				title: 'Table',
				content: match[0].trim(),
				startIndex: match.index,
				endIndex: match.index + match[0].length
			});
		}

		patterns.table.lastIndex = 0;

		// Sort by position in text
		artifacts.sort((a, b) => a.startIndex - b.startIndex);

		return artifacts;
	}

	// React to content changes
	$: {
		if (content && content.length > 0) {
			const detected = detectArtifacts(content);
			if (detected.length > 0) {
				onArtifactsDetected(detected);
			}
		}
	}
</script>

<!-- This component has no visual output - it's pure logic -->

<style>
	/* No styles needed - logic-only component */
</style>
