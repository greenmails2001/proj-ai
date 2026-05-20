/**
 * Claude Artifacts - Directive Parser & Utilities
 *
 * Purpose: Parse :::artifact{...} directives from LLM output
 * Location: /u01/apps/n9/sources/webui-source/src/lib/utils/artifacts.ts
 *
 * Features:
 * - Extract artifacts from text
 * - Auto-detect code blocks (if settings enabled)
 * - Download artifact to file
 * - Copy artifact to clipboard
 */

export interface ArtifactAttributes {
	identifier: string;
	type:
		| 'text/html'
		| 'text/markdown'
		| 'text/mermaid'
		| 'text/latex'
		| 'text/csv'
		| 'image/svg+xml'
		| 'application/vnd.svelte.dashboard'
		| 'application/vnd.react'
		| 'application/vnd.chart'
		| 'application/vnd.code'
		| 'application/json'
		| 'application/vnd.bpmn+xml'
		// New document types for LangGraph integration
		| 'application/pdf'
		| 'application/vnd.docx'
		| 'application/vnd.xlsx'
		| 'image/png'
		| 'image/jpeg';
	title: string;
	language?: string;
}

export interface Artifact {
	id: string;
	identifier: string;
	type: ArtifactAttributes['type'];
	title: string;
	content: string;
	language?: string;
	createdAt: Date;
	version: number;
	metadata?: Record<string, any>; // For BPMN NODE_STATES and other artifact-specific data
}

/**
 * Parse single artifact directive from text (convenience wrapper)
 *
 * Returns first artifact found, or null if none
 */
export function parseArtifact(text: string): Artifact | null {
	const result = extractArtifacts(text);
	return result.artifacts.length > 0 ? result.artifacts[0] : null;
}

/**
 * Parse :::artifact{...} directive from text
 *
 * Example:
 * :::artifact{identifier="chart-1" type="text/html" title="Revenue Chart"}
 * <html>...</html>
 * :::
 */
export function extractArtifacts(text: string): {
	cleanText: string;
	artifacts: Artifact[];
} {
	const artifactRegex = /:::artifact\{([^}]+)\}\s*([\s\S]*?)\s*:::/g;
	const artifacts: Artifact[] = [];
	let cleanText = text;

	let match;
	while ((match = artifactRegex.exec(text)) !== null) {
		const attrs = parseAttributes(match[1]);
		const rawContent = match[2].trim();

		// Validate required attributes
		if (!attrs.identifier || !attrs.type || !attrs.title) {
			console.warn('Skipping invalid artifact directive:', match[0]);
			continue;
		}

		// Create artifact object
		const artifact: Artifact = {
			id: generateUUID(),
			identifier: attrs.identifier,
			type: attrs.type as ArtifactAttributes['type'],
			title: attrs.title,
			content: rawContent,
			language: attrs.language,
			createdAt: new Date(),
			version: 1
		};

		// Extract BPMN-specific metadata if applicable
		if (artifact.type === 'application/vnd.bpmn+xml') {
			const nodeStates = extractBpmnNodeStates(rawContent);
			if (nodeStates) {
				artifact.metadata = { nodeStates };
			}
		}

		artifacts.push(artifact);

		// Remove directive from text
		cleanText = cleanText.replace(match[0], '');
	}

	return {
		cleanText: cleanText.trim(),
		artifacts
	};
}

/**
 * Parse attributes from directive string
 *
 * Example: identifier="chart-1" type="text/html" title="Chart"
 * Returns: { identifier: "chart-1", type: "text/html", title: "Chart" }
 */
function parseAttributes(attrString: string): Record<string, string> {
	const attrs: Record<string, string> = {};
	const attrRegex = /(\w+)="([^"]*)"/g;

	let match;
	while ((match = attrRegex.exec(attrString)) !== null) {
		attrs[match[1]] = match[2];
	}

	return attrs;
}

/**
 * Extract NODE_STATES from BPMN XML HTML comment
 *
 * Searches for <!-- NODE_STATES: {...} --> comment in BPMN XML content
 * and parses the JSON object containing node states.
 *
 * Example:
 * <!-- NODE_STATES: {"node_123": "completed", "node_456": "active"} -->
 *
 * @param bpmnXml - BPMN XML content with embedded NODE_STATES comment
 * @returns Parsed node states object, or null if not found or invalid
 */
export function extractBpmnNodeStates(bpmnXml: string): Record<string, string> | null {
	try {
		// Match HTML comment with NODE_STATES: followed by JSON object
		const nodeStatesRegex = /<!--\s*NODE_STATES:\s*(\{[^}]*\})\s*-->/;
		const match = bpmnXml.match(nodeStatesRegex);

		if (!match || !match[1]) {
			return null;
		}

		// Parse JSON object from comment
		const nodeStates = JSON.parse(match[1]);

		// Validate it's an object with string keys and values
		if (typeof nodeStates !== 'object' || nodeStates === null) {
			console.warn('NODE_STATES is not a valid object');
			return null;
		}

		return nodeStates;
	} catch (error) {
		console.warn('Failed to parse NODE_STATES from BPMN XML:', error);
		return null;
	}
}

/**
 * Auto-detect code blocks as artifacts (if enabled in settings)
 *
 * Example:
 * ```html
 * <html>...</html>
 * ```
 *
 * Becomes artifact with type="text/html"
 */
export function detectCodeBlockArtifacts(
	text: string,
	enabled: boolean
): {
	cleanText: string;
	artifacts: Artifact[];
} {
	if (!enabled) {
		return { cleanText: text, artifacts: [] };
	}

	const codeBlockRegex = /```(\w+)\s*([\s\S]*?)```/g;
	const artifacts: Artifact[] = [];
	let cleanText = text;

	let match;
	let counter = 1;

	while ((match = codeBlockRegex.exec(text)) !== null) {
		const language = match[1];
		const content = match[2].trim();

		// Only convert HTML and Mermaid code blocks
		if (language === 'html' || language === 'mermaid') {
			const artifact: Artifact = {
				id: generateUUID(),
				identifier: `auto-${language}-${counter++}`,
				type: language === 'html' ? 'text/html' : 'text/mermaid',
				title: `${language.toUpperCase()} Content`,
				content: content,
				language: language,
				createdAt: new Date(),
				version: 1
			};

			artifacts.push(artifact);

			// Optionally remove code block from text
			// cleanText = cleanText.replace(match[0], '');
		}
	}

	return {
		cleanText,
		artifacts
	};
}

/**
 * Download artifact as file
 *
 * @param artifact - Artifact to download
 * @param filename - Optional custom filename
 */
export function downloadArtifact(artifact: Artifact, filename?: string): void {
	const extension = getFileExtension(artifact.type);
	const defaultFilename = `${artifact.identifier}.${extension}`;
	const finalFilename = filename || defaultFilename;

	const blob = new Blob([artifact.content], {
		type: getMimeType(artifact.type)
	});

	const url = URL.createObjectURL(blob);
	const a = document.createElement('a');
	a.href = url;
	a.download = finalFilename;
	document.body.appendChild(a);
	a.click();
	document.body.removeChild(a);
	URL.revokeObjectURL(url);
}

/**
 * Copy artifact content to clipboard
 *
 * @param artifact - Artifact to copy
 * @returns Promise that resolves when copy is successful
 */
export async function copyArtifactToClipboard(artifact: Artifact): Promise<void> {
	try {
		await navigator.clipboard.writeText(artifact.content);
	} catch (error) {
		console.error('Failed to copy to clipboard:', error);
		throw error;
	}
}

/**
 * Get file extension for artifact type
 */
function getFileExtension(type: ArtifactAttributes['type']): string {
	switch (type) {
		case 'text/html':
			return 'html';
		case 'text/markdown':
			return 'md';
		case 'text/mermaid':
			return 'mmd';
		case 'text/latex':
			return 'tex';
		case 'text/csv':
			return 'csv';
		case 'image/svg+xml':
			return 'svg';
		case 'application/vnd.bpmn+xml':
			return 'bpmn';
		case 'application/vnd.svelte.dashboard':
		case 'application/vnd.chart':
		case 'application/json':
			return 'json';
		case 'application/vnd.react':
			return 'jsx';
		case 'application/vnd.code':
			return 'txt';
		// New document types
		case 'application/pdf':
			return 'pdf';
		case 'application/vnd.docx':
			return 'docx';
		case 'application/vnd.xlsx':
			return 'xlsx';
		case 'image/png':
			return 'png';
		case 'image/jpeg':
			return 'jpg';
		default:
			return 'txt';
	}
}

/**
 * Get MIME type for artifact type
 */
function getMimeType(type: ArtifactAttributes['type']): string {
	switch (type) {
		case 'text/html':
			return 'text/html';
		case 'text/markdown':
			return 'text/markdown';
		case 'text/mermaid':
		case 'text/latex':
		case 'text/csv':
			return 'text/plain';
		case 'image/svg+xml':
			return 'image/svg+xml';
		case 'application/vnd.bpmn+xml':
			return 'application/xml';
		case 'application/vnd.svelte.dashboard':
		case 'application/vnd.chart':
		case 'application/json':
			return 'application/json';
		case 'application/vnd.react':
		case 'application/vnd.code':
			return 'text/plain';
		// New document types
		case 'application/pdf':
			return 'application/pdf';
		case 'application/vnd.docx':
			return 'application/vnd.openxmlformats-officedocument.wordprocessingml.document';
		case 'application/vnd.xlsx':
			return 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet';
		case 'image/png':
			return 'image/png';
		case 'image/jpeg':
			return 'image/jpeg';
		default:
			return 'text/plain';
	}
}

/**
 * Generate UUID v4
 */
function generateUUID(): string {
	return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function (c) {
		const r = (Math.random() * 16) | 0;
		const v = c === 'x' ? r : (r & 0x3) | 0x8;
		return v.toString(16);
	});
}

/**
 * Validate artifact type
 */
export function isValidArtifactType(type: string): type is ArtifactAttributes['type'] {
	return [
		'text/html',
		'text/markdown',
		'text/mermaid',
		'text/latex',
		'text/csv',
		'image/svg+xml',
		'application/vnd.svelte.dashboard',
		'application/vnd.react',
		'application/vnd.chart',
		'application/vnd.code',
		'application/json',
		'application/vnd.bpmn+xml',
		// New document types for LangGraph integration
		'application/pdf',
		'application/vnd.docx',
		'application/vnd.xlsx',
		'image/png',
		'image/jpeg'
	].includes(type);
}

/**
 * Convert base64 content to Blob URL
 * Used for binary artifacts (PDF, DOCX, XLSX, images)
 *
 * @param base64Content - Base64 encoded content (with or without data URI prefix)
 * @param mimeType - MIME type for the blob
 * @returns Blob URL that can be used in viewers
 */
export function base64ToBlobUrl(base64Content: string, mimeType: string): string {
	// Remove data URI prefix if present
	const base64Data = base64Content.includes(',')
		? base64Content.split(',')[1]
		: base64Content;

	// Decode base64 to binary
	const byteCharacters = atob(base64Data);
	const byteNumbers = new Array(byteCharacters.length);
	for (let i = 0; i < byteCharacters.length; i++) {
		byteNumbers[i] = byteCharacters.charCodeAt(i);
	}
	const byteArray = new Uint8Array(byteNumbers);

	// Create blob and URL
	const blob = new Blob([byteArray], { type: mimeType });
	return URL.createObjectURL(blob);
}

/**
 * Check if artifact type is a binary document type
 */
export function isBinaryArtifactType(type: string): boolean {
	return [
		'application/pdf',
		'application/vnd.docx',
		'application/vnd.xlsx',
		'image/png',
		'image/jpeg'
	].includes(type);
}
