<script lang="ts">
  /**
   * N9FrameC — right context panel for OpenWebUI.
   * Auto-switches active tab based on chat context type (from detect-context API).
   * Tabs: BPMN, Note, SQL, Wiki, OKR.
   * Collapses on Ctrl+\.
   * Lang pill: VN / EN toggle.
   * No agent picker — agents are in sidebar only.
   */
  import { onMount, onDestroy } from 'svelte';

  export let sessionId: string = '';
  export let messages: any[] = [];
  export let visible = true;

  type TabId = 'bpmn' | 'note' | 'sql' | 'wiki' | 'okr';
  interface ContextResult { type: TabId; confidence: number; ref_label: string | null; }

  let activeTab: TabId = 'wiki';
  let lang: 'VN' | 'EN' = 'VN';
  let context: ContextResult = { type: 'wiki', confidence: 0, ref_label: null };
  let noteWikis: { id: string; title: string; type?: string }[] = [];
  let bpmnStatus: { process_id: string; node_label: string; step: string } | null = null;
  // D2.8: mini diagram data
  let bpmnDiagram: {
    process_id: string;
    process_name: string;
    nodes: { id: string; label: string; type: string; state: 'done' | 'active' | 'pending' }[];
    active_node: { id: string; label: string; step: string } | null;
  } | null = null;
  let detectTimer: ReturnType<typeof setTimeout> | null = null;

  const TABS: { id: TabId; labelVN: string; labelEN: string }[] = [
    { id: 'bpmn', labelVN: 'BPMN', labelEN: 'Process' },
    { id: 'note', labelVN: 'Ghi chú', labelEN: 'Notes' },
    { id: 'sql',  labelVN: 'SQL', labelEN: 'Data' },
    { id: 'wiki', labelVN: 'Wiki', labelEN: 'Wiki' },
    { id: 'okr',  labelVN: 'OKR', labelEN: 'Goals' },
  ];

  function getLabel(tab: { labelVN: string; labelEN: string }): string {
    return lang === 'VN' ? tab.labelVN : tab.labelEN;
  }

  // Re-detect context after messages change (debounced 2s)
  $: if (messages.length > 0) {
    if (detectTimer) clearTimeout(detectTimer);
    detectTimer = setTimeout(detectContext, 2000);
  }

  async function detectContext() {
    if (!messages.length) return;
    try {
      const res = await fetch('/api/langgraph/v1/chat/detect-context', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({ messages: messages.slice(-5), session_id: sessionId }),
      });
      if (!res.ok) return;
      const data: ContextResult = await res.json();
      context = data;
      if (data.confidence >= 0.6) {
        activeTab = data.type as TabId;
        if (data.type === 'note') loadNoteWikis();
        if (data.type === 'bpmn' && data.ref_label) loadBpmnDiagram(data.ref_label);
      }
    } catch {
      // silent fail — context detect is best-effort
    }
  }

  async function loadNoteWikis() {
    try {
      const res = await fetch(`/api/langgraph/v1/note/wikis?conversation_id=${sessionId}`, { credentials: 'include' });
      if (res.ok) noteWikis = await res.json();
    } catch {
      noteWikis = [];
    }
  }

  // D2.8: fetch BPMN process + active node for mini-diagram
  async function loadBpmnDiagram(processId: string) {
    try {
      const res = await fetch(
        `/api/langgraph/v1/bpmn/current-node?process_id=${encodeURIComponent(processId)}`,
        { credentials: 'include' }
      );
      if (res.ok) {
        bpmnDiagram = await res.json();
        if (bpmnDiagram?.active_node) {
          bpmnStatus = {
            process_id: bpmnDiagram.process_id,
            node_label: bpmnDiagram.active_node.label,
            step: bpmnDiagram.active_node.step,
          };
        }
      }
    } catch {
      bpmnDiagram = null;
    }
  }

  function openNote(noteId: string) {
    const noteUrl = (window as any)?.N9_CONFIG?.NOTE_URL || '/';
    window.open(`${noteUrl}/note/${noteId}`, '_blank');
  }

  function openBPMN() {
    const bpmnUrl = (window as any)?.N9_CONFIG?.BPMN_URL || '/';
    window.open(`${bpmnUrl}/monitor`, '_blank');
  }

  function handleKeydown(e: KeyboardEvent) {
    if (e.key === '\\' && e.ctrlKey) { visible = !visible; }
  }

  onMount(() => { document.addEventListener('keydown', handleKeydown); });
  onDestroy(() => {
    document.removeEventListener('keydown', handleKeydown);
    if (detectTimer) clearTimeout(detectTimer);
  });
</script>

{#if visible}
  <aside class="n9-frame-c" aria-label="Context / Ngữ cảnh">
    <!-- Header -->
    <div class="n9-fc-header">
      <span class="n9-fc-title">
        {lang === 'VN' ? 'Ngữ cảnh' : 'Context'}
      </span>
      <div class="n9-lang-pill" role="group" aria-label="Chọn ngôn ngữ">
        <button
          class="n9-lang-btn"
          class:active={lang === 'VN'}
          on:click={() => (lang = 'VN')}
          aria-pressed={lang === 'VN'}
        >VN</button>
        <button
          class="n9-lang-btn"
          class:active={lang === 'EN'}
          on:click={() => (lang = 'EN')}
          aria-pressed={lang === 'EN'}
        >EN</button>
      </div>
      <button class="n9-fc-close" on:click={() => (visible = false)} title="Ctrl+\\ để ẩn/hiện" aria-label="Đóng">✕</button>
    </div>

    <!-- Tabs -->
    <div class="n9-fc-tabs" role="tablist">
      {#each TABS as tab}
        <button
          class="n9-fc-tab"
          class:active={activeTab === tab.id}
          class:has-context={context.type === tab.id && context.confidence >= 0.6}
          on:click={() => {
            activeTab = tab.id;
            if (tab.id === 'note' && noteWikis.length === 0 && sessionId) loadNoteWikis();
            // D2.8: when user clicks BPMN manually and no context yet, load demo process
            if (tab.id === 'bpmn' && !bpmnDiagram) loadBpmnDiagram(context.ref_label || 'cost.ipc');
          }}
          role="tab"
          aria-selected={activeTab === tab.id}
          aria-label={getLabel(tab)}
        >
          {getLabel(tab)}
          {#if context.type === tab.id && context.confidence >= 0.6}
            <span class="n9-fc-dot" aria-label="có nội dung" />
          {/if}
        </button>
      {/each}
    </div>

    <!-- Body -->
    <div class="n9-fc-body" role="tabpanel">
      {#if activeTab === 'bpmn'}
        <div class="n9-fc-section">
          {#if bpmnDiagram && bpmnDiagram.nodes.length > 0}
            <div class="n9-fc-label">
              {bpmnDiagram.process_name}
            </div>
            <!-- D2.8: mini BPMN diagram (SVG inline) -->
            <div class="n9-fc-mini-bpmn">
              <svg
                viewBox="0 0 {bpmnDiagram.nodes.length * 56 + 8} 40"
                role="img"
                aria-label="Mini BPMN diagram"
              >
                {#each bpmnDiagram.nodes as n, i}
                  {@const cx = 24 + i * 56}
                  {@const isActive = n.state === 'active'}
                  {@const isDone = n.state === 'done'}
                  <!-- connecting line -->
                  {#if i > 0}
                    <line
                      x1={cx - 56 + 18}
                      y1="20"
                      x2={cx - 18}
                      y2="20"
                      stroke={isDone || isActive ? 'var(--brand, #4F46E5)' : 'var(--border-color, #cbd5e1)'}
                      stroke-width="1.5"
                      stroke-dasharray={n.state === 'pending' ? '3 3' : ''}
                    />
                  {/if}
                  <!-- node shape -->
                  {#if n.type === 'start' || n.type === 'end'}
                    <circle
                      cx={cx}
                      cy="20"
                      r="12"
                      fill={isActive ? 'var(--s-warning, #D97706)' : isDone ? 'var(--brand, #4F46E5)' : 'var(--bg-surface, #fff)'}
                      stroke={isActive ? 'var(--s-warning, #D97706)' : 'var(--border-color, #94a3b8)'}
                      stroke-width="1.5"
                    />
                  {:else}
                    <rect
                      x={cx - 14}
                      y="8"
                      width="28"
                      height="24"
                      rx="3"
                      fill={isActive ? 'var(--s-warning, #D97706)' : isDone ? 'var(--brand, #4F46E5)' : 'var(--bg-surface, #fff)'}
                      stroke={isActive ? 'var(--s-warning, #D97706)' : 'var(--border-color, #94a3b8)'}
                      stroke-width="1.5"
                    />
                  {/if}
                  {#if isActive}
                    <!-- pulse ring -->
                    <circle
                      cx={cx}
                      cy="20"
                      r="14"
                      fill="none"
                      stroke="var(--s-warning, #D97706)"
                      stroke-width="1"
                      opacity="0.5"
                    >
                      <animate attributeName="r" values="14;18;14" dur="1.6s" repeatCount="indefinite" />
                      <animate attributeName="opacity" values="0.6;0;0.6" dur="1.6s" repeatCount="indefinite" />
                    </circle>
                  {/if}
                {/each}
              </svg>
              <!-- node labels under SVG -->
              <div class="n9-fc-node-labels">
                {#each bpmnDiagram.nodes as n}
                  <span class="n9-fc-node-label" class:active={n.state === 'active'} title={n.label}>
                    {n.label.length > 8 ? n.label.slice(0, 7) + '…' : n.label}
                  </span>
                {/each}
              </div>
            </div>
            {#if bpmnDiagram.active_node}
              <div class="n9-fc-bpmn-info">
                <div class="n9-fc-label">{lang === 'VN' ? 'Đang chạy' : 'Running'}</div>
                <div class="n9-fc-value">{bpmnDiagram.active_node.label}</div>
                <div class="n9-fc-sub">{lang === 'VN' ? 'Bước' : 'Step'} {bpmnDiagram.active_node.step}</div>
              </div>
            {/if}
          {:else}
            <div class="n9-fc-hint">
              {lang === 'VN'
                ? 'Chat về quy trình BPMN để xem trạng thái node.'
                : 'Chat about a BPMN process to see node status.'}
            </div>
          {/if}
          <button class="n9-fc-link" on:click={openBPMN} aria-label="Mở BPMN Studio">
            {lang === 'VN' ? 'Xem đầy đủ →' : 'View full →'}
          </button>
        </div>

      {:else if activeTab === 'note'}
        <div class="n9-fc-section">
          {#if noteWikis.length > 0}
            <div class="n9-fc-label">
              {lang === 'VN' ? 'Wiki liên quan' : 'Related wikis'}
            </div>
            {#each noteWikis.slice(0, 6) as wiki}
              <button class="n9-fc-note-item" on:click={() => openNote(wiki.id)}>
                <span>📄</span>
                <span class="n9-fc-note-title">{wiki.title}</span>
              </button>
            {/each}
          {:else}
            <div class="n9-fc-hint">
              {lang === 'VN'
                ? 'Chưa có wiki liên quan. Lưu chat vào Note để tạo.'
                : 'No related wiki yet. Save chat to Note to create.'}
            </div>
          {/if}
        </div>

      {:else if activeTab === 'sql'}
        <div class="n9-fc-section">
          <div class="n9-fc-hint">
            {lang === 'VN'
              ? 'Kết quả SQL và preview dữ liệu sẽ hiển thị ở đây.'
              : 'SQL results and data preview will appear here.'}
          </div>
        </div>

      {:else if activeTab === 'wiki'}
        <div class="n9-fc-section">
          {#if context.ref_label}
            <div class="n9-fc-label">{lang === 'VN' ? 'Chủ đề' : 'Topic'}</div>
            <div class="n9-fc-value">{context.ref_label}</div>
          {:else}
            <div class="n9-fc-hint">
              {lang === 'VN'
                ? 'Wiki của conversation sẽ được lưu tự động khi kết thúc phiên.'
                : 'Conversation wiki will be auto-saved when session ends.'}
            </div>
          {/if}
        </div>

      {:else if activeTab === 'okr'}
        <div class="n9-fc-section">
          <div class="n9-fc-hint">
            {lang === 'VN'
              ? 'OKR liên quan sẽ hiển thị ở đây.'
              : 'Related OKRs will appear here.'}
          </div>
        </div>
      {/if}
    </div>
  </aside>
{/if}

<style>
  .n9-frame-c {
    width: 280px;
    min-width: 220px;
    max-width: 380px;
    height: 100%;
    display: flex;
    flex-direction: column;
    background: var(--background-primary, #f8fafc);
    border-left: 1px solid var(--border-color, #e2e8f0);
    background-image: radial-gradient(circle at 1px 1px, var(--border-color, #e2e8f0) 0.7px, transparent 1px);
    background-size: 14px 14px;
    overflow: hidden;
  }
  .n9-fc-header {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 10px 12px;
    border-bottom: 1px solid var(--border-color, #e2e8f0);
    background: var(--background-primary, #f8fafc);
    flex-shrink: 0;
  }
  .n9-fc-title {
    font-size: 12px;
    font-weight: 600;
    color: var(--text-color-secondary, #475569);
    flex: 1;
  }
  .n9-lang-pill {
    display: inline-flex;
    border: 1px solid var(--border-color, #e2e8f0);
    border-radius: 999px;
    overflow: hidden;
    background: var(--background-secondary, #fff);
  }
  .n9-lang-btn {
    padding: 2px 8px;
    font-size: 10px;
    font-weight: 500;
    border: none;
    background: transparent;
    cursor: pointer;
    color: var(--text-color-secondary, #888);
  }
  .n9-lang-btn.active {
    background: var(--color-blue-500, #3b82f6);
    color: #fff;
  }
  .n9-fc-close {
    background: transparent;
    border: none;
    cursor: pointer;
    color: var(--text-color-secondary, #888);
    font-size: 12px;
    padding: 2px 4px;
  }
  .n9-fc-tabs {
    display: flex;
    gap: 2px;
    padding: 6px 8px;
    border-bottom: 1px solid var(--border-color, #e2e8f0);
    overflow-x: auto;
    flex-shrink: 0;
    background: var(--background-primary, #f8fafc);
  }
  .n9-fc-tab {
    padding: 4px 10px;
    font-size: 11px;
    border: none;
    background: transparent;
    color: var(--text-color-secondary, #888);
    cursor: pointer;
    border-radius: 5px;
    white-space: nowrap;
    display: flex;
    align-items: center;
    gap: 4px;
    position: relative;
  }
  .n9-fc-tab:hover { background: var(--gray-50, rgba(0,0,0,0.05)); color: var(--text-color, #000); }
  .n9-fc-tab.active {
    background: rgba(59,130,246,0.1);
    color: var(--color-blue-600, #2563eb);
    font-weight: 600;
  }
  .n9-fc-dot {
    width: 5px;
    height: 5px;
    border-radius: 50%;
    background: var(--color-blue-500, #3b82f6);
    flex-shrink: 0;
  }
  .n9-fc-body {
    flex: 1;
    overflow-y: auto;
    padding: 10px;
  }
  .n9-fc-section {
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .n9-fc-label {
    font-size: 10px;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--text-color-secondary, #888);
    opacity: 0.7;
  }
  .n9-fc-value {
    font-size: 13px;
    font-weight: 500;
    color: var(--text-color, #1d1d1f);
    line-height: 1.4;
  }
  .n9-fc-sub {
    font-size: 11px;
    color: var(--text-color-secondary, #888);
  }
  .n9-fc-hint {
    font-size: 12px;
    color: var(--text-color-secondary, #888);
    opacity: 0.7;
    line-height: 1.5;
    padding: 8px;
    border: 1px dashed var(--border-color, #e2e8f0);
    border-radius: 6px;
    text-align: center;
  }
  .n9-fc-link {
    padding: 6px 10px;
    font-size: 12px;
    background: transparent;
    border: 1px solid var(--border-color, #e2e8f0);
    border-radius: 6px;
    cursor: pointer;
    color: var(--color-blue-600, #2563eb);
    text-align: left;
  }
  .n9-fc-link:hover { background: rgba(59,130,246,0.06); }
  .n9-fc-bpmn-info {
    padding: 8px;
    background: rgba(59,130,246,0.05);
    border: 1px solid rgba(59,130,246,0.15);
    border-radius: 6px;
  }
  .n9-fc-note-item {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 5px 8px;
    background: transparent;
    border: none;
    cursor: pointer;
    border-radius: 5px;
    font-size: 12px;
    color: var(--text-color, #1d1d1f);
    text-align: left;
    width: 100%;
  }
  .n9-fc-note-item:hover { background: var(--gray-50, rgba(0,0,0,0.04)); }
  .n9-fc-note-title { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  /* D2.8: Mini BPMN diagram */
  .n9-fc-mini-bpmn {
    background: var(--background-secondary, #fff);
    border: 1px solid var(--border-color, #e2e8f0);
    border-radius: 6px;
    padding: 8px;
    background-image: radial-gradient(circle at 1px 1px, var(--border-color, #e2e8f0) 0.5px, transparent 1px);
    background-size: 8px 8px;
  }
  .n9-fc-mini-bpmn svg {
    width: 100%;
    height: auto;
    display: block;
  }
  .n9-fc-node-labels {
    display: flex;
    justify-content: space-around;
    margin-top: 4px;
    gap: 2px;
  }
  .n9-fc-node-label {
    font-size: 9px;
    color: var(--text-color-secondary, #888);
    text-align: center;
    flex: 1;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .n9-fc-node-label.active {
    color: var(--s-warning, #D97706);
    font-weight: 600;
  }
</style>
