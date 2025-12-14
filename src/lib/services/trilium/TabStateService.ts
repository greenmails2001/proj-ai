/**
 * TabState Service for Trilium Notes
 *
 * Persists open tabs state to PostgreSQL database so users can
 * resume their session with the same tabs open across devices.
 *
 * Features:
 * - Auto-save tabs on change (debounced)
 * - Restore tabs on page load from database
 * - Track active tab
 * - Cross-device sync via database
 */

import { writable, get } from 'svelte/store';
import { getUserState, updateUserState, type OpenTab, type UserState } from '$lib/apis/trilium';
import type { Tab } from '$lib/components/trilium/TabBar.svelte';

// Save debounce interval
const SAVE_DEBOUNCE_MS = 1000;

class TabStateService {
	private saveTimeout: ReturnType<typeof setTimeout> | null = null;
	private isSaving = false;

	// Stores for reactive UI updates
	public tabs = writable<Tab[]>([]);
	public activeTabId = writable<string | null>(null);
	public isRestoring = writable(false);
	public lastSyncTime = writable<number | null>(null);

	/**
	 * Initialize the service - restore tabs from database
	 */
	async init(): Promise<void> {
		await this.restore();
	}

	/**
	 * Convert Tab to OpenTab (API format)
	 */
	private tabToOpenTab(tab: Tab): OpenTab {
		return {
			id: tab.id,
			pageId: tab.pageId,
			notebookId: tab.notebookId,
			sectionId: tab.sectionId,
			title: tab.title,
			icon: tab.icon
		};
	}

	/**
	 * Convert OpenTab to Tab (internal format)
	 */
	private openTabToTab(openTab: OpenTab): Tab {
		return {
			id: openTab.id,
			pageId: openTab.pageId,
			notebookId: openTab.notebookId,
			sectionId: openTab.sectionId,
			title: openTab.title,
			icon: openTab.icon
		};
	}

	/**
	 * Save current tab state to database (debounced)
	 */
	private scheduleSave(): void {
		if (this.saveTimeout) {
			clearTimeout(this.saveTimeout);
		}

		this.saveTimeout = setTimeout(() => {
			this.saveNow();
		}, SAVE_DEBOUNCE_MS);
	}

	/**
	 * Save immediately to database
	 */
	async saveNow(): Promise<void> {
		if (this.isSaving) return;

		const token = localStorage.token;
		if (!token) return;

		this.isSaving = true;

		try {
			const currentTabs = get(this.tabs);
			const currentActiveId = get(this.activeTabId);

			await updateUserState(token, {
				open_tabs: currentTabs.map(this.tabToOpenTab),
				active_tab_id: currentActiveId
			});

			this.lastSyncTime.set(Date.now());
		} catch (error) {
			console.error('Failed to save tab state:', error);
		} finally {
			this.isSaving = false;
		}
	}

	/**
	 * Restore tab state from database
	 */
	async restore(): Promise<void> {
		const token = localStorage.token;
		if (!token) return;

		this.isRestoring.set(true);

		try {
			const state = await getUserState(token);

			if (state && state.open_tabs) {
				const tabs = state.open_tabs.map(this.openTabToTab);
				this.tabs.set(tabs);
				this.activeTabId.set(state.active_tab_id);
				this.lastSyncTime.set(state.updated_at * 1000);
			}
		} catch (error) {
			console.error('Failed to restore tab state:', error);
		} finally {
			this.isRestoring.set(false);
		}
	}

	/**
	 * Add a new tab (or activate existing tab with same pageId)
	 * IMPORTANT: Only one tab per pageId is allowed to prevent duplicates
	 */
	addTab(tab: Tab): Tab {
		const currentTabs = get(this.tabs);

		// Check if tab already exists by pageId (NOT by id)
		const existingTab = currentTabs.find((t) => t.pageId === tab.pageId);

		if (existingTab) {
			// Update existing tab's metadata and make it active
			// Keep the original id to prevent duplicates
			const updatedTab = { ...existingTab, title: tab.title, icon: tab.icon };
			const updatedTabs = currentTabs.map((t) =>
				t.pageId === tab.pageId ? updatedTab : t
			);
			this.tabs.set(updatedTabs);
			this.activeTabId.set(existingTab.id);
			this.scheduleSave();
			return existingTab;
		} else {
			// Add new tab
			this.tabs.set([...currentTabs, tab]);
			this.activeTabId.set(tab.id);
			this.scheduleSave();
			return tab;
		}
	}

	/**
	 * Update an existing tab
	 */
	updateTab(tabId: string, updates: Partial<Tab>): void {
		const currentTabs = get(this.tabs);
		const index = currentTabs.findIndex((t) => t.id === tabId);

		if (index >= 0) {
			currentTabs[index] = { ...currentTabs[index], ...updates };
			this.tabs.set([...currentTabs]);
			this.scheduleSave();
		}
	}

	/**
	 * Remove a tab
	 */
	removeTab(tabId: string): Tab | null {
		const currentTabs = get(this.tabs);
		const currentActiveId = get(this.activeTabId);
		const index = currentTabs.findIndex((t) => t.id === tabId);

		if (index < 0) return null;

		const removedTab = currentTabs[index];
		const newTabs = currentTabs.filter((t) => t.id !== tabId);
		this.tabs.set(newTabs);

		// If we removed the active tab, switch to another
		if (currentActiveId === tabId && newTabs.length > 0) {
			// Prefer the tab before, or the first tab
			const newActiveIndex = Math.min(index, newTabs.length - 1);
			this.activeTabId.set(newTabs[newActiveIndex].id);
		} else if (newTabs.length === 0) {
			this.activeTabId.set(null);
		}

		this.scheduleSave();
		return removedTab;
	}

	/**
	 * Set active tab
	 */
	setActiveTab(tabId: string): void {
		this.activeTabId.set(tabId);
		this.scheduleSave();
	}

	/**
	 * Reorder tabs
	 */
	reorderTabs(newTabs: Tab[]): void {
		this.tabs.set(newTabs);
		this.scheduleSave();
	}

	/**
	 * Get tab by page ID
	 */
	getTabByPageId(pageId: string): Tab | undefined {
		return get(this.tabs).find((t) => t.pageId === pageId);
	}

	/**
	 * Get active tab
	 */
	getActiveTab(): Tab | undefined {
		const activeId = get(this.activeTabId);
		if (!activeId) return undefined;
		return get(this.tabs).find((t) => t.id === activeId);
	}

	/**
	 * Clear all tabs
	 */
	clearAll(): void {
		this.tabs.set([]);
		this.activeTabId.set(null);
		this.scheduleSave();
	}

	/**
	 * Close all tabs except one
	 */
	closeOthers(keepTabId: string): void {
		const currentTabs = get(this.tabs);
		const keepTab = currentTabs.find((t) => t.id === keepTabId);

		if (keepTab) {
			this.tabs.set([keepTab]);
			this.activeTabId.set(keepTabId);
			this.scheduleSave();
		}
	}

	/**
	 * Close tabs to the right
	 */
	closeToRight(tabId: string): void {
		const currentTabs = get(this.tabs);
		const index = currentTabs.findIndex((t) => t.id === tabId);

		if (index >= 0) {
			const newTabs = currentTabs.slice(0, index + 1);
			this.tabs.set(newTabs);

			// If active tab was removed, set to the rightmost remaining tab
			const currentActiveId = get(this.activeTabId);
			if (!newTabs.find((t) => t.id === currentActiveId)) {
				this.activeTabId.set(newTabs[newTabs.length - 1]?.id || null);
			}

			this.scheduleSave();
		}
	}

	/**
	 * Get tab count
	 */
	getTabCount(): number {
		return get(this.tabs).length;
	}

	/**
	 * Force sync with database
	 */
	async sync(): Promise<void> {
		await this.saveNow();
	}
}

// Singleton instance
export const tabStateService = new TabStateService();

// Export stores for easy access
export const openTabs = tabStateService.tabs;
export const activeTabStore = tabStateService.activeTabId;
export const isRestoringTabs = tabStateService.isRestoring;
export const lastTabSyncTime = tabStateService.lastSyncTime;
