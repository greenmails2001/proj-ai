<script lang="ts">
  /**
   * N9ContextMenu — right-click context menu for chat text selection + session items.
   * Mounted at Chat.svelte level. Shows on contextmenu event.
   * Actions: Lưu vào Note, Chat với Agent, Mở Diagram.
   * Env URLs: from window.N9_CONFIG (injected via server or env).
   */
  import { createEventDispatcher, onMount, onDestroy } from 'svelte';

  const dispatch = createEventDispatcher();

  export let x = 0;
  export let y = 0;
  export let visible = false;
  export let selectedText = '';
  export let sessionId: string | null = null;
  export let mode: 'text' | 'session' = 'text';

  function close() { visible = false; dispatch('close'); }

  function getNoteUrl(): string {
    return (window as any)?.N9_CONFIG?.NOTE_URL || '/';
  }
  function getDiagramUrl(): string {
    return (window as any)?.N9_CONFIG?.DIAGRAM_URL || '/';
  }

  function handleSaveToNote() {
    close();
    dispatch('save-to-note', { text: selectedText, sessionId });
  }

  function handleChatWithAgent() {
    close();
    dispatch('chat-with-agent', { text: selectedText });
  }

  function handleOpenDiagram() {
    close();
    const diagUrl = getDiagramUrl();
    const enc = encodeURIComponent(selectedText.slice(0, 500));
    window.open(`${diagUrl}/canvas?text=${enc}`, '_blank');
  }

  function getBpmnUrl(): string {
    return (window as any)?.N9_CONFIG?.BPMN_URL || '/';
  }

  function handleRunBpmn() {
    close();
    dispatch('run-bpmn', { text: selectedText, sessionId });
  }

  function handleSaveSession(format: 'pdf' | 'md' = 'md') {
    close();
    dispatch('save-session', { sessionId, format });
  }

  function handleClickOutside(e: MouseEvent) {
    if (visible) close();
  }

  function handleEscape(e: KeyboardEvent) {
    if (e.key === 'Escape') close();
  }

  onMount(() => {
    document.addEventListener('click', handleClickOutside, true);
    document.addEventListener('keydown', handleEscape);
  });
  onDestroy(() => {
    document.removeEventListener('click', handleClickOutside, true);
    document.removeEventListener('keydown', handleEscape);
  });
</script>

{#if visible}
  <div
    class="n9-ctx-menu"
    style="left: {x}px; top: {y}px;"
    role="menu"
    aria-label="Menu ngữ cảnh"
    on:click|stopPropagation
    on:keydown|stopPropagation
  >
    {#if mode === 'session'}
      <button class="n9-ctx-item" on:click={handleSaveSession} role="menuitem">
        <span class="n9-ctx-icon">📝</span>
        <span>Lưu session vào Note</span>
      </button>
      <div class="n9-ctx-sep"></div>
    {/if}

    {#if selectedText}
      <button class="n9-ctx-item" on:click={handleSaveToNote} role="menuitem">
        <span class="n9-ctx-icon">📝</span>
        <span>Lưu vào Note →</span>
      </button>
      <button class="n9-ctx-item" on:click={handleChatWithAgent} role="menuitem">
        <span class="n9-ctx-icon">💬</span>
        <span>Chat với Agent →</span>
      </button>
      <button class="n9-ctx-item" on:click={handleOpenDiagram} role="menuitem">
        <span class="n9-ctx-icon">📊</span>
        <span>Mở trong Diagram →</span>
      </button>
      <button class="n9-ctx-item" on:click={handleRunBpmn} role="menuitem">
        <span class="n9-ctx-icon">🔀</span>
        <span>Chạy BPMN workflow →</span>
      </button>
    {/if}

    <div class="n9-ctx-sep"></div>
    <button class="n9-ctx-item" on:click={() => { navigator.clipboard?.writeText(selectedText); close(); }} role="menuitem">
      <span class="n9-ctx-icon">✂️</span>
      <span>Copy</span>
    </button>
    <button class="n9-ctx-item" on:click={() => handleSaveSession('md')} role="menuitem">
      <span class="n9-ctx-icon">💾</span>
      <span>Lưu session (MD)</span>
    </button>
    <button class="n9-ctx-item" on:click={() => handleSaveSession('pdf')} role="menuitem">
      <span class="n9-ctx-icon">📄</span>
      <span>Lưu session (PDF)</span>
    </button>
  </div>
{/if}

<style>
  .n9-ctx-menu {
    position: fixed;
    z-index: 9999;
    min-width: 200px;
    background: var(--dropdown-menu-bg, #fff);
    border: 1px solid var(--border-color, #e2e8f0);
    border-radius: 8px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.12);
    padding: 4px 0;
    font-size: 13px;
    animation: n9-ctx-in 80ms ease;
  }
  @keyframes n9-ctx-in {
    from { opacity: 0; transform: translateY(-4px); }
    to { opacity: 1; transform: translateY(0); }
  }
  .n9-ctx-item {
    display: flex;
    align-items: center;
    gap: 8px;
    width: 100%;
    padding: 7px 14px;
    background: transparent;
    border: none;
    color: var(--text-color, #1d1d1f);
    cursor: pointer;
    font-size: 13px;
    text-align: left;
  }
  .n9-ctx-item:hover { background: var(--gray-50, rgba(0,0,0,0.04)); }
  .n9-ctx-icon { font-size: 14px; width: 18px; flex-shrink: 0; }
  .n9-ctx-sep { height: 1px; background: var(--border-color, #e2e8f0); margin: 3px 0; }
</style>
