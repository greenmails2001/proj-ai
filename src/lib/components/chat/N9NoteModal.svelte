<script lang="ts">
  /**
   * N9NoteModal — "Lưu vào Note" modal.
   * Fetches spaces from /api/v1/note/spaces, creates note via /api/v1/note/create-from-chat.
   * Shows success toast on completion.
   */
  import { createEventDispatcher } from 'svelte';

  const dispatch = createEventDispatcher();

  export let visible = false;
  export let text = '';
  export let sessionId = '';

  let title = '';
  let selectedSpaceId = 'root';
  let spaces: { id: string; name: string }[] = [];
  let loading = false;
  let saving = false;
  let error = '';
  let success = false;

  $: if (visible && !spaces.length) { loadSpaces(); }
  $: if (visible && !title && text) { title = text.split('\n')[0].slice(0, 60) || 'Ghi chú từ chat'; }

  async function loadSpaces() {
    loading = true;
    try {
      const res = await fetch('/api/v1/note/spaces', { credentials: 'include' });
      if (res.ok) spaces = await res.json();
    } catch {
      spaces = [{ id: 'root', name: 'Team Wiki' }];
    } finally {
      loading = false;
    }
  }

  async function save() {
    if (!title.trim() || !text.trim()) return;
    saving = true;
    error = '';
    try {
      const res = await fetch('/api/v1/note/create-from-chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        credentials: 'include',
        body: JSON.stringify({
          conversation_id: sessionId,
          text,
          title: title.trim(),
          space_id: selectedSpaceId,
          tags: [],
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      success = true;
      dispatch('saved', data);
      setTimeout(() => { visible = false; success = false; }, 1500);
    } catch (e) {
      error = 'Không thể lưu ghi chú. Thử lại sau.';
    } finally {
      saving = false;
    }
  }

  function close() { visible = false; error = ''; dispatch('close'); }
</script>

{#if visible}
  <div class="n9-modal-overlay" on:click|self={close} on:keydown role="dialog" aria-modal="true" aria-label="Lưu vào Note">
    <div class="n9-modal">
      <div class="n9-modal-header">
        <span class="n9-modal-title">📝 Lưu vào Note</span>
        <button class="n9-modal-close" on:click={close} aria-label="Đóng">✕</button>
      </div>

      {#if success}
        <div class="n9-modal-success">✓ Đã lưu vào Note thành công!</div>
      {:else}
        <div class="n9-modal-body">
          <div class="n9-field">
            <label class="n9-label">Space</label>
            {#if loading}
              <div class="n9-loading-sm">Đang tải...</div>
            {:else}
              <select class="n9-select" bind:value={selectedSpaceId}>
                {#each spaces as sp}
                  <option value={sp.id}>{sp.name}</option>
                {/each}
              </select>
            {/if}
          </div>

          <div class="n9-field">
            <label class="n9-label" for="n9-note-title">Tên ghi chú</label>
            <input
              id="n9-note-title"
              class="n9-input"
              type="text"
              bind:value={title}
              placeholder="Nhập tên ghi chú..."
              maxlength="100"
            />
          </div>

          <div class="n9-field">
            <label class="n9-label">Nội dung</label>
            <div class="n9-preview">{text.slice(0, 200)}{text.length > 200 ? '…' : ''}</div>
          </div>

          {#if error}
            <div class="n9-error">{error}</div>
          {/if}
        </div>

        <div class="n9-modal-footer">
          <button class="n9-btn-ghost" on:click={close} disabled={saving}>Huỷ</button>
          <button class="n9-btn-primary" on:click={save} disabled={saving || !title.trim()}>
            {saving ? 'Đang lưu...' : 'Lưu vào Note →'}
          </button>
        </div>
      {/if}
    </div>
  </div>
{/if}

<style>
  .n9-modal-overlay {
    position: fixed; inset: 0; z-index: 9998;
    background: rgba(0,0,0,0.4);
    display: flex; align-items: center; justify-content: center;
    animation: n9-fade 120ms ease;
  }
  @keyframes n9-fade { from { opacity: 0; } to { opacity: 1; } }
  .n9-modal {
    background: var(--dropdown-menu-bg, #fff);
    border-radius: 12px;
    width: 400px; max-width: 90vw;
    box-shadow: 0 16px 48px rgba(0,0,0,0.16);
    overflow: hidden;
  }
  .n9-modal-header {
    display: flex; align-items: center; gap: 8px;
    padding: 14px 16px; border-bottom: 1px solid var(--border-color, #e2e8f0);
  }
  .n9-modal-title { font-weight: 600; font-size: 14px; flex: 1; }
  .n9-modal-close {
    background: transparent; border: none; cursor: pointer;
    color: var(--text-color-secondary, #888); font-size: 14px; padding: 4px;
  }
  .n9-modal-body { padding: 16px; display: flex; flex-direction: column; gap: 12px; }
  .n9-field { display: flex; flex-direction: column; gap: 5px; }
  .n9-label { font-size: 12px; font-weight: 500; color: var(--text-color-secondary, #555); }
  .n9-input, .n9-select {
    padding: 8px 10px; border-radius: 6px;
    border: 1px solid var(--border-color, #e2e8f0);
    background: var(--input-bg, #fff); color: var(--text-color, #000);
    font-size: 13px; width: 100%;
  }
  .n9-input:focus, .n9-select:focus { outline: 2px solid var(--color-blue-500, #3b82f6); outline-offset: 1px; }
  .n9-preview {
    padding: 8px 10px; border-radius: 6px;
    border: 1px solid var(--border-color, #e2e8f0);
    background: var(--gray-50, rgba(0,0,0,0.03));
    font-size: 12px; color: var(--text-color-secondary, #666);
    max-height: 80px; overflow: hidden;
    line-height: 1.5;
  }
  .n9-loading-sm { font-size: 12px; opacity: 0.5; }
  .n9-error { font-size: 12px; color: #dc2626; padding: 6px 10px; background: #fef2f2; border-radius: 6px; }
  .n9-modal-footer {
    display: flex; justify-content: flex-end; gap: 8px;
    padding: 12px 16px; border-top: 1px solid var(--border-color, #e2e8f0);
  }
  .n9-btn-ghost {
    padding: 7px 14px; border-radius: 6px; border: 1px solid var(--border-color, #e2e8f0);
    background: transparent; cursor: pointer; font-size: 13px; color: var(--text-color, #000);
  }
  .n9-btn-primary {
    padding: 7px 14px; border-radius: 6px; border: none;
    background: var(--color-blue-500, #3b82f6); color: #fff;
    cursor: pointer; font-size: 13px; font-weight: 500;
  }
  .n9-btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
  .n9-modal-success {
    padding: 24px 16px; text-align: center;
    font-size: 16px; color: #16a34a; font-weight: 500;
  }
</style>
