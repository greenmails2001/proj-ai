<script lang="ts">
	import { toast } from 'svelte-sonner';
	import dayjs from 'dayjs';

	import { createEventDispatcher, onDestroy } from 'svelte';
	import { onMount, tick, getContext } from 'svelte';
	import type { Writable } from 'svelte/store';
	import type { i18n as i18nType, t } from 'i18next';

	const i18n = getContext<Writable<i18nType>>('i18n');

	const dispatch = createEventDispatcher();

	import { createNewFeedback, getFeedbackById, updateFeedbackById } from '$lib/apis/evaluations';
	import { getChatById } from '$lib/apis/chats';
	import { generateTags } from '$lib/apis';

	import {
		audioQueue,
		config,
		models,
		settings,
		temporaryChatEnabled,
		TTSWorker,
		user
	} from '$lib/stores';
	import { synthesizeOpenAISpeech } from '$lib/apis/audio';
	import { imageGenerations } from '$lib/apis/images';
	import {
		copyToClipboard as _copyToClipboard,
		approximateToHumanReadable,
		getMessageContentParts,
		sanitizeResponseContent,
		createMessagesList,
		formatDate,
		removeDetails,
		removeAllDetails
	} from '$lib/utils';
	import { WEBUI_API_BASE_URL, WEBUI_BASE_URL } from '$lib/constants';
	import equal from 'fast-deep-equal';

	import Name from './Name.svelte';
	import ProfileImage from './ProfileImage.svelte';
	import Skeleton from './Skeleton.svelte';
	import Image from '$lib/components/common/Image.svelte';
	import Tooltip from '$lib/components/common/Tooltip.svelte';
	import RateComment from './RateComment.svelte';
	import Spinner from '$lib/components/common/Spinner.svelte';
	import WebSearchResults from './ResponseMessage/WebSearchResults.svelte';
	import Sparkles from '$lib/components/icons/Sparkles.svelte';

	import DeleteConfirmDialog from '$lib/components/common/ConfirmDialog.svelte';

	import Error from './Error.svelte';
	import Citations from './Citations.svelte';
	import CodeExecutions from './CodeExecutions.svelte';
	import ContentRenderer from './ContentRenderer.svelte';
	import { KokoroWorker } from '$lib/workers/KokoroWorker';
	import FileItem from '$lib/components/common/FileItem.svelte';
	import FollowUps from './ResponseMessage/FollowUps.svelte';
	import HITLActionPanel from './ResponseMessage/HITLActionPanel.svelte';
	import { fade } from 'svelte/transition';
	import { flyAndScale } from '$lib/utils/transitions';
	import RegenerateMenu from './ResponseMessage/RegenerateMenu.svelte';
	import StatusHistory from './ResponseMessage/StatusHistory.svelte';
	import FullHeightIframe from '$lib/components/common/FullHeightIframe.svelte';
	import { ArtifactsPanel } from '$lib/components/artifacts';
	import { AgenticLoopDisplay } from '$lib/components/chat/Messages/Progress';
	import { getMessageProgressEvents } from '$lib/stores/progressEvents';

	// Claude-style Artifacts
	import { parseArtifact, detectCodeBlockArtifacts } from '$lib/utils/artifacts';
	import { claudeArtifacts, claudeArtifactsActions, panelOpen, selectedArtifact } from '$lib/stores/claudeArtifacts';
	import ArtifactCardInline from '$lib/components/artifacts/ArtifactCardInline.svelte';

	// Content Classification (inline vs artifact)
	import { classifyContent, isClaudeArtifact, extractCodeBlocks, extractSteps, hasSignificantSteps, extractLangGraphSteps, hasLangGraphPatternSteps, stripLangGraphSteps } from '$lib/utils/contentClassifier';
	import InlineContent from './InlineContent.svelte';
	import StepDisplay from './StepDisplay.svelte';
	import LangGraphStepRenderer from './LangGraphStepRenderer.svelte';

	// N9 Workflow Tracker
	import { workflowTracker } from '$lib/stores/workflowTracker';

	// UnifiedFrameB is now rendered in Chat.svelte for side-by-side layout

	interface MessageType {
		id: string;
		model: string;
		content: string;
		files?: { type: string; url: string }[];
		timestamp: number;
		role: string;
		statusHistory?: {
			done: boolean;
			action: string;
			description: string;
			urls?: string[];
			query?: string;
		}[];
		status?: {
			done: boolean;
			action: string;
			description: string;
			urls?: string[];
			query?: string;
		};
		done: boolean;
		error?: boolean | { content: string };
		sources?: string[];
		code_executions?: {
			uuid: string;
			name: string;
			code: string;
			language?: string;
			result?: {
				error?: string;
				output?: string;
				files?: { name: string; url: string }[];
			};
		}[];
		info?: {
			openai?: boolean;
			prompt_tokens?: number;
			completion_tokens?: number;
			total_tokens?: number;
			eval_count?: number;
			eval_duration?: number;
			prompt_eval_count?: number;
			prompt_eval_duration?: number;
			total_duration?: number;
			load_duration?: number;
			usage?: unknown;
		};
		annotation?: { type: string; rating: number };
	}

	export let chatId = '';
	export let history;
	export let messageId;
	export let selectedModels: string[] = [];

	let message: MessageType = structuredClone(history.messages[messageId]);
	$: if (history.messages) {
		const source = history.messages[messageId];
		if (source) {
			// Fast path: O(1) check on the fields that change most often (content during streaming, done at end)
			// Avoids 2x O(n) JSON.stringify calls that are always true during streaming anyway
			if (message.content !== source.content || message.done !== source.done) {
				message = structuredClone(source);
			} else if (!equal(message, source)) {
				// Slow path: full comparison for infrequent changes (sources, annotations, status, etc.)
				message = structuredClone(source);
			}
		}
	}

	export let siblings;

	export let setInputText: Function = () => {};
	export let gotoMessage: Function = () => {};
	export let showPreviousMessage: Function;
	export let showNextMessage: Function;

	export let updateChat: Function;
	export let editMessage: Function;
	export let saveMessage: Function;
	export let rateMessage: Function;
	export let actionMessage: Function;
	export let deleteMessage: Function;

	export let submitMessage: Function;
	export let continueResponse: Function;
	export let regenerateResponse: Function;

	export let addMessages: Function;

	export let isLastMessage = true;
	export let readOnly = false;
	export let editCodeBlock = true;
	export let topPadding = false;

	// HITL (Human-in-the-Loop) - derive from message or use props as fallback
	export let hitlDataProp: {
		type: string;
		draft?: string;
		query?: string;
		message?: string;
		actions?: Array<{ action: string; label: string; variant?: string }>;
	} | null = null;
	export let isInterruptedProp = false;
	export let threadIdProp = '';
	export let runIdProp = '';
	export let onHITLAction: (data: { action: string; feedback: string; threadId: string; runId: string }) => void = () => {};

	// Derive HITL data from message (set by Chat.svelte chatEventHandler) or use props as fallback
	$: hitlData = (message as any)?.hitlData || hitlDataProp;
	$: isInterrupted = (message as any)?.isInterrupted || isInterruptedProp;
	$: hitlThreadId = (message as any)?.hitlThreadId || threadIdProp;
	$: hitlRunId = (message as any)?.hitlRunId || runIdProp;

	// Handle HITL action from HITLActionPanel
	function handleHITLActionLocal(detail: { action: string; feedback: string; threadId: string; runId: string }) {
		// Dispatch event to parent components (bubbles up to Chat.svelte)
		dispatch('hitlAction', detail);
		// Also call the prop handler for backward compatibility
		onHITLAction(detail);
	}

	// Progress Events (AgenticLoopDisplay)
	$: progressEvents = getMessageProgressEvents(message.id);

	// Debug: Log progress events changes
	$: if ($progressEvents && $progressEvents.length > 0) {
		console.log(`[ResponseMessage] Progress events for ${message.id}:`, $progressEvents.length, $progressEvents);
	}

	// Debug: Log message.done state
	$: console.log(`[ResponseMessage] Message ${message.id} done=${message.done}, events=${$progressEvents?.length || 0}`);

	let citationsElement: HTMLDivElement;

	let contentContainerElement: HTMLDivElement;
	let buttonsContainerElement: HTMLDivElement;
	let showDeleteConfirm = false;

	// Artifacts panel (WebUI Snippet Library)
	let artifactsPanel: HTMLElement | null = null;
	let showArtifacts = false;
	let hasArtifactsDetected = false;

	// N9 Workflow detection - show button for LangGraph pipeline responses
	// IMPORTANT: Detect by CONTENT format (LangGraph steps), NOT by model name
	// This ensures Frame A-B works with ANY model (n9_*, hbcg, custom, etc.)
	// The actual detection happens via hasLangGraphPatternSteps() → useLangGraphRenderer
	$: isN9WorkflowMessage = useLangGraphRenderer;

	// Claude-style Artifacts Panel
	let hasClaudeArtifact = false;
	let claudeArtifactData: Record<string, any> | null = null;
	let showArtifactCode = false; // Toggle for code view (expand/collapse code)
	// Initialize as minimized if message is already done (for page reload/history view)
	let showArtifactPreview = !message.done; // Toggle for Frame A visibility (minimize/maximize)
	let showDetailPanel = false; // Toggle for Frame B visibility (detail panel on right)

	// Sync showDetailPanel with panelOpen store (Frame B is now rendered in Chat.svelte)
	$: if (showDetailPanel) {
		claudeArtifactsActions.setPanelOpen(true);
	}

	// Track previous artifact identifier to detect new artifacts
	let previousArtifactId: string | null = null;

	// Content Classification - determines inline vs artifact display
	$: contentClassification = message.content ? classifyContent(
		message.content,
		claudeArtifactData?.type
	) : null;

	// Should display as inline content (short content <80 lines OR mixed content with code blocks)
	// Both 'inline' and 'mixed' types use InlineContent component
	$: shouldShowInline = (contentClassification?.type === 'inline' || contentClassification?.type === 'mixed') && !hasClaudeArtifact;

	// Extract code blocks for InlineContent component
	$: codeBlocks = message.content ? extractCodeBlocks(message.content) : [];

	// Extract steps for StepDisplay component (N-step expand/collapse)
	// Pass !message.done to indicate streaming state for real-time status updates
	$: extractedSteps = message.content ? extractSteps(message.content, !message.done) : [];
	$: showStepDisplay = extractedSteps.length >= 2;

	// Extract LangGraph steps with pattern information for enhanced rendering
	$: langGraphSteps = message.content ? extractLangGraphSteps(message.content, !message.done) : [];
	$: useLangGraphRenderer = message.content ? hasLangGraphPatternSteps(message.content) : false;

	// Extract user query from parent message for language detection (localization)
	$: userQuery = message.parentId && history.messages[message.parentId]?.role === 'user'
		? history.messages[message.parentId].content || ''
		: '';

	// When using LangGraphRenderer, strip steps from content to show only Final Answer
	// This prevents duplicate rendering (timeline + raw "Step 1:" text)
	$: displayContent = useLangGraphRenderer && langGraphSteps.length > 0
		? stripLangGraphSteps(message.content || '')
		: message.content || '';

	// Debug: Log Final Answer extraction
	$: if (useLangGraphRenderer && message.done) {
		console.log('[ResponseMessage] Final Answer extracted:', {
			hasDisplayContent: displayContent.length > 0,
			displayContentLength: displayContent.length,
			displayContentPreview: displayContent.slice(0, 200),
			originalContentLength: message.content?.length || 0,
			stepsCount: langGraphSteps.length
		});
	}

	// Detect Claude artifacts in message content
	// NOTE: When using LangGraphRenderer, code blocks (mermaid/html) are rendered
	// INSIDE step blocks by LangGraphStepRenderer, so we skip auto-detection here
	$: if (message.content && $settings?.detectClaudeArtifacts) {
		// First try :::artifact{} directive format (always detect this)
		let parsed = parseArtifact(message.content);

		// If no directive found AND not using LangGraph renderer,
		// try detecting mermaid/html code blocks as standalone artifacts
		// Skip this when useLangGraphRenderer=true because LangGraphStepRenderer
		// handles code blocks as sub-blocks inside each step
		if (!parsed && !useLangGraphRenderer) {
			const codeBlockResult = detectCodeBlockArtifacts(message.content, true);
			if (codeBlockResult.artifacts.length > 0) {
				// Use the first detected code block artifact (mermaid/html)
				parsed = codeBlockResult.artifacts[0];
			}
		}

		if (parsed) {
			// Set conversation context before adding artifact
			if (chatId) {
				claudeArtifactsActions.setConversation(chatId);
			}

			// Add artifact (will auto-open panel in store)
			claudeArtifactsActions.addArtifact(parsed);

			// Store artifact data for Frame A metadata display
			hasClaudeArtifact = true;
			claudeArtifactData = parsed;

			// Auto-switch Frame B content when new artifact detected (Claude.ai behavior)
			// If Frame B is already open and this is a NEW artifact, update content automatically
			if (showDetailPanel && previousArtifactId !== parsed.identifier) {
				// Frame B is open - auto-switch to new artifact content
				console.log('Auto-switching to new artifact:', parsed.identifier);
			}
			previousArtifactId = parsed.identifier;

			// Auto-open Frame B during streaming (Claude.ai behavior)
			if (!message.done && !showDetailPanel) {
				showDetailPanel = true;
			}

			// Save artifact to backend API (persist to database)
			saveArtifactToBackend(parsed, chatId, message.id).catch((error) => {
				console.error('Failed to save artifact to backend:', error);
			});

			// Note: Panel open state is managed by store.panelOpen
			// addArtifact() auto-sets panelOpen = true
		} else {
			hasClaudeArtifact = false;
			claudeArtifactData = null;
		}
	}

	// Claude.ai UX: Keep artifact visible after completion
	// DON'T auto-collapse - user will manually interact with it
	// Panel stays open, Frame A stays expanded until user clicks minimize
	$: if (message.done && hasClaudeArtifact) {
		// Keep panel open - don't auto-collapse (Claude.ai behavior)
		// User can click minimize button or artifact badge to toggle
	}

	// Detect artifacts in Final Answer (displayContent) for LangGraph mode
	// This enables Claude-style artifact cards in the Final Answer section
	// Type: Array of non-null Artifact objects (from $lib/utils/artifacts)
	let finalAnswerArtifacts: NonNullable<ReturnType<typeof parseArtifact>>[] = [];
	let finalAnswerTextContent: string = '';

	$: if (displayContent && useLangGraphRenderer && $settings?.detectClaudeArtifacts) {
		// Extract artifacts from Final Answer content
		const detectedArtifacts: Artifact[] = [];
		let remainingContent = displayContent;

		// 1. Check for :::artifact{} directive format
		const parsed = parseArtifact(displayContent);
		if (parsed) {
			detectedArtifacts.push(parsed);
			// Remove artifact directive from content for clean display
			remainingContent = remainingContent.replace(/:::artifact\{[^}]*\}[\s\S]*?:::/g, '').trim();
		}

		// 2. Detect code block artifacts (mermaid, html, json, etc.)
		const codeBlockResult = detectCodeBlockArtifacts(displayContent, true);
		if (codeBlockResult.artifacts.length > 0) {
			detectedArtifacts.push(...codeBlockResult.artifacts);
			// Remove code blocks from display content
			remainingContent = codeBlockResult.remainingContent || remainingContent;
		}

		// 3. Check for markdown tables (data artifacts)
		const tableMatch = displayContent.match(/\|[^\n]+\|\n\|[-:\s|]+\|\n(\|[^\n]+\|\n?)+/g);
		if (tableMatch) {
			tableMatch.forEach((table, idx) => {
				detectedArtifacts.push({
					id: `table-${message.id}-${idx}`,
					identifier: `table-${message.id}-${idx}`,
					type: 'text/csv',
					title: 'Data Table',
					content: table,
					createdAt: new Date(),
					version: 1
				});
			});
		}

		// 4. Check for structured JSON data
		const jsonMatch = displayContent.match(/```json\s*([\s\S]*?)```/g);
		if (jsonMatch) {
			jsonMatch.forEach((json, idx) => {
				const content = json.replace(/```json\s*/, '').replace(/```$/, '').trim();
				detectedArtifacts.push({
					id: `json-${message.id}-${idx}`,
					identifier: `json-${message.id}-${idx}`,
					type: 'application/json',
					title: 'JSON Data',
					content: content,
					createdAt: new Date(),
					version: 1
				});
			});
		}

		finalAnswerArtifacts = detectedArtifacts;
		finalAnswerTextContent = remainingContent;

		// Auto-save detected artifacts to DB
		if (detectedArtifacts.length > 0 && message.done && chatId) {
			claudeArtifactsActions.setConversation(chatId);
			detectedArtifacts.forEach(artifact => {
				saveArtifactToBackend(artifact, chatId, message.id).catch(err => {
					console.warn('Failed to save Final Answer artifact:', err);
				});
			});
		}
	} else {
		finalAnswerArtifacts = [];
		finalAnswerTextContent = displayContent || '';
	}

	/**
	 * Save detected artifact to backend API
	 * Maps from in-memory artifact format to backend API format
	 */
	async function saveArtifactToBackend(
		artifact: Artifact,
		chatSessionId: string,
		messageId: string
	) {
		try {
			// Map artifact type to backend format
			const typeMapping = {
				'text/html': 'html',
				'text/mermaid': 'diagram',
				'application/vnd.svelte.dashboard': 'component'
			};

			const backendType = typeMapping[artifact.type] || 'document';

			// Prepare artifact data for backend
			const artifactData = {
				name: artifact.title,
				description: `Auto-detected artifact from chat`,
				type: backendType,
				language: artifact.language || detectLanguage(artifact.content),
				content: artifact.content,
				chat_id: chatSessionId,
				message_id: messageId,
				is_system: false,
				is_starred: false,
				category: detectCategory(artifact.title, artifact.content),
				tags: extractTags(artifact.title, artifact.content)
			};

			// Call backend API
			const response = await fetch('/api/v1/artifacts', {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json'
				},
				body: JSON.stringify(artifactData)
			});

			if (!response.ok) {
				throw new Error(`HTTP ${response.status}: ${response.statusText}`);
			}

			const savedArtifact = await response.json();
			console.log('Artifact saved to backend:', savedArtifact.id);
		} catch (error) {
			console.error('Error saving artifact to backend:', error);
			throw error;
		}
	}

	/**
	 * Detect programming language from content
	 */
	function detectLanguage(content: string): string {
		if (content.includes('<!DOCTYPE html>') || content.includes('<html')) return 'html';
		if (content.includes('graph TD') || content.includes('sequenceDiagram')) return 'mermaid';
		if (content.includes('import React') || content.includes('export default')) return 'jsx';
		if (content.includes('<script lang="ts">')) return 'typescript';
		if (content.includes('<script>')) return 'javascript';
		return 'text';
	}

	/**
	 * Detect artifact category from title and content
	 * Categories: learn, life, game, creative, outdoors
	 */
	function detectCategory(title: string, content: string): string | null {
		const text = (title + ' ' + content).toLowerCase();

		// Educational/Learning
		if (
			text.includes('tutorial') ||
			text.includes('learn') ||
			text.includes('guide') ||
			text.includes('lesson')
		) {
			return 'learn';
		}

		// Life hacks/Productivity
		if (
			text.includes('calculator') ||
			text.includes('tracker') ||
			text.includes('budget') ||
			text.includes('todo')
		) {
			return 'life';
		}

		// Games
		if (
			text.includes('game') ||
			text.includes('puzzle') ||
			text.includes('quiz') ||
			text.includes('play')
		) {
			return 'game';
		}

		// Creative
		if (
			text.includes('art') ||
			text.includes('design') ||
			text.includes('draw') ||
			text.includes('canvas')
		) {
			return 'creative';
		}

		// Outdoors (less common in code artifacts)
		if (
			text.includes('outdoor') ||
			text.includes('hike') ||
			text.includes('weather') ||
			text.includes('map')
		) {
			return 'outdoors';
		}

		return null; // No category detected
	}

	/**
	 * Extract tags from title and content
	 */
	function extractTags(title: string, content: string): string[] {
		const tags: string[] = [];

		// Add title as first tag
		if (title) tags.push(title.toLowerCase().replace(/\s+/g, '-'));

		// Detect common keywords
		const keywords = ['chart', 'graph', 'form', 'table', 'calculator', 'dashboard', 'widget'];
		const text = (title + ' ' + content).toLowerCase();

		keywords.forEach((keyword) => {
			if (text.includes(keyword) && !tags.includes(keyword)) {
				tags.push(keyword);
			}
		});

		return tags.slice(0, 5); // Limit to 5 tags
	}

	let model = null;
	$: model = $models.find((m) => m.id === message.model);

	$: statusEntries = message?.statusHistory ?? [...(message?.status ? [message?.status] : [])];
	$: hasVisibleStatus =
		(model?.info?.meta?.capabilities?.status_updates ?? true) &&
		statusEntries.length > 0 &&
		!(statusEntries.at(-1)?.hidden ?? false);

	let edit = false;
	let editedContent = '';
	let editedOutput: any[] | null = null;
	let editTextAreaElement: HTMLTextAreaElement;

	let messageIndexEdit = false;

	let speaking = false;
	let speakingIdx: number | undefined;

	let loadingSpeech = false;
	let speakAbort: AbortController | null = null;

	let showRateComment = false;

	const copyToClipboard = async (text) => {
		text = removeAllDetails(text);

		if (($config?.ui?.response_watermark ?? '').trim() !== '') {
			text = `${text}\n\n${$config?.ui?.response_watermark}`;
		}

		const res = await _copyToClipboard(text, null, $settings?.copyFormatted ?? false);
		if (res) {
			toast.success($i18n.t('Copying to clipboard was successful!'));
		}
	};

	const stopAudio = () => {
		speakAbort?.abort();
		speakAbort = null;

		try {
			speechSynthesis.cancel();
			$audioQueue?.stop();
		} catch {}

		speaking = false;
		speakingIdx = undefined;
		loadingSpeech = false;
	};

	// Resolve voice: model-specific > user settings > config default
	const getVoiceId = () =>
		model?.info?.meta?.tts?.voice ??
		($settings?.audio?.tts?.defaultVoice === $config.audio.tts.voice
			? ($settings?.audio?.tts?.voice ?? $config?.audio?.tts?.voice)
			: $config?.audio?.tts?.voice);

	const speak = async () => {
		if (!(message?.content ?? '').trim().length) {
			toast.info($i18n.t('No content to speak'));
			return;
		}

		stopAudio();
		speakAbort = new AbortController();
		const { signal } = speakAbort;

		speaking = true;
		const content = removeAllDetails(message.content);

		if ($config.audio.tts.engine === '') {
			let voices = [];
			const getVoicesLoop = setInterval(() => {
				voices = speechSynthesis.getVoices();
				if (voices.length > 0) {
					clearInterval(getVoicesLoop);

					const voice = voices.find((v) => v.voiceURI === getVoiceId());
					const speech = new SpeechSynthesisUtterance(content);
					speech.rate = $settings.audio?.tts?.playbackRate ?? 1;

					speech.onend = () => {
						speaking = false;
						if ($settings.conversationMode) {
							document.getElementById('voice-input-button')?.click();
						}
					};

					if (voice) {
						speech.voice = voice;
					}

					speechSynthesis.speak(speech);
				}
			}, 100);
		} else {
			$audioQueue.setId(`${message.id}`);
			$audioQueue.setPlaybackRate($settings.audio?.tts?.playbackRate ?? 1);
			$audioQueue.onStopped = () => {
				speaking = false;
				speakingIdx = undefined;
			};

			loadingSpeech = true;
			const messageContentParts: string[] = getMessageContentParts(
				content,
				$config?.audio?.tts?.split_on ?? 'punctuation'
			);

			if (!messageContentParts.length) {
				toast.info($i18n.t('No content to speak'));
				speaking = false;
				loadingSpeech = false;
				return;
			}

			const voiceId = getVoiceId();
			console.debug('Prepared message content for TTS', messageContentParts, 'voice:', voiceId);

			if ($settings.audio?.tts?.engine === 'browser-kokoro') {
				if (!$TTSWorker) {
					await TTSWorker.set(
						new KokoroWorker({
							dtype: $settings.audio?.tts?.engineConfig?.dtype ?? 'fp32'
						})
					);

					await $TTSWorker.init();
				}

				for (const [, sentence] of messageContentParts.entries()) {
					if (signal.aborted) return;

					const url = await $TTSWorker
						.generate({ text: sentence, voice: voiceId })
						.catch((error) => {
							console.error(error);
							toast.error(`${error}`);
							speaking = false;
							loadingSpeech = false;
						});

					if (signal.aborted) return;

					if (url && speaking) {
						$audioQueue.enqueue(url);
						loadingSpeech = false;
					}
				}
			} else {
				for (const [, sentence] of messageContentParts.entries()) {
					if (signal.aborted) return;

					const res = await synthesizeOpenAISpeech(localStorage.token, voiceId, sentence).catch(
						(error) => {
							console.error(error);
							toast.error(`${error}`);
							speaking = false;
							loadingSpeech = false;
						}
					);

					if (signal.aborted) return;

					if (res && speaking) {
						const blob = await res.blob();
						const url = URL.createObjectURL(blob);
						$audioQueue.enqueue(url);
						loadingSpeech = false;
					}
				}
			}
		}
	};

	let preprocessedDetailsCache = [];

	function preprocessForEditing(content: string): string {
		// Replace <details>...</details> with unique ID placeholder
		const detailsBlocks = [];
		let i = 0;

		content = content.replace(/<details[\s\S]*?<\/details>/gi, (match) => {
			detailsBlocks.push(match);
			return `<details id="__DETAIL_${i++}__"/>`;
		});

		// Store original blocks in the editedContent or globally (see merging later)
		preprocessedDetailsCache = detailsBlocks;

		return content;
	}

	function postprocessAfterEditing(content: string): string {
		const restoredContent = content.replace(
			/<details id="__DETAIL_(\d+)__"\/>/g,
			(_, index) => preprocessedDetailsCache[parseInt(index)] || ''
		);

		return restoredContent;
	}

	/** Extract plain text from output items for immediate display after edit.
	 *  NOT a serialize_output port — just grabs text parts. Backend re-serializes
	 *  the full rich content (with <details> blocks) on save. */
	function extractTextFromOutput(output: any[]): string {
		return output
			.filter((item) => item.type === 'message')
			.flatMap((item) => (item.content ?? []).map((p: any) => p.text ?? ''))
			.join('\n')
			.trim();
	}

	const editMessageHandler = async () => {
		edit = true;

		if (message.output?.length) {
			// Structured edit: use the block editor
			editedOutput = structuredClone(message.output);
		} else {
			// Legacy text edit: use the textarea
			editedContent = preprocessForEditing(message.content);
		}

		await tick();

		if (!editedOutput && editTextAreaElement) {
			const messagesContainer = document.getElementById('messages-container');
			const savedScrollTop = messagesContainer?.scrollTop;

			editTextAreaElement.style.height = '';
			editTextAreaElement.style.height = `${editTextAreaElement.scrollHeight}px`;

			if (messagesContainer) messagesContainer.scrollTop = savedScrollTop;
		}
	};

	const editMessageConfirmHandler = async () => {
		if (editedOutput) {
			// Structured edit: keep original rich content for immediate display;
			// backend will re-derive content from output on save.
			editMessage(message.id, { content: message.content, output: editedOutput }, false);
		} else {
			// Legacy text edit
			const messageContent = postprocessAfterEditing(editedContent ?? '');
			editMessage(message.id, { content: messageContent }, false);
		}

		edit = false;
		editedContent = '';
		editedOutput = null;

		await tick();
	};

	const saveAsCopyHandler = async () => {
		if (editedOutput) {
			editMessage(message.id, { content: message.content, output: editedOutput });
		} else {
			const messageContent = postprocessAfterEditing(editedContent ?? '');
			editMessage(message.id, { content: messageContent });
		}

		edit = false;
		editedContent = '';
		editedOutput = null;

		await tick();
	};

	const cancelEditMessage = async () => {
		edit = false;
		editedContent = '';
		editedOutput = null;
		await tick();
	};

	let feedbackLoading = false;

	const feedbackHandler = async (rating: number | null = null, details: object | null = null) => {
		feedbackLoading = true;
		console.log('Feedback', rating, details);

		const updatedMessage = {
			...message,
			annotation: {
				...(message?.annotation ?? {}),
				...(rating !== null ? { rating: rating } : {}),
				...(details ? details : {})
			}
		};

		const chat = await getChatById(localStorage.token, chatId).catch((error) => {
			toast.error(`${error}`);
		});
		if (!chat) {
			return;
		}

		const messages = createMessagesList(history, message.id);

		let feedbackItem = {
			type: 'rating',
			data: {
				...(updatedMessage?.annotation ? updatedMessage.annotation : {}),
				model_id: message?.selectedModelId ?? message.model,
				...(history.messages[message.parentId].childrenIds.length > 1
					? {
							sibling_model_ids: history.messages[message.parentId].childrenIds
								.filter((id) => id !== message.id)
								.map((id) => history.messages[id]?.selectedModelId ?? history.messages[id].model)
						}
					: {})
			},
			meta: {
				arena: message ? message.arena : false,
				model_id: message.model,
				message_id: message.id,
				message_index: messages.length,
				chat_id: chatId
			},
			snapshot: {
				chat: chat
			}
		};

		const baseModels = [
			feedbackItem.data.model_id,
			...(feedbackItem.data.sibling_model_ids ?? [])
		].reduce((acc, modelId) => {
			const model = $models.find((m) => m.id === modelId);
			if (model) {
				acc[model.id] = model?.info?.base_model_id ?? null;
			} else {
				// Log or handle cases where corresponding model is not found
				console.warn(`Model with ID ${modelId} not found`);
			}
			return acc;
		}, {});
		feedbackItem.meta.base_models = baseModels;

		let feedback = null;
		if (message?.feedbackId) {
			feedback = await updateFeedbackById(
				localStorage.token,
				message.feedbackId,
				feedbackItem
			).catch((error) => {
				toast.error(`${error}`);
			});
		} else {
			feedback = await createNewFeedback(localStorage.token, feedbackItem).catch((error) => {
				toast.error(`${error}`);
			});

			if (feedback) {
				updatedMessage.feedbackId = feedback.id;
			}
		}

		console.log(updatedMessage);
		saveMessage(message.id, updatedMessage);

		await tick();

		if (!details) {
			showRateComment = true;

			if (!updatedMessage.annotation?.tags && (message?.content ?? '') !== '') {
				// attempt to generate tags
				const tags = await generateTags(localStorage.token, message.model, messages, chatId).catch(
					(error) => {
						console.error(error);
						return [];
					}
				);
				console.log(tags);

				if (tags) {
					updatedMessage.annotation.tags = tags;
					feedbackItem.data.tags = tags;

					saveMessage(message.id, updatedMessage);
					await updateFeedbackById(
						localStorage.token,
						updatedMessage.feedbackId,
						feedbackItem
					).catch((error) => {
						toast.error(`${error}`);
					});
				}
			}
		}

		feedbackLoading = false;
	};

	const deleteMessageHandler = async () => {
		deleteMessage(message.id);
	};

	$: if (!edit) {
		(async () => {
			await tick();
		})();
	}

	const buttonsWheelHandler = (event: WheelEvent) => {
		if (buttonsContainerElement) {
			if (buttonsContainerElement.scrollWidth <= buttonsContainerElement.clientWidth) {
				// If the container is not scrollable, horizontal scroll
				return;
			} else {
				event.preventDefault();

				if (event.deltaY !== 0) {
					// Adjust horizontal scroll position based on vertical scroll
					buttonsContainerElement.scrollLeft += event.deltaY;
				}
			}
		}
	};

	const contentCopyHandler = (e) => {
		if (contentContainerElement) {
			e.preventDefault();
			// Get the selected HTML
			const selection = window.getSelection();
			const range = selection.getRangeAt(0);
			const tempDiv = document.createElement('div');

			// Remove background, color, and font styles
			tempDiv.appendChild(range.cloneContents());

			tempDiv.querySelectorAll('table').forEach((table) => {
				table.style.borderCollapse = 'collapse';
				table.style.width = 'auto';
				table.style.tableLayout = 'auto';
			});

			tempDiv.querySelectorAll('th').forEach((th) => {
				th.style.whiteSpace = 'nowrap';
				th.style.padding = '4px 8px';
			});

			// Put cleaned HTML + plain text into clipboard
			e.clipboardData.setData('text/html', tempDiv.innerHTML);
			e.clipboardData.setData('text/plain', selection.toString());
		}
	};

	onMount(async () => {
		// console.log('ResponseMessage mounted');

		await tick();
		if (buttonsContainerElement) {
			buttonsContainerElement.addEventListener('wheel', buttonsWheelHandler);
		}

		if (contentContainerElement) {
			contentContainerElement.addEventListener('copy', contentCopyHandler);
		}
	});

	onDestroy(() => {
		if (buttonsContainerElement) {
			buttonsContainerElement.removeEventListener('wheel', buttonsWheelHandler);
		}

		if (contentContainerElement) {
			contentContainerElement.removeEventListener('copy', contentCopyHandler);
		}
	});
</script>

<DeleteConfirmDialog
	bind:show={showDeleteConfirm}
	title={$i18n.t('Delete message?')}
	on:confirm={() => {
		deleteMessageHandler();
	}}
/>

{#key message.id}
	<div
		class=" flex w-full message-{message.id}"
		id="message-{message.id}"
		dir={$settings.chatDirection}
		style="scroll-margin-top: 3rem;"
	>
		<div class={`shrink-0 ltr:mr-3 rtl:ml-3 hidden @lg:flex mt-1 `}>
			<ProfileImage
				src={`${WEBUI_API_BASE_URL}/models/model/profile/image?id=${model?.id}&lang=${$i18n.language}`}
				className={'size-8 assistant-message-profile-image'}
			/>
		</div>

		<div class="flex-auto w-0 pl-1 relative">
			<Name>
				<Tooltip content={model?.name ?? message.model} placement="top-start">
					<span id="response-message-model-name" class="line-clamp-1 text-black dark:text-white">
						{model?.name ?? message.model}
					</span>
				</Tooltip>

				{#if message.timestamp}
					<div
						class="self-center text-xs font-medium first-letter:capitalize ml-0.5 translate-y-[1px] {($settings?.highContrastMode ??
						false)
							? 'dark:text-gray-100 text-gray-900'
							: 'invisible group-hover:visible transition text-gray-400'}"
					>
						<Tooltip content={dayjs(message.timestamp * 1000).format('LLLL')}>
							<span class="line-clamp-1"
								>{$i18n.t(formatDate(message.timestamp * 1000), {
									LOCALIZED_TIME: dayjs(message.timestamp * 1000).format('LT'),
									LOCALIZED_DATE: dayjs(message.timestamp * 1000).format('L')
								})}</span
							>
						</Tooltip>
					</div>
				{/if}
			</Name>

			<div>
				<div class="chat-{message.role} w-full min-w-full markdown-prose">
					<div>
						{#if model?.info?.meta?.capabilities?.status_updates ?? true}
							<StatusHistory statusHistory={message?.statusHistory} />
						{/if}

						<!-- LangGraph Progress Indicator (Claude Code style) -->
						<!-- FIX: Always show if events exist, regardless of message.done state -->
						<!-- Previous condition could hide component when message.done=true before events arrive -->
						{#if $progressEvents.length > 0}
							<AgenticLoopDisplay events={$progressEvents} showThinking={!message.done} />
						{:else if !message.done}
							<!-- Show spinner while loading, even if no events yet -->
							<div class="text-gray-500 text-sm italic py-2">Đang suy nghĩ...</div>
						{/if}

						{#if message?.files && message.files?.filter((f) => f.type === 'image').length > 0}
							<div class="my-1 w-full flex overflow-x-auto gap-2 flex-wrap">
								{#each message.files as file}
									<div>
										{#if file.type === 'image' || (file?.content_type ?? '').startsWith('image/')}
											<Image src={file.url} alt={message.content} />
										{:else}
											<FileItem
												item={file}
												url={file.url}
												name={file.name}
												type={file.type}
												size={file?.size}
												small={true}
											/>
										{/if}
									</div>
								{/each}
							</div>
						{/if}

						{#if message?.embeds && message.embeds.length > 0}
							<div
								class="my-1 w-full flex overflow-x-auto gap-2 flex-wrap"
								id={`${message.id}-embeds-container`}
							>
								{#each message.embeds as embed, idx}
									<div class="my-2 w-full" id={`${message.id}-embeds-${idx}`}>
										<FullHeightIframe
											src={embed}
											allowScripts={true}
											allowForms={true}
											allowSameOrigin={$settings?.iframeSandboxAllowSameOrigin ?? false}
											allowPopups={true}
										/>
									</div>
								{/each}
							</div>
						{/if}

						{#if edit === true}
							<div class="w-full bg-gray-50 dark:bg-gray-800 rounded-3xl px-3 py-3 my-2">
								{#if editedOutput}
									<!-- Structured output editor (visual + JSON toggle) -->
									<OutputEditView
										output={editedOutput}
										onChange={(updated) => {
											editedOutput = updated;
										}}
									/>
								{:else}
									<!-- Legacy textarea for messages without output -->
									<textarea
										id="message-edit-{message.id}"
										bind:this={editTextAreaElement}
										class=" bg-transparent outline-hidden w-full resize-none"
										bind:value={editedContent}
										on:input={(e) => {
											const messagesContainer = document.getElementById('messages-container');
											const savedScrollTop = messagesContainer?.scrollTop;

											e.target.style.height = '';
											e.target.style.height = `${e.target.scrollHeight}px`;

											if (messagesContainer) messagesContainer.scrollTop = savedScrollTop;
										}}
										on:keydown={(e) => {
											if (e.key === 'Escape') {
												document.getElementById('close-edit-message-button')?.click();
											}

											const isCmdOrCtrlPressed = e.metaKey || e.ctrlKey;
											const isEnterPressed = e.key === 'Enter';

											if (isCmdOrCtrlPressed && isEnterPressed) {
												document.getElementById('confirm-edit-message-button')?.click();
											}
										}}
									/>
								{/if}

								<div class=" mt-2 mb-1 flex justify-between text-sm font-medium">
									<div>
										<button
											id="save-new-message-button"
											class="px-3.5 py-1.5 bg-gray-50 hover:bg-gray-100 dark:bg-gray-800 dark:hover:bg-gray-700 border border-gray-100 dark:border-gray-700 text-gray-700 dark:text-gray-200 transition rounded-3xl"
											on:click={() => {
												saveAsCopyHandler();
											}}
										>
											{$i18n.t('Save As Copy')}
										</button>
									</div>

									<div class="flex space-x-1.5">
										<button
											id="close-edit-message-button"
											class="px-3.5 py-1.5 bg-white dark:bg-gray-900 hover:bg-gray-100 text-gray-800 dark:text-gray-100 transition rounded-3xl"
											on:click={() => {
												cancelEditMessage();
											}}
										>
											{$i18n.t('Cancel')}
										</button>

										<button
											id="confirm-edit-message-button"
											class="px-3.5 py-1.5 bg-gray-900 dark:bg-white hover:bg-gray-850 text-gray-100 dark:text-gray-800 transition rounded-3xl"
											on:click={() => {
												editMessageConfirmHandler();
											}}
										>
											{$i18n.t('Save')}
										</button>
									</div>
								</div>
							</div>
						{:else}
							<div class="w-full flex flex-col relative" id="response-content-container">
								{#if message.content === '' && !message.error && ((model?.info?.meta?.capabilities?.status_updates ?? true) ? (message?.statusHistory ?? [...(message?.status ? [message?.status] : [])]).length === 0 || (message?.statusHistory?.at(-1)?.hidden ?? false) : true)}
									<Skeleton />
								{:else if message.content && message.error !== true}
									<!-- always show message contents even if there's an error -->
									<!-- unless message.error === true which is legacy error handling, where the error message is stored in message.content -->

									<!-- Frame A: Artifact preview panel -->
									{#if hasClaudeArtifact && claudeArtifactData}
										<!-- Minimized: Show artifact badge with content preview (Claude-style) -->
										{#if !showArtifactPreview}
											<div class="artifact-minimized bg-gradient-to-r from-blue-50 to-purple-50 dark:from-blue-900/20 dark:to-purple-900/20 rounded-lg p-3 mb-2 border border-blue-200 dark:border-blue-800 shadow-sm">
												<div class="flex items-start justify-between gap-3">
													<div class="flex-1 min-w-0">
														<div class="flex items-center gap-2 mb-1.5">
															<div class="text-blue-600 dark:text-blue-400 text-base">📦</div>
															<div class="text-sm font-semibold text-gray-800 dark:text-gray-200 truncate">
																{claudeArtifactData.title}
															</div>
															<div class="text-[10px] px-1.5 py-0.5 bg-gray-100 dark:bg-gray-800 text-gray-500 dark:text-gray-400 rounded">
																{claudeArtifactData.type.split('/')[1]}
															</div>
														</div>
														<!-- Content preview: show first 5 lines with more text -->
														<div class="text-xs text-gray-600 dark:text-gray-400 line-clamp-5 pl-6 leading-relaxed">
															{#if claudeArtifactData.type === 'text/html'}
																<span class="text-purple-600 dark:text-purple-400">HTML Document</span> •
																{claudeArtifactData.content.replace(/<[^>]*>/g, '').substring(0, 300)}
															{:else if claudeArtifactData.type === 'text/mermaid'}
																<span class="text-green-600 dark:text-green-400">Mermaid Diagram</span> •
																{claudeArtifactData.content.substring(0, 300)}
															{:else}
																{claudeArtifactData.content.substring(0, 350)}
															{/if}
														</div>
													</div>
													<div class="flex flex-col items-end gap-1.5 shrink-0">
														<!-- Expand button: show more in Frame A -->
														<button
															type="button"
															class="text-xs px-2 py-1 bg-gray-100 hover:bg-gray-200 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 rounded transition-colors"
															on:click|stopPropagation={() => showArtifactPreview = true}
															title="Expand preview in chat"
														>
															▶ Expand
														</button>
														<!-- View button: open in Frame B -->
														<button
															type="button"
															class="text-xs px-2 py-1 bg-blue-100 hover:bg-blue-200 dark:bg-blue-900/50 dark:hover:bg-blue-800/50 text-blue-700 dark:text-blue-300 rounded transition-colors"
															on:click|stopPropagation={() => showDetailPanel = true}
															title="Open in side panel"
														>
															👁️ View
														</button>
													</div>
												</div>
											</div>
										{:else}
											<!-- Expanded: Show full artifact preview -->
											<div class="artifact-collapsed-view bg-gradient-to-r from-blue-50 to-purple-50 dark:from-blue-900/20 dark:to-purple-900/20 rounded-lg p-3 mb-2 border border-blue-200 dark:border-blue-800">
												<div class="flex items-center justify-between">
													<div class="flex items-center gap-2">
														<div class="text-blue-600 dark:text-blue-400 text-lg">📦</div>
														<div>
															<div class="text-sm font-semibold text-gray-900 dark:text-gray-100">
																{claudeArtifactData.title}
															</div>
															<div class="text-xs text-gray-600 dark:text-gray-400">
																Type: {claudeArtifactData.type} • ID: {claudeArtifactData.identifier}
															</div>
														</div>
													</div>
													<div class="flex items-center gap-2">
														<button
															type="button"
															class="text-xs px-2 py-1 bg-gray-100 hover:bg-gray-200 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 rounded transition-colors"
															on:click={() => showArtifactPreview = false}
															title="Minimize artifact preview"
														>
															▼ Minimize
														</button>
														<button
															type="button"
															class="text-xs px-2 py-1 bg-gray-100 hover:bg-gray-200 dark:bg-gray-700 dark:hover:bg-gray-600 text-gray-700 dark:text-gray-300 rounded transition-colors"
															on:click={() => (showArtifactCode = !showArtifactCode)}
														>
															{showArtifactCode ? '🔼 Hide Code' : '👁️ Code'}
														</button>
														<button
															type="button"
															class="text-xs px-2 py-1 bg-blue-100 hover:bg-blue-200 dark:bg-blue-900/50 dark:hover:bg-blue-800/50 text-blue-700 dark:text-blue-300 rounded transition-colors"
															on:click={() => showDetailPanel = true}
															title="Open in side panel"
														>
															🖥️ Panel
														</button>
													</div>
												</div>

											{#if showArtifactCode}
												<div class="mt-3 pt-3 border-t border-blue-200 dark:border-blue-800">
													<ContentRenderer
												id={`${chatId}-${message.id}`}
												messageId={message.id}
												{history}
												{selectedModels}
												content={message.content}
												sources={message.sources}
												floatingButtons={message?.done &&
													!readOnly &&
													($settings?.showFloatingActionButtons ?? true)}
												save={!readOnly}
												preview={!readOnly}
												{editCodeBlock}
												{topPadding}
												done={($settings?.chatFadeStreamingText ?? true)
													? (message?.done ?? false)
													: true}
												{model}
												onTaskClick={async (e) => {
													console.log(e);
												}}
												onSourceClick={async (id, idx) => {
													console.log(id, idx);
		
													if (citationsElement) {
														citationsElement?.showSourceModal(idx - 1);
													}
												}}
												onAddMessages={({ modelId, parentId, messages }) => {
													addMessages({ modelId, parentId, messages });
												}}
												onSave={({ raw, oldContent, newContent }) => {
													history.messages[message.id].content = history.messages[
														message.id
													].content.replace(raw, raw.replace(oldContent, newContent));

													updateChat();
												}}
													/>
												</div>
											{/if}
										</div>
									{/if}
									{/if}

									<!-- LangGraph Step Display (ALWAYS show if steps detected, regardless of artifact) -->
									{#if showStepDisplay && extractedSteps.length > 0}
										{#if useLangGraphRenderer && langGraphSteps.length > 0}
											<!-- Enhanced LangGraph renderer with pattern colors/icons -->
											<LangGraphStepRenderer
												steps={langGraphSteps}
												isStreaming={!message.done}
												{chatId}
												queryText={userQuery}
												on:openArtifact={(e) => {
													// Open sub-block artifact in Frame B
													const { artifact } = e.detail;
													showDetailPanel = true;
													claudeArtifactData = {
														identifier: artifact.identifier,
														title: artifact.title,
														type: artifact.type,
														language: artifact.language || 'text',
														content: artifact.content
													};
												}}
											/>
										{:else}
											<!-- Default step display (Claude.ai style) -->
											<StepDisplay
												steps={extractedSteps}
												title={extractedSteps.length > 3 ? 'Analysis Steps' : 'Steps'}
											/>
										{/if}
									{/if}

									<!-- Normal message content rendering -->
									<!-- When using LangGraphRenderer:
									     - DO NOT render raw message.content (would duplicate step text)
									     - ONLY render displayContent (Final Answer) if it exists
									     When NOT using LangGraphRenderer:
									     - Render full message.content as normal
									-->
									{#if !hasClaudeArtifact}
										{#if useLangGraphRenderer && langGraphSteps.length > 0}
											<!-- LangGraph mode: Show Final Answer with Claude-style artifact cards -->
											{#if displayContent && displayContent.trim().length > 0}
												<!-- Show artifact cards (Claude.ai style - compact inline cards) -->
												{#if finalAnswerArtifacts.length > 0}
													<div class="artifact-cards-container my-3 space-y-2">
														{#each finalAnswerArtifacts as artifact (artifact?.identifier || artifact?.id)}
															{#if artifact}
																<ArtifactCardInline
																	{artifact}
																	{chatId}
																	token={localStorage.getItem('token') || ''}
																	on:open={(e) => {
																		// Open Frame B with this artifact
																		showDetailPanel = true;
																		claudeArtifactData = e.detail.artifact;
																	}}
																/>
															{/if}
														{/each}
													</div>
												{/if}

												<!-- Show remaining text content (after artifacts extracted) -->
												{#if finalAnswerTextContent && finalAnswerTextContent.trim().length > 0}
													{#if shouldShowInline && contentClassification}
														<InlineContent
															id={`${chatId}-${message.id}-final`}
															content={finalAnswerTextContent}
															{codeBlocks}
															{model}
															done={message?.done ?? false}
															showCopyIcon={message?.done ?? false}
														/>
													{:else}
														<ContentRenderer
															id={`${chatId}-${message.id}-final`}
															messageId={message.id}
															{history}
															{selectedModels}
															content={finalAnswerTextContent}
															sources={message.sources}
															floatingButtons={message?.done &&
																!readOnly &&
																($settings?.showFloatingActionButtons ?? true)}
															save={!readOnly}
															preview={!readOnly}
															{editCodeBlock}
															{topPadding}
															done={($settings?.chatFadeStreamingText ?? true)
																? (message?.done ?? false)
																: true}
															{model}
														/>
													{/if}
												{/if}
											{/if}
											<!-- If no Final Answer yet, don't render anything extra -->
										{:else}
											<!-- Normal mode (no LangGraph steps): render full content -->
											<!-- Check if should show inline with copy icon (short content <80 lines) -->
											{#if shouldShowInline && contentClassification}
												<!-- Inline Content with copy icon (Claude.ai style for short content) -->
												<InlineContent
													id={`${chatId}-${message.id}`}
													content={message.content}
												{codeBlocks}
												{model}
												done={message?.done ?? false}
												showCopyIcon={message?.done ?? false}
												onCodeBlockClick={(block) => {
													// Open code block in Frame B as artifact
													showDetailPanel = true;
													claudeArtifactData = {
														identifier: `code-${block.startLine}`,
														title: `${block.language || 'Code'} (${block.lineCount} lines)`,
														type: 'text/code',
														language: block.language,
														content: block.code
													};
												}}
												on:openCodeInArtifact={(e) => {
													const { block } = e.detail;
													showDetailPanel = true;
													claudeArtifactData = {
														identifier: `code-${block.startLine}`,
														title: `${block.language || 'Code'} (${block.lineCount} lines)`,
														type: 'text/code',
														language: block.language,
														content: block.code
													};
												}}
											/>
											{:else}
												<!-- Normal message rendering (no artifact, no LangGraph) -->
												<ContentRenderer
													id={`${chatId}-${message.id}`}
													messageId={message.id}
													{history}
													{selectedModels}
													content={message.content}
													sources={message.sources}
													floatingButtons={message?.done &&
														!readOnly &&
														($settings?.showFloatingActionButtons ?? true)}
													save={!readOnly}
													preview={!readOnly}
													{editCodeBlock}
													{topPadding}
													done={($settings?.chatFadeStreamingText ?? true)
														? (message?.done ?? false)
														: true}
													{model}
													onTaskClick={async (e) => {
														console.log(e);
													}}
													onSourceClick={async (id, idx) => {
														console.log(id, idx);

														if (citationsElement) {
															citationsElement?.showSourceModal(idx - 1);
														}
													}}
													onAddMessages={({ modelId, parentId, messages }) => {
														addMessages({ modelId, parentId, messages });
													}}
													onSave={({ raw, oldContent, newContent }) => {
														history.messages[message.id].content = history.messages[
															message.id
														].content.replace(raw, raw.replace(oldContent, newContent));

														updateChat();
													}}
												/>
											{/if}
										{/if}
									{/if}

									<!-- Streaming indicator: Shows while LangGraph is still processing -->
									{#if !message.done && message.content && message.content.length > 0}
										<div class="streaming-active-indicator flex items-center gap-2 mt-3 mb-1">
											<div class="flex items-center gap-1.5">
												<span class="streaming-dot"></span>
												<span class="streaming-dot"></span>
												<span class="streaming-dot"></span>
											</div>
											<span class="text-xs text-gray-500 dark:text-gray-400 animate-pulse">
												Đang xử lý...
											</span>
										</div>
									{/if}

									<!-- HITL Action Panel: Shows when workflow is interrupted and waiting for user input -->
									{#if isInterrupted && hitlData}
										<HITLActionPanel
											{hitlData}
											threadId={hitlThreadId}
											runId={hitlRunId}
											on:hitlAction={(e) => handleHITLActionLocal(e.detail)}
										/>
									{/if}
								{/if}

								{#if message?.error}
									<Error content={message?.error?.content ?? message.content} />
								{/if}

								{#if (message?.sources || message?.citations) && (model?.info?.meta?.capabilities?.citations ?? true)}
									<Citations
										bind:this={citationsElement}
										id={message?.id}
										sources={message?.sources ?? message?.citations}
										{readOnly}
									/>
								{/if}

								{#if message.code_executions}
									<CodeExecutions codeExecutions={message.code_executions} />
								{/if}

								<!-- Artifacts Panel -->
								{#if message.content && !message.error}
									<ArtifactsPanel
										messageContent={message.content}
										visible={showArtifacts}
										bind:this={artifactsPanel}
										on:artifactsChanged={(e) => {
											hasArtifactsDetected = e.detail.hasArtifacts;
										}}
									/>
								{/if}
							</div>
						{/if}

						<div
							bind:this={contentContainerElement}
							class="w-full flex flex-col relative {edit ? 'hidden' : ''}"
							id="response-content-container"
						>
							{#if message.content === '' && !message.done && !message.error && !hasVisibleStatus}
								<Skeleton />
							{:else if message.content && message.error !== true}
								<!-- always show message contents even if there's an error -->
								<!-- unless message.error === true which is legacy error handling, where the error message is stored in message.content -->
								<ContentRenderer
									id={`${chatId}-${message.id}`}
									content={message.content}
									sources={message.sources}
									floatingButtons={message?.done &&
										!readOnly &&
										($settings?.showFloatingActionButtons ?? true)}
									save={!readOnly}
									preview={!readOnly}
									{editCodeBlock}
									{topPadding}
									done={($settings?.chatFadeStreamingText ?? true)
										? (message?.done ?? false)
										: true}
									{model}
									onTaskClick={async (e) => {
										console.log(e);
									}}
									onSourceClick={async (id) => {
										console.log(id);

										if (citationsElement) {
											citationsElement?.showSourceModal(id);
										}
									}}
									onSetInputText={(text) => {
										setInputText(text);
									}}
									onSave={({ raw, oldContent, newContent }) => {
										history.messages[message.id].content = history.messages[
											message.id
										].content.replace(raw, raw.replace(oldContent, newContent));

										updateChat();
									}}
								/>
							{/if}

							{#if message?.error}
								<Error content={message?.error?.content ?? message.content} />
							{/if}

							{#if (message?.sources || message?.citations) && (model?.info?.meta?.capabilities?.citations ?? true)}
								<Citations
									bind:this={citationsElement}
									id={message?.id}
									{chatId}
									sources={message?.sources ?? message?.citations}
									{readOnly}
								/>
							{/if}

							{#if message.code_executions}
								<CodeExecutions codeExecutions={message.code_executions} />
							{/if}
						</div>
					</div>
				</div>

				{#if !edit}
					<div
						bind:this={buttonsContainerElement}
						class="flex justify-start overflow-x-auto buttons text-gray-600 dark:text-gray-500 mt-0.5"
					>
						{#if message.done || siblings.length > 1}
							{#if siblings.length > 1}
								<div class="flex self-center min-w-fit" dir="ltr">
									<button
										aria-label={$i18n.t('Previous message')}
										class="self-center p-1 hover:bg-black/5 dark:hover:bg-white/5 dark:hover:text-white hover:text-black rounded-md transition"
										on:click={() => {
											showPreviousMessage(message);
										}}
									>
										<svg
											aria-hidden="true"
											xmlns="http://www.w3.org/2000/svg"
											fill="none"
											viewBox="0 0 24 24"
											stroke="currentColor"
											stroke-width="2.5"
											class="size-3.5"
										>
											<path
												stroke-linecap="round"
												stroke-linejoin="round"
												d="M15.75 19.5 8.25 12l7.5-7.5"
											/>
										</svg>
									</button>

									{#if messageIndexEdit}
										<div
											class="text-sm flex justify-center font-semibold self-center dark:text-gray-100 min-w-fit"
										>
											<input
												id="message-index-input-{message.id}"
												type="number"
												value={siblings.indexOf(message.id) + 1}
												min="1"
												max={siblings.length}
												on:focus={(e) => {
													e.target.select();
												}}
												on:blur={(e) => {
													gotoMessage(message, e.target.value - 1);
													messageIndexEdit = false;
												}}
												on:keydown={(e) => {
													if (e.key === 'Enter') {
														gotoMessage(message, e.target.value - 1);
														messageIndexEdit = false;
													}
												}}
												class="bg-transparent font-semibold self-center dark:text-gray-100 min-w-fit outline-hidden"
											/>/{siblings.length}
										</div>
									{:else}
										<!-- svelte-ignore a11y-no-static-element-interactions -->
										<div
											class="text-sm tracking-widest font-semibold self-center dark:text-gray-100 min-w-fit"
											on:dblclick={async () => {
												messageIndexEdit = true;

												await tick();
												const input = document.getElementById(`message-index-input-${message.id}`);
												if (input) {
													input.focus();
													input.select();
												}
											}}
										>
											{siblings.indexOf(message.id) + 1}/{siblings.length}
										</div>
									{/if}

									<button
										class="self-center p-1 hover:bg-black/5 dark:hover:bg-white/5 dark:hover:text-white hover:text-black rounded-md transition"
										on:click={() => {
											showNextMessage(message);
										}}
										aria-label={$i18n.t('Next message')}
									>
										<svg
											xmlns="http://www.w3.org/2000/svg"
											fill="none"
											aria-hidden="true"
											viewBox="0 0 24 24"
											stroke="currentColor"
											stroke-width="2.5"
											class="size-3.5"
										>
											<path
												stroke-linecap="round"
												stroke-linejoin="round"
												d="m8.25 4.5 7.5 7.5-7.5 7.5"
											/>
										</svg>
									</button>
								</div>
							{/if}

							{#if message.done}
								{#if !readOnly}
									{#if $user?.role === 'user' ? ($user?.permissions?.chat?.edit ?? true) : true}
										<Tooltip content={$i18n.t('Edit')} placement="bottom">
											<button
												aria-label={$i18n.t('Edit')}
												class="{isLastMessage || ($settings?.highContrastMode ?? false)
													? 'visible'
													: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg dark:hover:text-white hover:text-black transition"
												on:click={() => {
													editMessageHandler();
												}}
											>
												<svg
													xmlns="http://www.w3.org/2000/svg"
													fill="none"
													viewBox="0 0 24 24"
													stroke-width="2.3"
													aria-hidden="true"
													stroke="currentColor"
													class="w-4 h-4"
												>
													<path
														stroke-linecap="round"
														stroke-linejoin="round"
														d="M16.862 4.487l1.687-1.688a1.875 1.875 0 112.652 2.652L6.832 19.82a4.5 4.5 0 01-1.897 1.13l-2.685.8.8-2.685a4.5 4.5 0 011.13-1.897L16.863 4.487zm0 0L19.5 7.125"
													/>
												</svg>
											</button>
										</Tooltip>
									{/if}
								{/if}

								<Tooltip content={$i18n.t('Copy')} placement="bottom">
									<button
										aria-label={$i18n.t('Copy')}
										class="{isLastMessage || ($settings?.highContrastMode ?? false)
											? 'visible'
											: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg dark:hover:text-white hover:text-black transition copy-response-button"
										on:click={() => {
											copyToClipboard(message.content);
										}}
									>
										<svg
											xmlns="http://www.w3.org/2000/svg"
											fill="none"
											aria-hidden="true"
											viewBox="0 0 24 24"
											stroke-width="2.3"
											stroke="currentColor"
											class="w-4 h-4"
										>
											<path
												stroke-linecap="round"
												stroke-linejoin="round"
												d="M15.666 3.888A2.25 2.25 0 0013.5 2.25h-3c-1.03 0-1.9.693-2.166 1.638m7.332 0c.055.194.084.4.084.612v0a.75.75 0 01-.75.75H9a.75.75 0 01-.75-.75v0c0-.212.03-.418.084-.612m7.332 0c.646.049 1.288.11 1.927.184 1.1.128 1.907 1.077 1.907 2.185V19.5a2.25 2.25 0 01-2.25 2.25H6.75A2.25 2.25 0 014.5 19.5V6.257c0-1.108.806-2.057 1.907-2.185a48.208 48.208 0 011.927-.184"
											/>
										</svg>
									</button>
								</Tooltip>

								<!-- Artifacts Toggle Button - Only show if artifacts detected -->
								{#if hasArtifactsDetected}
									<Tooltip content={$i18n.t('Show Artifacts')} placement="bottom">
										<button
											aria-label={$i18n.t('Show Artifacts')}
											class="{isLastMessage || ($settings?.highContrastMode ?? false)
												? 'visible'
												: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg dark:hover:text-white hover:text-black transition artifacts-toggle-btn"
											on:click={() => {
												artifactsPanel?.togglePanel();
											}}
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												fill="none"
												viewBox="0 0 24 24"
												stroke-width="2.3"
												stroke="currentColor"
												class="w-4 h-4"
											>
												<rect x="3" y="3" width="18" height="18" rx="2" stroke-width="2" />
												<path d="M9 9L15 15" stroke-width="2" stroke-linecap="round" />
												<path d="M15 9L9 15" stroke-width="2" stroke-linecap="round" />
											</svg>
										</button>
									</Tooltip>
								{/if}

								<!-- N9 Workflow Tracker Button - Show for LangGraph pipeline responses -->
								{#if isN9WorkflowMessage}
									<Tooltip content={$i18n.t('View Workflow')} placement="bottom">
										<button
											aria-label={$i18n.t('View Workflow')}
											class="{isLastMessage || ($settings?.highContrastMode ?? false)
												? 'visible'
												: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg dark:hover:text-white hover:text-black transition workflow-toggle-btn"
											on:click={() => {
												// Use message.id as thread_id for workflow tracking
												workflowTracker.setThreadId(chatId || message.id);
												workflowTracker.open();
											}}
										>
											<svg
												xmlns="http://www.w3.org/2000/svg"
												fill="none"
												viewBox="0 0 24 24"
												stroke-width="2"
												stroke="currentColor"
												class="w-4 h-4"
											>
												<!-- Workflow/Graph icon -->
												<circle cx="5" cy="6" r="2" stroke-width="2" />
												<circle cx="12" cy="12" r="2" stroke-width="2" />
												<circle cx="19" cy="6" r="2" stroke-width="2" />
												<circle cx="12" cy="18" r="2" stroke-width="2" />
												<path d="M7 7L10 10" stroke-width="2" stroke-linecap="round" />
												<path d="M14 10L17 7" stroke-width="2" stroke-linecap="round" />
												<path d="M12 14L12 16" stroke-width="2" stroke-linecap="round" />
											</svg>
										</button>
									</Tooltip>
								{/if}

								{#if $user?.role === 'admin' || ($user?.permissions?.chat?.tts ?? true)}
									<Tooltip content={$i18n.t('Read Aloud')} placement="bottom">
										<button
											aria-label={$i18n.t('Read Aloud')}
											id="speak-button-{message.id}"
											class="{isLastMessage || ($settings?.highContrastMode ?? false)
												? 'visible'
												: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg dark:hover:text-white hover:text-black transition"
											on:click={() => {
												if (!loadingSpeech) {
													if (speaking) {
														stopAudio();
													} else {
														speak();
													}
												}
											}}
										>
											{#if loadingSpeech}
												<svg
													class=" w-4 h-4"
													fill="currentColor"
													viewBox="0 0 24 24"
													aria-hidden="true"
													xmlns="http://www.w3.org/2000/svg"
												>
													<style>
														.spinner_S1WN {
															animation: spinner_MGfb 0.8s linear infinite;
															animation-delay: -0.8s;
														}

														.spinner_Km9P {
															animation-delay: -0.65s;
														}

														.spinner_JApP {
															animation-delay: -0.5s;
														}

														@keyframes spinner_MGfb {
															93.75%,
															100% {
																opacity: 0.2;
															}
														}
													</style>
													<circle class="spinner_S1WN" cx="4" cy="12" r="3" />
													<circle class="spinner_S1WN spinner_Km9P" cx="12" cy="12" r="3" />
													<circle class="spinner_S1WN spinner_JApP" cx="20" cy="12" r="3" />
												</svg>
											{:else if speaking}
												<svg
													xmlns="http://www.w3.org/2000/svg"
													fill="none"
													viewBox="0 0 24 24"
													aria-hidden="true"
													stroke-width="2.3"
													stroke="currentColor"
													class="w-4 h-4"
												>
													<path
														stroke-linecap="round"
														stroke-linejoin="round"
														d="M17.25 9.75 19.5 12m0 0 2.25 2.25M19.5 12l2.25-2.25M19.5 12l-2.25 2.25m-10.5-6 4.72-4.72a.75.75 0 0 1 1.28.53v15.88a.75.75 0 0 1-1.28.53l-4.72-4.72H4.51c-.88 0-1.704-.507-1.938-1.354A9.009 9.009 0 0 1 2.25 12c0-.83.112-1.633.322-2.396C2.806 8.756 3.63 8.25 4.51 8.25H6.75Z"
													/>
												</svg>
											{:else}
												<svg
													xmlns="http://www.w3.org/2000/svg"
													fill="none"
													viewBox="0 0 24 24"
													aria-hidden="true"
													stroke-width="2.3"
													stroke="currentColor"
													class="w-4 h-4"
												>
													<path
														stroke-linecap="round"
														stroke-linejoin="round"
														d="M19.114 5.636a9 9 0 010 12.728M16.463 8.288a5.25 5.25 0 010 7.424M6.75 8.25l4.72-4.72a.75.75 0 011.28.53v15.88a.75.75 0 01-1.28.53l-4.72-4.72H4.51c-.88 0-1.704-.507-1.938-1.354A9.01 9.01 0 012.25 12c0-.83.112-1.633.322-2.396C2.806 8.756 3.63 8.25 4.51 8.25H6.75z"
													/>
												</svg>
											{/if}
										</button>
									</Tooltip>
								{/if}

								{#if message.usage}
									<Tooltip
										content={message.usage
											? `<pre>${sanitizeResponseContent(
													JSON.stringify(message.usage, null, 2)
														.replace(/"([^(")"]+)":/g, '$1:')
														.slice(1, -1)
														.split('\n')
														.map((line) => line.slice(2))
														.map((line) => (line.endsWith(',') ? line.slice(0, -1) : line))
														.join('\n')
												)}</pre>`
											: ''}
										placement="bottom"
									>
										<button
											aria-hidden="true"
											class=" {isLastMessage || ($settings?.highContrastMode ?? false)
												? 'visible'
												: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg dark:hover:text-white hover:text-black transition whitespace-pre-wrap"
											on:click={() => {
												console.log(message);
											}}
											id="info-{message.id}"
										>
											<svg
												aria-hidden="true"
												xmlns="http://www.w3.org/2000/svg"
												fill="none"
												viewBox="0 0 24 24"
												stroke-width="2.3"
												stroke="currentColor"
												class="w-4 h-4"
											>
												<path
													stroke-linecap="round"
													stroke-linejoin="round"
													d="M11.25 11.25l.041-.02a.75.75 0 011.063.852l-.708 2.836a.75.75 0 001.063.853l.041-.021M21 12a9 9 0 11-18 0 9 9 0 0118 0zm-9-3.75h.008v.008H12V8.25z"
												/>
											</svg>
										</button>
									</Tooltip>
								{/if}

								{#if !readOnly}
									{#if !$temporaryChatEnabled && ($config?.features.enable_message_rating ?? true) && ($user?.role === 'admin' || ($user?.permissions?.chat?.rate_response ?? true))}
										<Tooltip content={$i18n.t('Good Response')} placement="bottom">
											<button
												aria-label={$i18n.t('Good Response')}
												class="{isLastMessage || ($settings?.highContrastMode ?? false)
													? 'visible'
													: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg {(
													message?.annotation?.rating ?? ''
												).toString() === '1'
													? 'bg-gray-100 dark:bg-gray-800'
													: ''} dark:hover:text-white hover:text-black transition disabled:cursor-progress disabled:hover:bg-transparent"
												disabled={feedbackLoading}
												on:click={async () => {
													await feedbackHandler(1);
													window.setTimeout(() => {
														document
															.getElementById(`message-feedback-${message.id}`)
															?.scrollIntoView();
													}, 0);
												}}
											>
												<svg
													aria-hidden="true"
													stroke="currentColor"
													fill="none"
													stroke-width="2.3"
													viewBox="0 0 24 24"
													stroke-linecap="round"
													stroke-linejoin="round"
													class="w-4 h-4"
													xmlns="http://www.w3.org/2000/svg"
												>
													<path
														d="M14 9V5a3 3 0 0 0-3-3l-4 9v11h11.28a2 2 0 0 0 2-1.7l1.38-9a2 2 0 0 0-2-2.3zM7 22H4a2 2 0 0 1-2-2v-7a2 2 0 0 1 2-2h3"
													/>
												</svg>
											</button>
										</Tooltip>

										<Tooltip content={$i18n.t('Bad Response')} placement="bottom">
											<button
												aria-label={$i18n.t('Bad Response')}
												class="{isLastMessage || ($settings?.highContrastMode ?? false)
													? 'visible'
													: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg {(
													message?.annotation?.rating ?? ''
												).toString() === '-1'
													? 'bg-gray-100 dark:bg-gray-800'
													: ''} dark:hover:text-white hover:text-black transition disabled:cursor-progress disabled:hover:bg-transparent"
												disabled={feedbackLoading}
												on:click={async () => {
													await feedbackHandler(-1);
													window.setTimeout(() => {
														document
															.getElementById(`message-feedback-${message.id}`)
															?.scrollIntoView();
													}, 0);
												}}
											>
												<svg
													aria-hidden="true"
													stroke="currentColor"
													fill="none"
													stroke-width="2.3"
													viewBox="0 0 24 24"
													stroke-linecap="round"
													stroke-linejoin="round"
													class="w-4 h-4"
													xmlns="http://www.w3.org/2000/svg"
												>
													<path
														d="M10 15v4a3 3 0 0 0 3 3l4-9V2H5.72a2 2 0 0 0-2 1.7l-1.38 9a2 2 0 0 0 2 2.3zm7-13h2.67A2.31 2.31 0 0 1 22 4v7a2.31 2.31 0 0 1-2.33 2H17"
													/>
												</svg>
											</button>
										</Tooltip>
									{/if}

									{#if isLastMessage && ($user?.role === 'admin' || ($user?.permissions?.chat?.continue_response ?? true))}
										<Tooltip content={$i18n.t('Continue Response')} placement="bottom">
											<button
												aria-label={$i18n.t('Continue Response')}
												type="button"
												id="continue-response-button"
												class="{isLastMessage || ($settings?.highContrastMode ?? false)
													? 'visible'
													: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg dark:hover:text-white hover:text-black transition"
												on:click={() => {
													continueResponse();
												}}
											>
												<svg
													aria-hidden="true"
													xmlns="http://www.w3.org/2000/svg"
													fill="none"
													viewBox="0 0 24 24"
													stroke-width="2.3"
													stroke="currentColor"
													class="w-4 h-4"
												>
													<path
														stroke-linecap="round"
														stroke-linejoin="round"
														d="M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z"
													/>
													<path
														stroke-linecap="round"
														stroke-linejoin="round"
														d="M15.91 11.672a.375.375 0 0 1 0 .656l-5.603 3.113a.375.375 0 0 1-.557-.328V8.887c0-.286.307-.466.557-.327l5.603 3.112Z"
													/>
												</svg>
											</button>
										</Tooltip>
									{/if}

									{#if $user?.role === 'admin' || ($user?.permissions?.chat?.regenerate_response ?? true)}
										{#if $settings?.regenerateMenu ?? true}
											<button
												type="button"
												class="hidden regenerate-response-button"
												on:click={() => {
													showRateComment = false;
													regenerateResponse(message);

													(model?.actions ?? []).forEach((action) => {
														dispatch('action', {
															id: action.id,
															event: {
																id: 'regenerate-response',
																data: {
																	messageId: message.id
																}
															}
														});
													});
												}}
											/>

											<RegenerateMenu
												onRegenerate={(prompt = null) => {
													showRateComment = false;
													regenerateResponse(message, prompt);

													(model?.actions ?? []).forEach((action) => {
														dispatch('action', {
															id: action.id,
															event: {
																id: 'regenerate-response',
																data: {
																	messageId: message.id
																}
															}
														});
													});
												}}
											>
												<Tooltip content={$i18n.t('Regenerate')} placement="bottom">
													<div
														aria-label={$i18n.t('Regenerate')}
														class="{isLastMessage
															? 'visible'
															: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg dark:hover:text-white hover:text-black transition"
													>
														<svg
															xmlns="http://www.w3.org/2000/svg"
															fill="none"
															viewBox="0 0 24 24"
															stroke-width="2.3"
															aria-hidden="true"
															stroke="currentColor"
															class="w-4 h-4"
														>
															<path
																stroke-linecap="round"
																stroke-linejoin="round"
																d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182m0-4.991v4.99"
															/>
														</svg>
													</div>
												</Tooltip>
											</RegenerateMenu>
										{:else}
											<Tooltip content={$i18n.t('Regenerate')} placement="bottom">
												<button
													type="button"
													aria-label={$i18n.t('Regenerate')}
													class="{isLastMessage
														? 'visible'
														: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg dark:hover:text-white hover:text-black transition regenerate-response-button"
													on:click={() => {
														showRateComment = false;
														regenerateResponse(message);

														(model?.actions ?? []).forEach((action) => {
															dispatch('action', {
																id: action.id,
																event: {
																	id: 'regenerate-response',
																	data: {
																		messageId: message.id
																	}
																}
															});
														});
													}}
												>
													<svg
														xmlns="http://www.w3.org/2000/svg"
														fill="none"
														viewBox="0 0 24 24"
														stroke-width="2.3"
														aria-hidden="true"
														stroke="currentColor"
														class="w-4 h-4"
													>
														<path
															stroke-linecap="round"
															stroke-linejoin="round"
															d="M16.023 9.348h4.992v-.001M2.985 19.644v-4.992m0 0h4.992m-4.993 0l3.181 3.183a8.25 8.25 0 0013.803-3.7M4.031 9.865a8.25 8.25 0 0113.803-3.7l3.181 3.182m0-4.991v4.99"
														/>
													</svg>
												</button>
											</Tooltip>
										{/if}
									{/if}

									{#if $user?.role === 'admin' || ($user?.permissions?.chat?.delete_message ?? true)}
										{#if siblings.length > 1}
											<Tooltip content={$i18n.t('Delete')} placement="bottom">
												<button
													type="button"
													aria-label={$i18n.t('Delete')}
													id="delete-response-button"
													class="{isLastMessage || ($settings?.highContrastMode ?? false)
														? 'visible'
														: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg dark:hover:text-white hover:text-black transition"
													on:click={(e) => {
														if (e.shiftKey) {
															deleteMessageHandler();
														} else {
															showDeleteConfirm = true;
														}
													}}
												>
													<svg
														xmlns="http://www.w3.org/2000/svg"
														fill="none"
														viewBox="0 0 24 24"
														stroke-width="2"
														stroke="currentColor"
														aria-hidden="true"
														class="w-4 h-4"
													>
														<path
															stroke-linecap="round"
															stroke-linejoin="round"
															d="m14.74 9-.346 9m-4.788 0L9.26 9m9.968-3.21c.342.052.682.107 1.022.166m-1.022-.165L18.16 19.673a2.25 2.25 0 0 1-2.244 2.077H8.084a2.25 2.25 0 0 1-2.244-2.077L4.772 5.79m14.456 0a48.108 48.108 0 0 0-3.478-.397m-12 .562c.34-.059.68-.114 1.022-.165m0 0a48.11 48.11 0 0 1 3.478-.397m7.5 0v-.916c0-1.18-.91-2.164-2.09-2.201a51.964 51.964 0 0 0-3.32 0c-1.18.037-2.09 1.022-2.09 2.201v.916m7.5 0a48.667 48.667 0 0 0-7.5 0"
														/>
													</svg>
												</button>
											</Tooltip>
										{/if}
									{/if}

									{#each model?.actions ?? [] as action}
										<Tooltip content={action.name} placement="bottom">
											<button
												type="button"
												aria-label={action.name}
												class="{isLastMessage || ($settings?.highContrastMode ?? false)
													? 'visible'
													: 'invisible group-hover:visible'} p-1.5 hover:bg-black/5 dark:hover:bg-white/5 rounded-lg dark:hover:text-white hover:text-black transition"
												on:click={() => {
													actionMessage(action.id, message);
												}}
											>
												{#if action?.icon}
													<div class="size-4">
														<img
															src={action.icon}
															class="w-4 h-4 {action.icon.includes('data:image/svg')
																? 'dark:invert-[80%]'
																: ''}"
															style="fill: currentColor;"
															alt={action.name}
															draggable="false"
														/>
													</div>
												{:else}
													<Sparkles strokeWidth="2.1" className="size-4" />
												{/if}
											</button>
										</Tooltip>
									{/each}
								{/if}
							{/if}
						{/if}
					</div>

					{#if message.done && showRateComment}
						<RateComment
							bind:message
							bind:show={showRateComment}
							on:save={async (e) => {
								await feedbackHandler(null, {
									...e.detail
								});
							}}
						/>
					{/if}

					{#if (isLastMessage || ($settings?.keepFollowUpPrompts ?? false)) && message.done && !readOnly && (message?.followUps ?? []).length > 0}
						<div class="mt-2.5" in:fade={{ duration: 100 }}>
							<FollowUps
								followUps={message?.followUps}
								onClick={(prompt) => {
									if ($settings?.insertFollowUpPrompt ?? false) {
										// Insert the follow-up prompt into the input box
										setInputText(prompt);
									} else {
										// Submit the follow-up prompt directly
										submitMessage(message?.id, prompt);
									}
								}}
							/>
						</div>
					{/if}
				{/if}
			</div>
		</div>
	</div>
{/key}

<!-- UnifiedFrameB is now rendered in Chat.svelte as a Pane for side-by-side layout -->

<style>
	.buttons::-webkit-scrollbar {
		display: none; /* for Chrome, Safari and Opera */
	}

	.buttons {
		-ms-overflow-style: none; /* IE and Edge */
		scrollbar-width: none; /* Firefox */
	}
</style>
