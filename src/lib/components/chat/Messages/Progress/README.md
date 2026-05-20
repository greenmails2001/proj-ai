# Progress Components - Claude Code Style

Claude Code-style progress display components for Open WebUI, showing real-time tool execution progress from LangGraph SSE events.

**Phase 11D Update:** Enhanced with SSE v2 integration, ReAct pattern support, and token streaming display.

## Components

### 1. ProgressPanel (Phase 11D - Recommended)
Enhanced progress panel with tabs for progress, ReAct events, and token streaming.

**Features:**
- Tabbed interface (Progress / ReAct / Tokens)
- Real-time token streaming display
- ReAct pattern visualization (Thought/Action/Observation)
- Pattern name display
- Quick stats in header (tools, tokens, duration)
- SSE v2 endpoint integration

**Usage:**
```svelte
<script>
  import { ProgressPanel } from '$lib/components/chat/Messages/Progress';
</script>

<ProgressPanel
  messageId={message.id}
  isStreaming={isStreaming}
  showReact={true}
  showTokens={true}
  autoCollapse={true}
/>
```

### 2. SSEProgressDemo (Phase 11D - Integration Example)
Demo component showing full SSE v2 integration with controls.

**Usage:**
```svelte
<script>
  import { SSEProgressDemo } from '$lib/components/chat/Messages/Progress';
</script>

<SSEProgressDemo
  messageId={message.id}
  query={userQuery}
  isStreaming={isStreaming}
  langgraphUrl="https://localhost:8100"
  enablePersistence={true}
  autoStart={true}
/>
```

### 3. ProgressIndicator (Main Container)
Orchestrates the entire progress display with collapsible header.

**Features:**
- Auto-expand when streaming starts
- Auto-collapse 2 seconds after streaming completes
- Shows thinking time and tool calls
- Smooth transitions and auto-scroll

**Usage:**
```svelte
<script>
  import { ProgressIndicator } from '$lib/components/chat/Messages/Progress';
</script>

<ProgressIndicator
  messageId={message.id}
  events={progressEvents}
  isStreaming={isStreaming}
  autoCollapse={true}
/>
```

### 2. ToolCallProgress
Displays individual tool execution in Claude Code format.

**Display Format:**
```
● vanna_generate_sql("Show employees...")
 ⎿ SELECT * FROM employees WHERE dept_id = 10 in 2.3s
```

**Features:**
- Spinning indicator while active
- Shows input preview (truncated to 60 chars)
- Shows output summary and duration when complete
- Green ✓ for success, red ✕ for error

### 3. ThinkingIndicator
Displays thinking/cogitation time.

**Display Format:**
```
✻ Cogitated for 2m 15s
```

**Features:**
- Shimmer animation while thinking
- Purple theme to distinguish from tool calls
- Auto-hide when inactive with no time

## Store Architecture

### progressEvents.ts

**Core Stores:**
- `progressEventsStore`: Raw events per message
- `activeToolCallsStore`: Tool call states per message
- `thinkingTimeStore`: Thinking states per message

**Key Functions:**
```typescript
// Add progress event (auto-updates derived stores)
addProgressEvent(messageId: string, event: ProgressEvent)

// Clear all events for a message
clearProgressEvents(messageId: string)

// Get active tool calls
getActiveToolCalls(messageId: string): ToolCallState[]

// Get thinking state
getThinkingState(messageId: string): ThinkingState | null

// Complete all active tools (call on stream end)
completeAllActiveTools(messageId: string)
```

**Derived Stores:**
```typescript
// Get tool calls for a message (sorted by time)
const toolCallsStore = getMessageToolCalls(messageId);

// Get thinking state for a message
const thinkingStore = getMessageThinking(messageId);

// Check if any tools are active
const hasActiveToolsStore = hasActiveTools(messageId);
```

## Integration Guide

### Step 1: Setup SSE Event Handler

In your message streaming code (e.g., `ResponseMessage.svelte`):

```typescript
import { addProgressEvent, clearProgressEvents } from '$lib/stores/progressEvents';

// Parse SSE events
eventSource.addEventListener('progress', (e) => {
  const data = JSON.parse(e.data);

  const progressEvent: ProgressEvent = {
    id: `${messageId}-${Date.now()}`,
    type: data.type,
    timestamp: data.timestamp || Date.now(),
    data: data
  };

  addProgressEvent(messageId, progressEvent);
});

// Clear on new message
clearProgressEvents(messageId);
```

### Step 2: Add Progress Component to Message Display

```svelte
<script>
  import { ProgressIndicator } from '$lib/components/chat/Messages/Progress';

  let progressEvents = [];
  let isStreaming = false;
</script>

<!-- Show progress before message content -->
{#if isStreaming || progressEvents.length > 0}
  <ProgressIndicator
    messageId={message.id}
    events={progressEvents}
    isStreaming={isStreaming}
  />
{/if}

<!-- Message content -->
<ContentRenderer content={message.content} />
```

### Step 3: Backend Event Format

LangGraph server should emit SSE events with this format:

```json
// Tool Start
{
  "type": "tool_start",
  "tool_id": "uuid-123",
  "tool_name": "vanna_generate_sql",
  "input_preview": "Show employees in department 10",
  "timestamp": 1706000000.0
}

// Tool End
{
  "type": "tool_end",
  "tool_id": "uuid-123",
  "tool_name": "vanna_generate_sql",
  "output_summary": "SELECT * FROM employees WHERE dept_id = 10",
  "duration_ms": 2300,
  "success": true,
  "timestamp": 1706000000.0
}

// Thinking
{
  "type": "thinking",
  "total_thinking_ms": 135000,
  "formatted": "✻ Cogitated for 2m 15s",
  "is_active": false,
  "timestamp": 1706000000.0
}

// Error
{
  "type": "error",
  "message": "Connection timeout",
  "timestamp": 1706000000.0
}
```

## Styling

All components support Tailwind dark mode and use these colors:

| State | Color |
|-------|-------|
| Success | Green (#10B981) |
| Error | Red (#EF4444) |
| Active/Pending | Yellow (#F59E0B) |
| Thinking | Purple (#9333EA) |
| Timestamps | Gray (#6B7280) |

## Example: Complete Integration

```svelte
<script lang="ts">
  import { onMount, onDestroy } from 'svelte';
  import { ProgressIndicator } from '$lib/components/chat/Messages/Progress';
  import { addProgressEvent, clearProgressEvents, completeAllActiveTools } from '$lib/stores/progressEvents';
  import type { ProgressEvent } from '$lib/stores/progressEvents';

  export let message: Message;

  let isStreaming = false;
  let eventSource: EventSource | null = null;

  async function streamResponse() {
    isStreaming = true;
    clearProgressEvents(message.id);

    const url = `${LANGGRAPH_API_URL}/runs/stream`;
    eventSource = new EventSource(url);

    // Handle progress events
    eventSource.addEventListener('progress', (e) => {
      const data = JSON.parse(e.data);

      const progressEvent: ProgressEvent = {
        id: `${message.id}-${Date.now()}`,
        type: data.type,
        timestamp: data.timestamp || Date.now(),
        data: data
      };

      addProgressEvent(message.id, progressEvent);
    });

    // Handle content
    eventSource.addEventListener('content', (e) => {
      const data = JSON.parse(e.data);
      message.content += data.chunk;
    });

    // Handle completion
    eventSource.addEventListener('done', (e) => {
      isStreaming = false;
      completeAllActiveTools(message.id);
      eventSource?.close();
    });

    // Handle errors
    eventSource.onerror = (error) => {
      console.error('SSE error:', error);
      isStreaming = false;
      completeAllActiveTools(message.id);
      eventSource?.close();
    };
  }

  onMount(() => {
    if (message.isStreaming) {
      streamResponse();
    }
  });

  onDestroy(() => {
    eventSource?.close();
  });
</script>

<div class="message">
  <!-- Progress Display -->
  <ProgressIndicator
    messageId={message.id}
    isStreaming={isStreaming}
  />

  <!-- Message Content -->
  <div class="content">
    {message.content}
  </div>
</div>
```

## Testing

### Manual Test Events

```typescript
import { addProgressEvent } from '$lib/stores/progressEvents';

// Test tool execution
addProgressEvent('test-msg-1', {
  id: 'event-1',
  type: 'tool_start',
  timestamp: Date.now(),
  data: {
    tool_id: 'tool-1',
    tool_name: 'vanna_generate_sql',
    input_preview: 'Show all employees in department 10'
  }
});

setTimeout(() => {
  addProgressEvent('test-msg-1', {
    id: 'event-2',
    type: 'tool_end',
    timestamp: Date.now(),
    data: {
      tool_id: 'tool-1',
      tool_name: 'vanna_generate_sql',
      output_summary: 'SELECT * FROM employees WHERE dept_id = 10',
      duration_ms: 2300,
      success: true
    }
  });
}, 2000);

// Test thinking
addProgressEvent('test-msg-1', {
  id: 'event-3',
  type: 'thinking',
  timestamp: Date.now(),
  data: {
    total_thinking_ms: 135000,
    formatted: '✻ Cogitated for 2m 15s',
    is_active: false
  }
});
```

## SSE Stream Service (Phase 11D)

TypeScript service for connecting to LangGraph `/runs/stream/v2` endpoint.

**Location:** `$lib/services/SSEStreamService.ts`

**Key Exports:**
```typescript
// Create SSE service
import { createSSEStreamService, streamState, tokenBuffer, reactEvents } from '$lib/services/SSEStreamService';

// Create service instance
const sseService = createSSEStreamService(messageId, {
  langgraphUrl: 'https://localhost:8100',
  threadId: 'optional-uuid',
  enablePersistence: true,
  includeThinking: true,
  onEvent: (event) => console.log(event),
  onError: (error) => console.error(error),
  onComplete: (metrics) => console.log(metrics)
});

// Start streaming
await sseService.startStream({ query: 'User question' });

// Stop streaming
sseService.stop();
```

**Reactive Stores:**
- `streamState` - Current stream state (isConnected, isStreaming, threadId, pattern, eventCount, etc.)
- `tokenBuffer` - Array of received tokens for real-time display
- `reactEvents` - Array of ReAct events (thought/action/observation)

## Files Created

```
/u01/apps/n9/sources/webui-source/src/lib/
├── services/
│   └── SSEStreamService.ts         # Phase 11D SSE client
├── stores/
│   └── progressEvents.ts           # Core store with event management
└── components/chat/Messages/Progress/
    ├── index.ts                    # Barrel export
    ├── ProgressIndicator.svelte    # Main container (orchestrator)
    ├── ProgressPanel.svelte        # Phase 11D enhanced panel
    ├── ToolCallProgress.svelte     # Individual tool display
    ├── ThinkingIndicator.svelte    # Thinking time display
    ├── SSEProgressDemo.svelte      # Phase 11D integration demo
    └── README.md                   # This file
```

## Notes

- All components use monospace font for tool names
- Smooth transitions (200ms) for all state changes
- Auto-scroll to latest tool execution
- Dark mode fully supported
- TypeScript types for all props and state
- Reactive stores with Svelte 4 syntax
