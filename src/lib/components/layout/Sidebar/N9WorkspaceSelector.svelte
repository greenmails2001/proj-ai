<script lang="ts">
  /**
   * D12.10 — N9 Workspace Selector
   *
   * Renders above Sidebar.svelte's chat list. Shows workspaces the current user
   * is allowed to see (filtered by org-tree membership). User picks which
   * workspace to archive new sessions into.
   *
   * - Fetches: /api/langgraph/v1/kb/user-workspaces?username=...
   * - Persists selection in localStorage ('n9_active_workspace')
   * - Dispatches `workspace-changed` event so parent Chat can attach to meta
   */
  import { onMount } from 'svelte';

  export let username: string = '';

  interface Workspace {
    workspace_id: string;
    tier: string;
    dataset_id: string | null;
    dataset_name: string | null;
    has_mapping: boolean;
    is_default: boolean;
  }

  let workspaces: Workspace[] = [];
  let activeWorkspaceId: string = 'default';
  let loading = true;
  let error: string | null = null;
  let expanded = false;

  const TIER_ICONS: Record<string, string> = {
    corp: '🏢',
    company: '🏬',
    division: '🏛️',
    dept: '📂',
    project: '📐',
    default: '📁',
  };

  function tierLabel(ws: Workspace): string {
    const parts = ws.workspace_id.split(':');
    return parts.length > 1 ? parts[1] : ws.workspace_id;
  }

  async function loadWorkspaces() {
    if (!username) { loading = false; return; }
    loading = true; error = null;
    try {
      const res = await fetch(
        `/api/langgraph/v1/kb/user-workspaces?username=${encodeURIComponent(username)}`,
        { credentials: 'include' },
      );
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      workspaces = data.workspaces || [];
      // Restore last-selected from localStorage (if still in user's list)
      try {
        const saved = localStorage.getItem('n9_active_workspace');
        if (saved && workspaces.find(w => w.workspace_id === saved)) {
          activeWorkspaceId = saved;
        } else if (workspaces.length > 0) {
          // Default to first (most-specific) workspace
          activeWorkspaceId = workspaces[0].workspace_id;
        }
      } catch {/* localStorage may be unavailable */}
    } catch (e: any) {
      error = e?.message || 'failed to load workspaces';
    } finally { loading = false; }
  }

  function selectWorkspace(ws: Workspace) {
    activeWorkspaceId = ws.workspace_id;
    expanded = false;
    try { localStorage.setItem('n9_active_workspace', ws.workspace_id); } catch {/* noop */}
    // Dispatch so Chat.svelte / sidebar can pick up
    window.dispatchEvent(new CustomEvent('n9-workspace-changed', { detail: ws }));
  }

  $: activeWorkspace = workspaces.find(w => w.workspace_id === activeWorkspaceId);

  onMount(loadWorkspaces);
</script>

{#if username && (workspaces.length > 0 || loading)}
  <div class="n9-ws-selector" role="region" aria-label="Workspace chọn theo phân quyền org">
    <div class="n9-ws-label">Workspace</div>

    {#if loading}
      <div class="n9-ws-loading">Đang tải...</div>
    {:else if error}
      <div class="n9-ws-error" title={error}>⚠ {error}</div>
    {:else if activeWorkspace}
      <button
        class="n9-ws-current"
        on:click={() => (expanded = !expanded)}
        title={`Workspace: ${activeWorkspace.workspace_id} (${activeWorkspace.tier})`}
        aria-expanded={expanded}
      >
        <span class="n9-ws-icon">{TIER_ICONS[activeWorkspace.tier] || '📁'}</span>
        <span class="n9-ws-name">{tierLabel(activeWorkspace)}</span>
        {#if activeWorkspace.tier !== 'default'}
          <span class="n9-ws-tier">{activeWorkspace.tier}</span>
        {/if}
        <span class="n9-ws-chev">{expanded ? '▴' : '▾'}</span>
      </button>

      {#if expanded}
        <div class="n9-ws-list" role="listbox">
          {#each workspaces as ws}
            <button
              class="n9-ws-item"
              class:active={ws.workspace_id === activeWorkspaceId}
              on:click={() => selectWorkspace(ws)}
              role="option"
              aria-selected={ws.workspace_id === activeWorkspaceId}
            >
              <span class="n9-ws-icon">{TIER_ICONS[ws.tier] || '📁'}</span>
              <span class="n9-ws-name">{tierLabel(ws)}</span>
              <span class="n9-ws-tier-sm">{ws.tier}</span>
              {#if !ws.has_mapping}
                <span class="n9-ws-warn" title="Workspace chưa có RAGFlow dataset mapping">⚠</span>
              {/if}
            </button>
          {/each}
        </div>
      {/if}
    {/if}
  </div>
{/if}

<style>
  .n9-ws-selector {
    padding: 8px 12px;
    border-bottom: 1px solid var(--gray-100, rgba(0, 0, 0, 0.06));
    position: relative;
  }
  .n9-ws-label {
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--text-color-secondary, #6b7280);
    margin-bottom: 4px;
    opacity: 0.7;
  }
  .n9-ws-loading,
  .n9-ws-error {
    font-size: 11px;
    color: var(--text-color-secondary, #6b7280);
    padding: 4px 6px;
  }
  .n9-ws-error { color: var(--error-color, #dc2626); }

  .n9-ws-current {
    display: flex;
    align-items: center;
    gap: 6px;
    width: 100%;
    padding: 6px 8px;
    background: var(--background-secondary, #f3f4f6);
    border: 1px solid var(--border-color, #e5e7eb);
    border-radius: 6px;
    font-size: 12px;
    color: var(--text-color, #111827);
    cursor: pointer;
    text-align: left;
    transition: background 0.12s;
  }
  .n9-ws-current:hover { background: var(--background-tertiary, #e5e7eb); }

  .n9-ws-icon { font-size: 14px; flex-shrink: 0; }
  .n9-ws-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-weight: 500; }
  .n9-ws-tier {
    font-size: 9px;
    padding: 1px 5px;
    border-radius: 3px;
    background: var(--brand, #4f46e5);
    color: #fff;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    font-weight: 600;
  }
  .n9-ws-tier-sm {
    font-size: 9px;
    color: var(--text-color-tertiary, #9ca3af);
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  .n9-ws-chev { color: var(--text-color-tertiary, #9ca3af); font-size: 10px; margin-left: auto; }

  .n9-ws-list {
    position: absolute;
    top: 100%;
    left: 12px;
    right: 12px;
    margin-top: 2px;
    background: var(--background-primary, #ffffff);
    border: 1px solid var(--border-color, #e5e7eb);
    border-radius: 6px;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
    z-index: 50;
    max-height: 240px;
    overflow-y: auto;
  }
  .n9-ws-item {
    display: flex;
    align-items: center;
    gap: 6px;
    width: 100%;
    padding: 6px 10px;
    background: transparent;
    border: none;
    font-size: 12px;
    color: var(--text-color, #111827);
    cursor: pointer;
    text-align: left;
  }
  .n9-ws-item:hover { background: var(--gray-50, rgba(0, 0, 0, 0.04)); }
  .n9-ws-item.active {
    background: rgba(79, 70, 229, 0.08);
    color: var(--brand, #4f46e5);
    font-weight: 600;
  }
  .n9-ws-warn { color: var(--warning-color, #d97706); font-size: 11px; }
</style>
