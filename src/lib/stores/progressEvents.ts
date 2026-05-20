/**
 * Progress Events Store
 *
 * Manages SSE progress events from LangGraph server for Claude Code-style display
 *
 * Event types:
 * - tool_start: Tool execution started
 * - tool_end: Tool execution completed
 * - llm_start: LLM inference started
 * - llm_end: LLM inference completed
 * - step_start: Workflow step started
 * - step_end: Workflow step completed
 * - thinking: Thinking/cogitation time
 * - error: Error occurred
 */

import { writable, derived, get } from 'svelte/store';

// ============================================================
// TYPES
// ============================================================

export type ProgressEventType =
  | 'tool_start'
  | 'tool_end'
  | 'llm_start'
  | 'llm_end'
  | 'llm_token'
  | 'step_start'
  | 'step_end'
  | 'thinking'
  | 'thought'
  | 'action'
  | 'observation'
  | 'stream_start'
  | 'stream_end'
  | 'error';

export interface ProgressEvent {
  id: string;
  type: ProgressEventType;
  timestamp: number;
  data: Record<string, any>;
}

export interface ToolCallState {
  id: string;
  name: string;
  inputPreview: string;
  startTime: number;
  endTime?: number;
  durationMs?: number;
  outputSummary?: string;
  success?: boolean;
  isActive: boolean;
  error?: string;
}

export interface ThinkingState {
  totalMs: number;
  formatted: string;
  isActive: boolean;
}

// ============================================================
// STORES
// ============================================================

// Progress events per message (messageId -> ProgressEvent[])
export const progressEventsStore = writable<Map<string, ProgressEvent[]>>(new Map());

// Active tool calls per message (messageId -> Map<toolId, ToolCallState>)
export const activeToolCallsStore = writable<Map<string, Map<string, ToolCallState>>>(new Map());

// Thinking time per message (messageId -> ThinkingState)
export const thinkingTimeStore = writable<Map<string, ThinkingState>>(new Map());

// ============================================================
// HELPER FUNCTIONS
// ============================================================

/**
 * Add a progress event for a message
 */
export function addProgressEvent(messageId: string, event: ProgressEvent): void {
  progressEventsStore.update(store => {
    const events = store.get(messageId) || [];
    const newStore = new Map(store);
    newStore.set(messageId, [...events, event]);
    return newStore;
  });

  // Update derived stores based on event type
  switch (event.type) {
    case 'tool_start':
      handleToolStart(messageId, event);
      break;
    case 'tool_end':
      handleToolEnd(messageId, event);
      break;
    case 'thinking':
      handleThinking(messageId, event);
      break;
    case 'error':
      handleError(messageId, event);
      break;
    case 'stream_end':
      completeAllActiveTools(messageId);
      break;
  }
}

/**
 * Handle tool_start event
 */
function handleToolStart(messageId: string, event: ProgressEvent): void {
  activeToolCallsStore.update(store => {
    const messageTools = new Map(store.get(messageId) || []);

    const toolId = event.data.tool_id || `${event.data.tool_name}-${event.timestamp}`;
    const toolState: ToolCallState = {
      id: toolId,
      name: event.data.tool_name || 'unknown',
      inputPreview: truncateString(event.data.input_preview || '', 60),
      startTime: event.timestamp,
      isActive: true,
      success: undefined
    };

    messageTools.set(toolId, toolState);
    const newStore = new Map(store);
    newStore.set(messageId, messageTools);
    return newStore;
  });
}

/**
 * Handle tool_end event
 */
function handleToolEnd(messageId: string, event: ProgressEvent): void {
  activeToolCallsStore.update(store => {
    const messageTools = store.get(messageId);
    if (!messageTools) return store;

    const toolId = event.data.tool_id || findToolIdByName(messageTools, event.data.tool_name);
    if (!toolId) return store;

    const toolState = messageTools.get(toolId);
    if (toolState) {
      const updatedTool = {
        ...toolState,
        endTime: event.timestamp,
        durationMs: event.data.duration_ms,
        outputSummary: truncateString(event.data.output_summary || '', 100),
        success: event.data.success !== false,
        isActive: false,
      };
      const newMessageTools = new Map(messageTools);
      newMessageTools.set(toolId, updatedTool);
      const newStore = new Map(store);
      newStore.set(messageId, newMessageTools);
      return newStore;
    }

    return store;
  });
}

/**
 * Handle thinking event
 */
function handleThinking(messageId: string, event: ProgressEvent): void {
  thinkingTimeStore.update(store => {
    const thinkingState: ThinkingState = {
      totalMs: event.data.total_thinking_ms || 0,
      formatted: event.data.formatted || formatThinkingTime(event.data.total_thinking_ms || 0),
      isActive: event.data.is_active !== false
    };
    const newStore = new Map(store);
    newStore.set(messageId, thinkingState);
    return newStore;
  });
}

/**
 * Handle error event
 */
function handleError(messageId: string, event: ProgressEvent): void {
  // Mark all active tools as failed
  activeToolCallsStore.update(store => {
    const messageTools = store.get(messageId);
    if (!messageTools) return store;

    const newMessageTools = new Map(messageTools);
    messageTools.forEach((toolState, toolId) => {
      if (toolState.isActive) {
        newMessageTools.set(toolId, {
          ...toolState,
          isActive: false,
          success: false,
          error: event.data.message || 'Unknown error',
        });
      }
    });

    const newStore = new Map(store);
    newStore.set(messageId, newMessageTools);
    return newStore;
  });

  // Mark thinking as inactive
  thinkingTimeStore.update(store => {
    const thinkingState = store.get(messageId);
    if (thinkingState) {
      const newStore = new Map(store);
      newStore.set(messageId, { ...thinkingState, isActive: false });
      return newStore;
    }
    return store;
  });
}

/**
 * Find tool ID by name (for when tool_id is not provided in tool_end)
 */
function findToolIdByName(messageTools: Map<string, ToolCallState>, toolName: string): string | null {
  for (const [toolId, toolState] of messageTools.entries()) {
    if (toolState.name === toolName && toolState.isActive) {
      return toolId;
    }
  }
  return null;
}

/**
 * Truncate string with ellipsis
 */
function truncateString(str: string, maxLength: number): string {
  if (str.length <= maxLength) return str;
  return str.substring(0, maxLength - 3) + '...';
}

/**
 * Format thinking time (ms -> "Xs" or "Xm Ys")
 */
function formatThinkingTime(ms: number): string {
  const seconds = Math.floor(ms / 1000);
  if (seconds < 60) {
    return `${seconds}s`;
  }
  const minutes = Math.floor(seconds / 60);
  const remainingSeconds = seconds % 60;
  return `${minutes}m ${remainingSeconds}s`;
}

/**
 * Clear all progress events for a message
 */
export function clearProgressEvents(messageId: string): void {
  progressEventsStore.update(store => {
    const newStore = new Map(store);
    newStore.delete(messageId);
    return newStore;
  });

  activeToolCallsStore.update(store => {
    const newStore = new Map(store);
    newStore.delete(messageId);
    return newStore;
  });

  thinkingTimeStore.update(store => {
    const newStore = new Map(store);
    newStore.delete(messageId);
    return newStore;
  });
}

/**
 * Get active tool calls for a message
 */
export function getActiveToolCalls(messageId: string): ToolCallState[] {
  const store = get(activeToolCallsStore);
  const messageTools = store.get(messageId);
  if (!messageTools) return [];
  return Array.from(messageTools.values());
}

/**
 * Update a tool call state
 */
export function updateToolCallState(
  messageId: string,
  toolId: string,
  update: Partial<ToolCallState>
): void {
  activeToolCallsStore.update(store => {
    const messageTools = store.get(messageId);
    if (!messageTools) return store;

    const toolState = messageTools.get(toolId);
    if (toolState) {
      const newMessageTools = new Map(messageTools);
      newMessageTools.set(toolId, { ...toolState, ...update });
      const newStore = new Map(store);
      newStore.set(messageId, newMessageTools);
      return newStore;
    }

    return store;
  });
}

/**
 * Get thinking state for a message
 */
export function getThinkingState(messageId: string): ThinkingState | null {
  const store = get(thinkingTimeStore);
  return store.get(messageId) || null;
}

/**
 * Mark all active tool calls as complete (called on stream end)
 */
export function completeAllActiveTools(messageId: string): void {
  activeToolCallsStore.update(store => {
    const messageTools = store.get(messageId);
    if (!messageTools) return store;

    const newMessageTools = new Map(messageTools);
    let changed = false;
    messageTools.forEach((toolState, toolId) => {
      if (toolState.isActive) {
        const endTime = Date.now();
        newMessageTools.set(toolId, {
          ...toolState,
          isActive: false,
          endTime,
          durationMs: toolState.startTime ? endTime - toolState.startTime : undefined,
        });
        changed = true;
      }
    });

    if (!changed) return store;
    const newStore = new Map(store);
    newStore.set(messageId, newMessageTools);
    return newStore;
  });

  // Mark thinking as inactive
  thinkingTimeStore.update(store => {
    const thinkingState = store.get(messageId);
    if (thinkingState) {
      const newStore = new Map(store);
      newStore.set(messageId, { ...thinkingState, isActive: false });
      return newStore;
    }
    return store;
  });
}

// ============================================================
// DERIVED STORES
// ============================================================

/**
 * Derived store: Get all tool calls for a message (sorted by time)
 */
export function getMessageToolCalls(messageId: string) {
  return derived(activeToolCallsStore, $store => {
    const messageTools = $store.get(messageId);
    if (!messageTools) return [];
    return Array.from(messageTools.values()).sort((a, b) => a.startTime - b.startTime);
  });
}

/**
 * Derived store: Get thinking state for a message
 */
export function getMessageThinking(messageId: string) {
  return derived(thinkingTimeStore, $store => {
    return $store.get(messageId) || null;
  });
}

/**
 * Derived store: Check if any tools are active for a message
 */
export function hasActiveTools(messageId: string) {
  return derived(activeToolCallsStore, $store => {
    const messageTools = $store.get(messageId);
    if (!messageTools) return false;
    return Array.from(messageTools.values()).some(tool => tool.isActive);
  });
}

/**
 * Derived store: Get all progress events for a message
 * Used by AgenticLoopDisplay to render the full event timeline
 */
export function getMessageProgressEvents(messageId: string) {
  return derived(progressEventsStore, $store => $store.get(messageId) || []);
}
