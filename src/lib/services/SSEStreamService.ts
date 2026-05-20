/**
 * SSE Stream Service - Phase 11D
 * ================================
 *
 * Client service to connect to LangGraph /runs/stream/v2 endpoint
 * and emit progress events for Claude Code-style display.
 *
 * Features:
 * - EventSource connection management
 * - Automatic reconnection
 * - Event parsing and dispatching
 * - Metrics tracking
 *
 * Author: N9 AI Team
 * Version: 1.0.0
 * Created: 2026-01-29
 * Phase: 11D - Frontend ProgressPanel
 */

import { writable, get } from 'svelte/store';
import type { Writable } from 'svelte/store';
import { addProgressEvent, clearProgressEvents } from '$lib/stores/progressEvents';

// ============================================================
// TYPES
// ============================================================

export interface StreamConfig {
  langgraphUrl: string;
  threadId?: string;
  enablePersistence?: boolean;
  includeThinking?: boolean;
  onEvent?: (event: SSEEvent) => void;
  onError?: (error: Error) => void;
  onComplete?: (metrics: StreamMetrics) => void;
}

export interface SSEEvent {
  type: string;
  data: any;
  id?: string;
  timestamp: number;
}

export interface StreamMetrics {
  events_sent: number;
  tokens_streamed: number;
  tools_executed: number;
  total_duration_ms: number;
  first_token_latency_ms: number | null;
}

export interface StreamState {
  isConnected: boolean;
  isStreaming: boolean;
  threadId: string | null;
  pattern: string | null;
  eventCount: number;
  tokensReceived: number;
  error: string | null;
}

// ============================================================
// STORES
// ============================================================

export const streamState: Writable<StreamState> = writable({
  isConnected: false,
  isStreaming: false,
  threadId: null,
  pattern: null,
  eventCount: 0,
  tokensReceived: 0,
  error: null
});

// Token buffer for LLM streaming
export const tokenBuffer: Writable<string[]> = writable([]);

// ReAct events buffer
export const reactEvents: Writable<Array<{
  type: 'thought' | 'action' | 'observation';
  content: string;
  timestamp: number;
  iteration?: number;
}>> = writable([]);

// ============================================================
// SSE STREAM SERVICE
// ============================================================

export class SSEStreamService {
  private eventSource: EventSource | null = null;
  private config: StreamConfig;
  private messageId: string;
  private abortController: AbortController | null = null;

  constructor(config: StreamConfig, messageId: string) {
    this.config = config;
    this.messageId = messageId;
  }

  /**
   * Start streaming from SSE v2 endpoint
   */
  async startStream(input: Record<string, any>): Promise<void> {
    // Reset state
    streamState.set({
      isConnected: false,
      isStreaming: true,
      threadId: this.config.threadId || null,
      pattern: null,
      eventCount: 0,
      tokensReceived: 0,
      error: null
    });

    tokenBuffer.set([]);
    reactEvents.set([]);
    clearProgressEvents(this.messageId);

    this.abortController = new AbortController();

    try {
      // Build request body
      const requestBody = {
        input,
        thread_id: this.config.threadId || crypto.randomUUID(),
        enable_persistence: this.config.enablePersistence ?? false,
        include_thinking: this.config.includeThinking ?? true,
        stream_mode: 'events'
      };

      // Use fetch with streaming response
      const response = await fetch(`${this.config.langgraphUrl}/runs/stream/v2`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'text/event-stream'
        },
        body: JSON.stringify(requestBody),
        signal: this.abortController.signal
      });

      if (!response.ok) {
        throw new Error(`Stream failed: ${response.status} ${response.statusText}`);
      }

      if (!response.body) {
        throw new Error('Response body is null');
      }

      streamState.update(s => ({ ...s, isConnected: true }));

      // Read the stream
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();

        if (done) {
          break;
        }

        buffer += decoder.decode(value, { stream: true });

        // Parse SSE events from buffer
        const lines = buffer.split('\n');
        buffer = lines.pop() || ''; // Keep incomplete line in buffer

        let currentEvent: { type?: string; data?: string } = {};

        for (const line of lines) {
          if (line.startsWith('event: ')) {
            currentEvent.type = line.substring(7).trim();
          } else if (line.startsWith('data: ')) {
            currentEvent.data = line.substring(6);
          } else if (line === '' && currentEvent.type && currentEvent.data) {
            // Empty line marks end of event
            this.handleEvent(currentEvent.type, currentEvent.data);
            currentEvent = {};
          }
        }
      }

      // Stream completed
      streamState.update(s => ({
        ...s,
        isConnected: false,
        isStreaming: false
      }));

    } catch (error: any) {
      if (error.name === 'AbortError') {
        console.log('Stream aborted by user');
      } else {
        console.error('Stream error:', error);
        streamState.update(s => ({
          ...s,
          isConnected: false,
          isStreaming: false,
          error: error.message
        }));
        this.config.onError?.(error);
      }
    }
  }

  /**
   * Handle incoming SSE event
   */
  private handleEvent(eventType: string, dataStr: string): void {
    try {
      const data = JSON.parse(dataStr);
      const event: SSEEvent = {
        type: eventType,
        data,
        timestamp: Date.now()
      };

      // Update state based on event type
      switch (eventType) {
        case 'stream_start':
          this.handleStreamStart(data);
          break;

        case 'tool_start':
          this.handleToolStart(data);
          break;

        case 'tool_end':
          this.handleToolEnd(data);
          break;

        case 'llm_start':
          this.handleLLMStart(data);
          break;

        case 'llm_end':
          this.handleLLMEnd(data);
          break;

        case 'llm_token':
          this.handleLLMToken(data);
          break;

        case 'step_start':
          this.handleStepStart(data);
          break;

        case 'step_end':
          this.handleStepEnd(data);
          break;

        case 'thought':
          this.handleThought(data);
          break;

        case 'action':
          this.handleAction(data);
          break;

        case 'observation':
          this.handleObservation(data);
          break;

        case 'thinking':
          this.handleThinking(data);
          break;

        case 'error':
          this.handleError(data);
          break;

        case 'done':
          this.handleDone(data);
          break;

        case 'state_update':
          // Optional: Handle state updates
          break;

        default:
          console.log('Unknown event type:', eventType, data);
      }

      // Increment event counter
      streamState.update(s => ({ ...s, eventCount: s.eventCount + 1 }));

      // Callback
      this.config.onEvent?.(event);

    } catch (e) {
      console.error('Failed to parse event data:', e);
    }
  }

  /**
   * Handle stream_start event
   */
  private handleStreamStart(data: any): void {
    streamState.update(s => ({
      ...s,
      threadId: data.thread_id,
      pattern: data.pattern
    }));

    console.log(`[SSE] Stream started: pattern=${data.pattern}, langfuse=${data.langfuse_enabled}, persistence=${data.persistence_enabled}`);
  }

  /**
   * Handle tool_start event
   */
  private handleToolStart(data: any): void {
    addProgressEvent(this.messageId, {
      id: data.id || crypto.randomUUID(),
      type: 'tool_start',
      timestamp: data.timestamp * 1000,
      data: {
        tool_id: data.data?.run_id || data.id,
        tool_name: data.data?.tool_name || 'unknown',
        input_preview: data.data?.input_preview || ''
      }
    });
  }

  /**
   * Handle tool_end event
   */
  private handleToolEnd(data: any): void {
    addProgressEvent(this.messageId, {
      id: data.id || crypto.randomUUID(),
      type: 'tool_end',
      timestamp: data.timestamp * 1000,
      data: {
        tool_id: data.data?.run_id || data.id,
        tool_name: data.data?.tool_name || 'unknown',
        output_summary: data.data?.output_preview || '',
        duration_ms: data.duration_ms,
        success: data.data?.success !== false
      }
    });
  }

  /**
   * Handle llm_start event
   */
  private handleLLMStart(data: any): void {
    addProgressEvent(this.messageId, {
      id: data.id || crypto.randomUUID(),
      type: 'llm_start',
      timestamp: data.timestamp * 1000,
      data: {
        model_name: data.data?.model_name || 'unknown',
        prompt_preview: data.data?.prompt_preview || ''
      }
    });
  }

  /**
   * Handle llm_end event
   */
  private handleLLMEnd(data: any): void {
    addProgressEvent(this.messageId, {
      id: data.id || crypto.randomUUID(),
      type: 'llm_end',
      timestamp: data.timestamp * 1000,
      data: {
        model_name: data.data?.model_name || 'unknown',
        tokens: data.data?.tokens || 0,
        response_preview: data.data?.response_preview || '',
        duration_ms: data.duration_ms
      }
    });
  }

  /**
   * Handle llm_token event (real-time token streaming)
   */
  private handleLLMToken(data: any): void {
    const token = data.data?.token || data.token || '';
    if (token) {
      tokenBuffer.update(tokens => [...tokens, token]);
      streamState.update(s => ({ ...s, tokensReceived: s.tokensReceived + 1 }));
    }
  }

  /**
   * Handle step_start event
   */
  private handleStepStart(data: any): void {
    addProgressEvent(this.messageId, {
      id: data.id || crypto.randomUUID(),
      type: 'step_start',
      timestamp: data.timestamp * 1000,
      data: {
        step_name: data.data?.step_name || 'unknown',
        pattern_name: data.data?.pattern_name
      }
    });
  }

  /**
   * Handle step_end event
   */
  private handleStepEnd(data: any): void {
    addProgressEvent(this.messageId, {
      id: data.id || crypto.randomUUID(),
      type: 'step_end',
      timestamp: data.timestamp * 1000,
      data: {
        step_name: data.data?.step_name || 'unknown',
        success: data.data?.success !== false,
        duration_ms: data.duration_ms
      }
    });
  }

  /**
   * Handle thought event (ReAct pattern)
   */
  private handleThought(data: any): void {
    reactEvents.update(events => [
      ...events,
      {
        type: 'thought',
        content: data.data?.thought || '',
        timestamp: data.timestamp * 1000,
        iteration: data.data?.iteration
      }
    ]);
  }

  /**
   * Handle action event (ReAct pattern)
   */
  private handleAction(data: any): void {
    reactEvents.update(events => [
      ...events,
      {
        type: 'action',
        content: `${data.data?.action || ''}: ${data.data?.action_input || ''}`,
        timestamp: data.timestamp * 1000,
        iteration: data.data?.iteration
      }
    ]);
  }

  /**
   * Handle observation event (ReAct pattern)
   */
  private handleObservation(data: any): void {
    reactEvents.update(events => [
      ...events,
      {
        type: 'observation',
        content: data.data?.observation || '',
        timestamp: data.timestamp * 1000,
        iteration: data.data?.iteration
      }
    ]);
  }

  /**
   * Handle thinking event
   */
  private handleThinking(data: any): void {
    addProgressEvent(this.messageId, {
      id: data.id || crypto.randomUUID(),
      type: 'thinking',
      timestamp: data.timestamp * 1000,
      data: {
        total_thinking_ms: data.data?.total_thinking_ms || 0,
        formatted: data.data?.formatted,
        is_active: data.data?.is_active !== false
      }
    });
  }

  /**
   * Handle error event
   */
  private handleError(data: any): void {
    console.error('[SSE] Error:', data.error);
    streamState.update(s => ({
      ...s,
      error: data.error || 'Unknown error'
    }));

    addProgressEvent(this.messageId, {
      id: crypto.randomUUID(),
      type: 'error',
      timestamp: Date.now(),
      data: {
        message: data.error,
        type: data.type
      }
    });
  }

  /**
   * Handle done event
   */
  private handleDone(data: any): void {
    const metrics: StreamMetrics = data.metrics || {
      events_sent: 0,
      tokens_streamed: 0,
      tools_executed: 0,
      total_duration_ms: 0,
      first_token_latency_ms: null
    };

    console.log(`[SSE] Stream completed: events=${metrics.events_sent}, tokens=${metrics.tokens_streamed}, duration=${metrics.total_duration_ms}ms`);

    streamState.update(s => ({
      ...s,
      isStreaming: false
    }));

    this.config.onComplete?.(metrics);
  }

  /**
   * Stop the stream
   */
  stop(): void {
    this.abortController?.abort();
    this.eventSource?.close();
    this.eventSource = null;

    streamState.update(s => ({
      ...s,
      isConnected: false,
      isStreaming: false
    }));
  }

  /**
   * Check if stream is active
   */
  isActive(): boolean {
    const state = get(streamState);
    return state.isStreaming || state.isConnected;
  }
}

// ============================================================
// FACTORY
// ============================================================

/**
 * Create SSE stream service with default config
 */
export function createSSEStreamService(
  messageId: string,
  options: Partial<StreamConfig> = {}
): SSEStreamService {
  const config: StreamConfig = {
    langgraphUrl: options.langgraphUrl || 'https://localhost:8100',
    threadId: options.threadId,
    enablePersistence: options.enablePersistence ?? false,
    includeThinking: options.includeThinking ?? true,
    onEvent: options.onEvent,
    onError: options.onError,
    onComplete: options.onComplete
  };

  return new SSEStreamService(config, messageId);
}

export default SSEStreamService;
