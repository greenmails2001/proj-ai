/**
 * Content Classifier - Determines how to display content
 *
 * Rules:
 * - Short content (<80 lines): Display inline in Frame A with copy icon
 * - Long markdown/mermaid/html/ppt/iframe: Display as artifact in Frame B
 * - Mixed content (thought + step + code): Inline Frame A, code details → Frame B
 */

export interface ContentClassification {
	type: 'inline' | 'artifact' | 'mixed';
	contentType: 'text' | 'markdown' | 'code' | 'html' | 'mermaid' | 'svg' | 'ppt' | 'iframe' | 'mixed';
	lineCount: number;
	shouldShowInlinePreview: boolean;
	shouldOpenArtifact: boolean;
	hasCodeBlocks: boolean;
	codeBlocks: CodeBlock[];
}

export interface CodeBlock {
	language: string;
	code: string;
	lineCount: number;
	startLine: number;
	isCollapsible: boolean; // >5 lines should be collapsible
}

// Artifact-worthy content types (should open in Frame B)
const ARTIFACT_TYPES = ['text/html', 'text/mermaid', 'application/svg+xml', 'text/svg', 'application/vnd.presentation'];

// Line threshold for inline display
const INLINE_LINE_THRESHOLD = 80;

// Code block collapse threshold (show preview, click to expand)
const CODE_COLLAPSE_THRESHOLD = 5;

/**
 * Count lines in content
 */
export function countLines(content: string): number {
	if (!content) return 0;
	return content.split('\n').length;
}

/**
 * Detect content type from content string
 */
export function detectContentType(content: string): ContentClassification['contentType'] {
	if (!content) return 'text';

	const trimmed = content.trim();

	// Check for HTML
	if (trimmed.includes('<!DOCTYPE html>') ||
		trimmed.includes('<html') ||
		(trimmed.startsWith('<') && trimmed.includes('</') && trimmed.includes('>'))) {
		return 'html';
	}

	// Check for Mermaid
	if (trimmed.startsWith('graph ') ||
		trimmed.startsWith('sequenceDiagram') ||
		trimmed.startsWith('classDiagram') ||
		trimmed.startsWith('flowchart') ||
		trimmed.startsWith('erDiagram') ||
		trimmed.startsWith('pie') ||
		trimmed.startsWith('gantt')) {
		return 'mermaid';
	}

	// Check for SVG
	if (trimmed.startsWith('<svg') || trimmed.includes('xmlns="http://www.w3.org/2000/svg"')) {
		return 'svg';
	}

	// Check for iframe
	if (trimmed.includes('<iframe')) {
		return 'iframe';
	}

	// Check for code blocks (markdown style)
	if (trimmed.includes('```')) {
		return 'code';
	}

	// Check for markdown elements
	if (trimmed.match(/^#{1,6}\s/m) || // Headers
		trimmed.includes('**') ||       // Bold
		trimmed.includes('__') ||       // Bold
		trimmed.includes('*') ||        // Italic
		trimmed.includes('[') && trimmed.includes('](') || // Links
		trimmed.match(/^\s*[-*+]\s/m) || // Unordered lists
		trimmed.match(/^\s*\d+\.\s/m)) { // Ordered lists
		return 'markdown';
	}

	return 'text';
}

/**
 * Extract code blocks from markdown content
 */
export function extractCodeBlocks(content: string): CodeBlock[] {
	const codeBlocks: CodeBlock[] = [];
	const codeBlockRegex = /```(\w*)\n([\s\S]*?)```/g;
	let match;
	let lineNumber = 1;
	let lastIndex = 0;

	while ((match = codeBlockRegex.exec(content)) !== null) {
		// Count lines before this code block
		const beforeMatch = content.slice(lastIndex, match.index);
		lineNumber += countLines(beforeMatch) - 1;

		const language = match[1] || 'text';
		const code = match[2];
		const blockLineCount = countLines(code);

		codeBlocks.push({
			language,
			code,
			lineCount: blockLineCount,
			startLine: lineNumber,
			isCollapsible: blockLineCount > CODE_COLLAPSE_THRESHOLD
		});

		lineNumber += blockLineCount + 2; // +2 for opening and closing ```
		lastIndex = match.index + match[0].length;
	}

	return codeBlocks;
}

/**
 * Check if content contains thought process or step markers
 */
export function hasThoughtOrSteps(content: string): boolean {
	const thoughtMarkers = [
		/thinking|thought|suy nghĩ/i,
		/step\s*\d+|bước\s*\d+/i,
		/\d+\.\s+(?:First|Then|Next|Finally|Đầu tiên|Sau đó|Tiếp theo|Cuối cùng)/i
	];

	return thoughtMarkers.some(regex => regex.test(content));
}

/**
 * Step interface for extracted steps
 */
export interface ExtractedStep {
	id: string;
	number: number;
	title: string;
	description?: string;
	status?: 'pending' | 'in_progress' | 'completed' | 'failed';
}

/**
 * Extract numbered steps from content with real-time status detection
 * Patterns:
 * - "Step 1: Title" or "Bước 1: Title"
 * - "**Step 1: Title**" (LangGraph server format)
 * - "1. Title" (numbered list)
 * - "First, ..." "Second, ..." etc.
 *
 * Status detection:
 * - Step has ✓ or content after header → completed
 * - Last step without ✓ → in_progress (while streaming)
 * - Steps not yet emitted → pending
 */
export function extractSteps(content: string, isStreaming: boolean = false): ExtractedStep[] {
	const steps: ExtractedStep[] = [];

	// Pattern 1: "**Step N: Title**" (LangGraph server markdown format)
	const langGraphPattern = /\*\*Step\s*(\d+):\s*([^*\n]+)\*\*/gi;
	let match;
	while ((match = langGraphPattern.exec(content)) !== null) {
		const num = parseInt(match[1], 10);
		const title = match[2].trim();

		// Check if this step has completion marker (✓ or content after it)
		const afterStepContent = content.slice(match.index + match[0].length);
		const nextStepMatch = afterStepContent.match(/\*\*Step\s*\d+:/i);
		const contentBetween = nextStepMatch
			? afterStepContent.slice(0, nextStepMatch.index).trim()
			: afterStepContent.trim();

		const hasContent = contentBetween.length > 10;
		const hasCheckmark = contentBetween.includes('✓') || contentBetween.includes('✔');

		// Clean up content - remove leading newlines
		// NOTE: Increased limit from 500 to 10000 to allow code blocks (mermaid, code) to be fully captured
		// Sub-blocks extraction relies on finding complete ``` code blocks
		const cleanedContent = contentBetween
			.replace(/^\n+/, '')
			.replace(/\n{3,}/g, '\n\n')
			.slice(0, 10000); // Limit content length - high limit to include code blocks

		steps.push({
			id: `step-${num}`,
			number: num,
			title,
			description: hasContent ? cleanedContent : undefined,
			status: hasContent || hasCheckmark ? 'completed' : 'in_progress'
		});
	}

	// Pattern 2: "Step N:" or "Bước N:" (plain text format)
	if (steps.length === 0) {
		const stepPattern = /(?:Step|Bước)\s*(\d+)[:\s]+([^\n]+)/gi;
		while ((match = stepPattern.exec(content)) !== null) {
			const num = parseInt(match[1], 10);
			const title = match[2].trim();

			// Check for completion markers
			const afterContent = content.slice(match.index + match[0].length);
			const nextMatch = afterContent.match(/(?:Step|Bước)\s*\d+[:\s]/i);
			const contentBetween = nextMatch
				? afterContent.slice(0, nextMatch.index).trim()
				: afterContent.trim();

			const hasContent = contentBetween.length > 10;

			// Clean up content - high limit to include code blocks
			const cleanedContent = contentBetween
				.replace(/^\n+/, '')
				.replace(/\n{3,}/g, '\n\n')
				.slice(0, 10000);

			steps.push({
				id: `step-${num}`,
				number: num,
				title,
				description: hasContent ? cleanedContent : undefined,
				status: hasContent ? 'completed' : 'in_progress'
			});
		}
	}

	// If no "Step N:" pattern found, try numbered list
	if (steps.length === 0) {
		const numberedPattern = /^(\d+)\.\s+([^\n]+)/gm;
		while ((match = numberedPattern.exec(content)) !== null) {
			const num = parseInt(match[1], 10);
			// Only include if it looks like a step (not just a numbered list in code)
			const title = match[2].trim();
			if (title.length > 5 && title.length < 200) {
				steps.push({
					id: `step-${num}`,
					number: num,
					title,
					status: 'completed'
				});
			}
		}
	}

	// Pattern 3: Ordinal words (First, Second, etc.)
	if (steps.length === 0) {
		const ordinalPattern = /(?:^|\n)(First|Second|Third|Fourth|Fifth|Đầu tiên|Thứ hai|Thứ ba)[,:\s]+([^\n]+)/gi;
		const ordinalMap: Record<string, number> = {
			'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5,
			'đầu tiên': 1, 'thứ hai': 2, 'thứ ba': 3
		};
		while ((match = ordinalPattern.exec(content)) !== null) {
			const ordinal = match[1].toLowerCase();
			const num = ordinalMap[ordinal] || steps.length + 1;
			steps.push({
				id: `step-${num}`,
				number: num,
				title: match[2].trim(),
				status: 'completed'
			});
		}
	}

	// LangGraph Sequential Execution Logic:
	// During streaming, steps are emitted in execution order.
	// The LAST step is the one currently being processed.
	// All previous steps have already completed (they were emitted before).
	if (steps.length > 0 && isStreaming) {
		for (let i = 0; i < steps.length; i++) {
			if (i === steps.length - 1) {
				// LAST step = currently running (being streamed)
				steps[i].status = 'in_progress';
			} else {
				// All previous steps = already completed (emitted earlier)
				steps[i].status = 'completed';
			}
		}
	}

	return steps;
}

/**
 * Check if content has enough steps to warrant step display
 */
export function hasSignificantSteps(content: string): boolean {
	const steps = extractSteps(content);
	return steps.length >= 2;
}

/**
 * LangGraph Step interface for LangGraphStepRenderer component
 * Contains pattern information for styling
 */
export interface LangGraphStep {
	id: number;
	name: string;
	pattern: string;
	status: 'pending' | 'running' | 'completed' | 'error';
	content: string;
	time?: string;
	metadata?: Record<string, any>;
}

/**
 * Pattern mapping from display names to pattern IDs
 */
const PATTERN_NAME_MAP: Record<string, string> = {
	// Core patterns (P01-P21)
	'prompt chaining': 'P01_prompt_chaining',
	'routing': 'P02_routing',
	'human in loop': 'P03_human_in_loop',
	'human-in-the-loop': 'P03_human_in_loop',
	'hitl': 'P13_hitl',
	'reflection': 'P04_reflection',
	'tool use': 'P05_tool_use',
	'planning': 'P06_planning',
	'learning': 'P08_learning',
	'multi agent': 'P10_multi_agent',
	'multi-agent': 'P10_multi_agent',
	'exception handling': 'P12_exception_handling',
	'goal setting': 'P15_goal_setting',
	'inter agent': 'P16_inter_agent_comm',
	'inter-agent': 'P16_inter_agent_comm',
	'reasoning': 'P17_reasoning',
	'guardrails': 'P18_guardrails',
	'guardrails input': 'P18_guardrails',
	'evaluation': 'P19_evaluation',
	'prioritization': 'P20_prioritization',
	'exploration': 'P21_exploration',
	// Agent names → patterns
	'analysis': 'P17_reasoning',
	'planner': 'P06_planning',
	'analyst': 'P17_reasoning',
	'writer': 'P01_prompt_chaining',
	'automation': 'P05_tool_use',
	'data research': 'P05_tool_use',
	'data agent': 'P05_tool_use',
	'rag': 'P05_tool_use',
	'sql': 'P05_tool_use',
	// Special workflow steps
	'entry': 'entry',
	'general flow': 'general_flow',
	'general': 'general'
};

/**
 * Extract pattern ID from step title
 * e.g., "P01 Prompt Chaining" → "P01_prompt_chaining"
 * e.g., "Planning Agent" → "P06_planning"
 */
function extractPatternFromTitle(title: string): string {
	const lowerTitle = title.toLowerCase();

	// Check for explicit pattern code (P01, P02, etc.)
	const patternMatch = title.match(/P(\d{2})/i);
	if (patternMatch) {
		const patternNum = patternMatch[1];
		// Find matching pattern
		for (const [key, value] of Object.entries(PATTERN_NAME_MAP)) {
			if (value.startsWith(`P${patternNum}`)) {
				return value;
			}
		}
		// Default if pattern number found but no specific match
		return `P${patternNum}_unknown`;
	}

	// Check for pattern keywords in title
	for (const [keyword, patternId] of Object.entries(PATTERN_NAME_MAP)) {
		if (lowerTitle.includes(keyword)) {
			return patternId;
		}
	}

	// Default pattern
	return 'P01_prompt_chaining';
}

/**
 * Extract LangGraph steps with pattern information
 * Enhanced version of extractSteps for LangGraphStepRenderer
 */
export function extractLangGraphSteps(content: string, isStreaming: boolean = false): LangGraphStep[] {
	const basicSteps = extractSteps(content, isStreaming);

	return basicSteps.map((step): LangGraphStep => {
		// Map ExtractedStep status to LangGraphStep status
		let mappedStatus: LangGraphStep['status'] = 'completed';
		if (step.status === 'in_progress') {
			mappedStatus = 'running';
		} else if (step.status === 'pending') {
			mappedStatus = 'pending';
		} else if (step.status === 'failed') {
			mappedStatus = 'error';
		}

		return {
			id: step.number,
			name: step.title,
			pattern: extractPatternFromTitle(step.title),
			status: mappedStatus,
			content: step.description || '',
			time: undefined,
			metadata: {}
		};
	});
}

/**
 * Check if content has LangGraph pattern steps (P01, P02, etc.) or HBCG workflow steps
 *
 * Detects:
 * - Explicit pattern markers: P01, P02, etc.
 * - LangGraph step format: "**Step N: P0X ..."
 * - HBCG workflow steps: "**Step N: Entry/Routing/Execute/Constitutional Check/Output**"
 */
export function hasLangGraphPatternSteps(content: string): boolean {
	// Check for explicit pattern markers (P01, P02, etc.)
	const hasPatternMarker = /P\d{2}[_\s]/i.test(content);

	// Check for LangGraph step format: **Step N: P0X ...
	const hasLangGraphFormat = /\*\*Step\s*\d+:\s*P\d{2}/i.test(content);

	// Check for HBCG workflow steps: **Step N: Entry/Routing/Execute/etc.**
	// These are standard workflow orchestration steps
	const hbcgStepKeywords = [
		'entry',
		'routing',
		'route',
		'execute',
		'execution',
		'constitutional',
		'constitutional check',
		'guardrails',
		'output',
		'planning',
		'analysis',
		'reasoning',
		'tool use',
		'tool_use',
		'reflection',
		'human in loop',
		'hitl',
		'multi agent',
		'multi-agent',
		'parallelization',
		'memory',
		'evaluation',
		'orchestrator',
		'orchestration'
	];

	// Build regex pattern for HBCG workflow steps
	const hbcgKeywordPattern = hbcgStepKeywords.join('|');
	const hasHbcgWorkflowSteps = new RegExp(
		`\\*\\*Step\\s*\\d+:\\s*(${hbcgKeywordPattern})`,
		'i'
	).test(content);

	// Also check for generic multi-step format with 3+ steps
	// Pattern: multiple "**Step N:" headers (indicates structured workflow)
	const stepHeaders = content.match(/\*\*Step\s*\d+:/gi) || [];
	const hasMultipleSteps = stepHeaders.length >= 3;

	return hasPatternMarker || hasLangGraphFormat || hasHbcgWorkflowSteps || hasMultipleSteps;
}

/**
 * Extract Final Answer content (content AFTER all steps)
 *
 * When using LangGraphStepRenderer, we need to:
 * 1. Show timeline (steps) via LangGraphStepRenderer
 * 2. Show Final Answer separately (content after ALL steps end)
 *
 * This function identifies what comes AFTER the last step's content.
 *
 * Detection priority:
 * 1. Explicit marker: ## Final Answer, **Conclusion**, ---, etc.
 * 2. Heuristic: Trailing content after last step that doesn't look like step content
 *
 * @param content Full message content with steps
 * @returns Content after the last step (Final Answer), or empty if still streaming
 */
export function extractFinalAnswer(content: string): string {
	if (!content) return '';

	// Find all step headers and their positions
	const stepPattern = /\*\*Step\s*(\d+):\s*([^*\n]+)\*\*/gi;
	const steps: { index: number; match: string; num: number; endIndex: number }[] = [];
	let match;

	while ((match = stepPattern.exec(content)) !== null) {
		steps.push({
			index: match.index,
			match: match[0],
			num: parseInt(match[1], 10),
			endIndex: match.index + match[0].length
		});
	}

	if (steps.length === 0) {
		// No steps found, return original content
		return content;
	}

	// Calculate each step's content boundary (ends at next step or end of content)
	for (let i = 0; i < steps.length; i++) {
		if (i < steps.length - 1) {
			// This step ends where the next step begins
			steps[i].endIndex = steps[i + 1].index;
		}
	}

	// Last step's content ends at:
	// 1. An explicit Final Answer marker, OR
	// 2. A clear section break (double newline + non-step heading), OR
	// 3. Heuristic: Content after a clear gap that doesn't belong to the step

	const lastStep = steps[steps.length - 1];
	const afterLastStepHeader = content.slice(lastStep.index + lastStep.match.length);

	// Look for clear section markers that indicate "Final Answer" area
	const finalAnswerMarkers = [
		/\n\n#{1,3}\s*(Final|Conclusion|Summary|Result|Answer|Kết\s*luận|Tóm\s*tắt|Trả\s*lời)/im,
		/\n\n---+\s*\n/m, // Horizontal rule with newlines
		/\n\n\*\*Final\s*Answer\*\*/im,
		/\n\n\*\*Conclusion\*\*/im,
		/\n\n\*\*Kết\s*luận\*\*/im,
		/\n\n\*\*Tóm\s*tắt\*\*/im
	];

	let finalAnswerStart = -1;

	for (const marker of finalAnswerMarkers) {
		const markerMatch = afterLastStepHeader.match(marker);
		if (markerMatch && markerMatch.index !== undefined) {
			if (finalAnswerStart === -1 || markerMatch.index < finalAnswerStart) {
				finalAnswerStart = markerMatch.index;
			}
		}
	}

	if (finalAnswerStart >= 0) {
		// Found explicit marker - return content from marker onwards
		const finalContent = afterLastStepHeader.slice(finalAnswerStart).trim();
		// Remove leading newlines
		return finalContent.replace(/^\n+/, '');
	}

	// Heuristic detection: Look for trailing content after the step content ends
	//
	// Step content typically ends with:
	// - A code block (```)
	// - A bullet list
	// - Technical details
	//
	// Final Answer typically:
	// - Starts with a paragraph after 2+ newlines
	// - Is a summary/conclusion paragraph
	// - Doesn't contain step-like formatting
	//
	// Pattern: Find content after 3+ newlines that looks like a conclusion
	const trailingContentMatch = afterLastStepHeader.match(/\n{3,}([^*`#\n][^\n]{20,})/);
	if (trailingContentMatch && trailingContentMatch.index !== undefined) {
		// Check if this looks like a conclusion (not a continuation of step content)
		const potentialFinal = afterLastStepHeader.slice(trailingContentMatch.index).trim();

		// Exclude if it looks like code or bullet points
		if (!potentialFinal.startsWith('```') &&
			!potentialFinal.startsWith('-') &&
			!potentialFinal.startsWith('*') &&
			!potentialFinal.startsWith('1.') &&
			potentialFinal.length > 50) {
			return potentialFinal;
		}
	}

	// No explicit Final Answer marker found and no clear trailing content
	// Return empty - steps are rendered by LangGraphStepRenderer
	// User can see step content by expanding each step
	return '';
}

/**
 * Strip LangGraph steps from content, returning only non-step content.
 * Used when LangGraphStepRenderer handles the steps display.
 */
export function stripLangGraphSteps(content: string): string {
	if (!content) return '';

	// Remove all "**Step N: Title**" patterns and their immediate content
	// Keep only the Final Answer (content after last step that doesn't belong to any step)
	return extractFinalAnswer(content);
}

/**
 * Main classifier function
 */
export function classifyContent(content: string, artifactType?: string): ContentClassification {
	const lineCount = countLines(content);
	const contentType = detectContentType(content);
	const codeBlocks = extractCodeBlocks(content);
	const hasCodeBlocksFlag = codeBlocks.length > 0;
	const hasThoughts = hasThoughtOrSteps(content);

	// Check if this is an explicit artifact type
	const isArtifactType = artifactType && ARTIFACT_TYPES.includes(artifactType);

	// Determine classification type
	let type: ContentClassification['type'] = 'inline';
	let shouldShowInlinePreview = true;
	let shouldOpenArtifact = false;

	// Rule 1: Short content (<80 lines) without artifact type → inline
	if (lineCount <= INLINE_LINE_THRESHOLD && !isArtifactType) {
		type = 'inline';
		shouldShowInlinePreview = true;
		shouldOpenArtifact = false;
	}
	// Rule 2: Long content with artifact type (html/mermaid/svg/ppt/iframe) → artifact
	else if (isArtifactType || contentType === 'html' || contentType === 'mermaid' || contentType === 'svg' || contentType === 'iframe') {
		type = 'artifact';
		shouldShowInlinePreview = false;
		shouldOpenArtifact = true;
	}
	// Rule 3: Mixed content (thought + code) → show inline, code expands to Frame B
	else if (hasThoughts && hasCodeBlocksFlag) {
		type = 'mixed';
		shouldShowInlinePreview = true;
		shouldOpenArtifact = false; // Only open when user clicks code block
	}
	// Rule 4: Long text/markdown without special type → inline with scroll
	else {
		type = 'inline';
		shouldShowInlinePreview = true;
		shouldOpenArtifact = false;
	}

	return {
		type,
		contentType,
		lineCount,
		shouldShowInlinePreview,
		shouldOpenArtifact,
		hasCodeBlocks: hasCodeBlocksFlag,
		codeBlocks
	};
}

/**
 * Check if content should be treated as artifact based on Claude directive
 */
export function isClaudeArtifact(content: string): boolean {
	return content.includes(':::artifact{');
}

/**
 * Get preview text for collapsed code block
 */
export function getCodePreview(code: string, maxLines: number = 3): string {
	const lines = code.split('\n');
	if (lines.length <= maxLines) return code;
	return lines.slice(0, maxLines).join('\n') + '\n...';
}
