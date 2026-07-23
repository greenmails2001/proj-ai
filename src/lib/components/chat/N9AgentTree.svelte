<script lang="ts">
  /**
   * N9AgentTree — collapsible agent tree in chat sidebar.
   * Fetches from /api/v1/agents/catalog (langgraph-oss via nginx).
   * Dispatch 'select-agent' event with {agentId, agentName} when user picks.
   */
  import { onMount, createEventDispatcher } from 'svelte';

  const dispatch = createEventDispatcher();

  interface Agent { id: string; name: string; model: string; }
  interface DomainGroup { domain: string; agents: Agent[]; }

  let groups: DomainGroup[] = [];
  let loading = true;
  let error = '';
  let expanded: Set<string> = new Set();
  let selectedId: string | null = null;

  const CATALOG_URL = '/api/v1/agents/catalog';

  onMount(async () => {
    try {
      const res = await fetch(CATALOG_URL, { credentials: 'include' });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      groups = await res.json();
      // Expand first 2 domains by default
      groups.slice(0, 2).forEach(g => expanded.add(g.domain));
      expanded = new Set(expanded);
    } catch (e) {
      error = 'Không tải được danh sách agent';
    } finally {
      loading = false;
    }
  });

  function toggleDomain(domain: string) {
    if (expanded.has(domain)) expanded.delete(domain);
    else expanded.add(domain);
    expanded = new Set(expanded);
  }

  function selectAgent(agent: Agent) {
    selectedId = agent.id;
    dispatch('select-agent', { agentId: agent.id, agentName: agent.name });
  }
</script>

<div class="n9-agent-tree" role="navigation" aria-label="Danh sách agent">
  {#if loading}
    <div class="n9-tree-loading">Đang tải agents…</div>
  {:else if error}
    <div class="n9-tree-error">{error}</div>
  {:else}
    <div class="n9-tree-header">
      <span class="n9-tree-title">Agents</span>
    </div>
    {#each groups as group}
      <div class="n9-tree-domain">
        <button
          class="n9-tree-domain-btn"
          on:click={() => toggleDomain(group.domain)}
          aria-expanded={expanded.has(group.domain)}
        >
          <span class="n9-tree-chev" class:open={expanded.has(group.domain)}>▶</span>
          <span class="n9-tree-domain-name">{group.domain}</span>
          <span class="n9-tree-count">{group.agents.length}</span>
        </button>

        {#if expanded.has(group.domain)}
          <div class="n9-tree-agents">
            {#each group.agents as agent}
              <button
                class="n9-tree-agent"
                class:selected={selectedId === agent.id}
                on:click={() => selectAgent(agent)}
                title={agent.model}
              >
                <span class="n9-tree-dot" />
                <span class="n9-tree-agent-name">{agent.name}</span>
              </button>
            {/each}
          </div>
        {/if}
      </div>
    {/each}
  {/if}
</div>

<style>
  .n9-agent-tree {
    font-size: 12px;
    color: var(--text-color-secondary, #888);
    padding: 4px 0;
    max-height: 60vh;
    overflow-y: auto;
  }
  .n9-tree-loading, .n9-tree-error {
    padding: 8px 12px;
    font-size: 11px;
    opacity: 0.6;
  }
  .n9-tree-header {
    padding: 6px 12px 2px;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .n9-tree-title {
    font-size: 10px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    opacity: 0.5;
  }
  .n9-tree-domain-btn {
    display: flex;
    align-items: center;
    gap: 6px;
    width: 100%;
    padding: 5px 12px;
    background: transparent;
    border: none;
    color: inherit;
    cursor: pointer;
    font-size: 12px;
    font-weight: 600;
    text-align: left;
  }
  .n9-tree-domain-btn:hover { background: var(--gray-50, rgba(128,128,128,0.1)); border-radius: 6px; }
  .n9-tree-chev {
    font-size: 9px;
    opacity: 0.5;
    transition: transform 120ms ease;
    display: inline-block;
  }
  .n9-tree-chev.open { transform: rotate(90deg); }
  .n9-tree-domain-name { flex: 1; }
  .n9-tree-count {
    font-size: 10px;
    opacity: 0.4;
    font-weight: 400;
  }
  .n9-tree-agents { padding-left: 20px; }
  .n9-tree-agent {
    display: flex;
    align-items: center;
    gap: 6px;
    width: 100%;
    padding: 4px 12px;
    background: transparent;
    border: none;
    color: inherit;
    cursor: pointer;
    font-size: 12px;
    text-align: left;
    border-radius: 5px;
  }
  .n9-tree-agent:hover { background: var(--gray-50, rgba(128,128,128,0.1)); }
  .n9-tree-agent.selected {
    color: var(--color-blue-500, #3b82f6);
    background: rgba(59,130,246,0.08);
  }
  .n9-tree-dot {
    width: 5px; height: 5px;
    border-radius: 50%;
    background: currentColor;
    opacity: 0.4;
    flex-shrink: 0;
  }
  .n9-tree-agent.selected .n9-tree-dot { opacity: 1; }
  .n9-tree-agent-name { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
</style>
