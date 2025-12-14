/**
 * PageCache Service for Trilium Notes
 *
 * Provides multi-layer caching for page content:
 * 1. Memory cache (instant access, limited size)
 * 2. IndexedDB cache (persistent, larger capacity)
 *
 * Features:
 * - LRU eviction policy
 * - TTL-based expiration
 * - Automatic preloading of adjacent pages
 * - Cache size management
 */

import { writable, get } from 'svelte/store';

// Types
export interface CachedPage {
	id: string;
	notebookId: string;
	sectionId: string;
	content: string;
	title: string;
	icon?: string;
	lastAccessed: number;
	lastModified: number;
	size: number; // bytes
	version: number;
}

export interface CacheStats {
	memoryCount: number;
	memorySize: number;
	dbCount: number;
	dbSize: number;
	hitRate: number;
	hits: number;
	misses: number;
}

export interface CacheConfig {
	maxMemoryItems: number;
	maxMemorySize: number; // bytes
	maxDbItems: number;
	maxDbSize: number; // bytes
	ttl: number; // milliseconds
	preloadAdjacent: boolean;
}

// Default configuration
const DEFAULT_CONFIG: CacheConfig = {
	maxMemoryItems: 20,
	maxMemorySize: 10 * 1024 * 1024, // 10MB
	maxDbItems: 100,
	maxDbSize: 100 * 1024 * 1024, // 100MB
	ttl: 24 * 60 * 60 * 1000, // 24 hours
	preloadAdjacent: true
};

// Database constants
const DB_NAME = 'trilium-page-cache';
const DB_VERSION = 1;
const STORE_NAME = 'pages';

class PageCacheService {
	private memoryCache: Map<string, CachedPage> = new Map();
	private db: IDBDatabase | null = null;
	private config: CacheConfig = DEFAULT_CONFIG;
	private stats = {
		hits: 0,
		misses: 0
	};

	// Stores for reactive UI updates
	public isLoading = writable(false);
	public loadingMessage = writable('');
	public loadingProgress = writable<number | null>(null);
	public cacheStats = writable<CacheStats>({
		memoryCount: 0,
		memorySize: 0,
		dbCount: 0,
		dbSize: 0,
		hitRate: 0,
		hits: 0,
		misses: 0
	});

	constructor() {
		this.initDB();
	}

	/**
	 * Initialize IndexedDB
	 */
	private async initDB(): Promise<void> {
		return new Promise((resolve, reject) => {
			const request = indexedDB.open(DB_NAME, DB_VERSION);

			request.onerror = () => {
				console.error('Failed to open cache database:', request.error);
				reject(request.error);
			};

			request.onsuccess = () => {
				this.db = request.result;
				this.updateStats();
				resolve();
			};

			request.onupgradeneeded = (event) => {
				const db = (event.target as IDBOpenDBRequest).result;

				// Create object store with indexes
				if (!db.objectStoreNames.contains(STORE_NAME)) {
					const store = db.createObjectStore(STORE_NAME, { keyPath: 'id' });
					store.createIndex('lastAccessed', 'lastAccessed', { unique: false });
					store.createIndex('notebookId', 'notebookId', { unique: false });
					store.createIndex('size', 'size', { unique: false });
				}
			};
		});
	}

	/**
	 * Generate cache key from page identifiers
	 */
	private getCacheKey(notebookId: string, sectionId: string, pageId: string): string {
		return `${notebookId}:${sectionId}:${pageId}`;
	}

	/**
	 * Get page from cache (memory first, then DB)
	 */
	async get(notebookId: string, sectionId: string, pageId: string): Promise<CachedPage | null> {
		const key = this.getCacheKey(notebookId, sectionId, pageId);

		// Check memory cache first
		const memoryItem = this.memoryCache.get(key);
		if (memoryItem) {
			// Check TTL
			if (Date.now() - memoryItem.lastAccessed < this.config.ttl) {
				// Update access time
				memoryItem.lastAccessed = Date.now();
				this.stats.hits++;
				this.updateStats();
				return memoryItem;
			} else {
				// Expired, remove from memory
				this.memoryCache.delete(key);
			}
		}

		// Check IndexedDB
		const dbItem = await this.getFromDB(key);
		if (dbItem) {
			// Check TTL
			if (Date.now() - dbItem.lastAccessed < this.config.ttl) {
				// Promote to memory cache
				dbItem.lastAccessed = Date.now();
				this.addToMemoryCache(key, dbItem);
				this.stats.hits++;
				this.updateStats();
				return dbItem;
			} else {
				// Expired, remove from DB
				await this.removeFromDB(key);
			}
		}

		this.stats.misses++;
		this.updateStats();
		return null;
	}

	/**
	 * Store page in cache
	 */
	async set(page: Omit<CachedPage, 'lastAccessed' | 'size'>): Promise<void> {
		const key = this.getCacheKey(page.notebookId, page.sectionId, page.id);
		const size = new Blob([page.content]).size;

		const cachedPage: CachedPage = {
			...page,
			lastAccessed: Date.now(),
			size
		};

		// Add to memory cache
		this.addToMemoryCache(key, cachedPage);

		// Add to IndexedDB
		await this.addToDB(cachedPage);

		this.updateStats();
	}

	/**
	 * Add to memory cache with LRU eviction
	 */
	private addToMemoryCache(key: string, page: CachedPage): void {
		// Check if we need to evict
		while (
			this.memoryCache.size >= this.config.maxMemoryItems ||
			this.getMemoryCacheSize() + page.size > this.config.maxMemorySize
		) {
			this.evictFromMemoryCache();
		}

		this.memoryCache.set(key, page);
	}

	/**
	 * Evict least recently used item from memory cache
	 */
	private evictFromMemoryCache(): void {
		let oldestKey: string | null = null;
		let oldestTime = Infinity;

		for (const [key, page] of this.memoryCache) {
			if (page.lastAccessed < oldestTime) {
				oldestTime = page.lastAccessed;
				oldestKey = key;
			}
		}

		if (oldestKey) {
			this.memoryCache.delete(oldestKey);
		}
	}

	/**
	 * Get total memory cache size
	 */
	private getMemoryCacheSize(): number {
		let total = 0;
		for (const page of this.memoryCache.values()) {
			total += page.size;
		}
		return total;
	}

	/**
	 * Get page from IndexedDB
	 */
	private async getFromDB(key: string): Promise<CachedPage | null> {
		if (!this.db) return null;

		return new Promise((resolve, reject) => {
			const transaction = this.db!.transaction(STORE_NAME, 'readonly');
			const store = transaction.objectStore(STORE_NAME);
			const request = store.get(key);

			request.onsuccess = () => {
				resolve(request.result || null);
			};

			request.onerror = () => {
				console.error('Failed to get from DB:', request.error);
				resolve(null);
			};
		});
	}

	/**
	 * Add page to IndexedDB with eviction
	 */
	private async addToDB(page: CachedPage): Promise<void> {
		if (!this.db) return;

		// Check if we need to evict
		const dbStats = await this.getDBStats();
		while (
			dbStats.count >= this.config.maxDbItems ||
			dbStats.size + page.size > this.config.maxDbSize
		) {
			await this.evictFromDB();
			const newStats = await this.getDBStats();
			if (newStats.count === dbStats.count) break; // No more to evict
			dbStats.count = newStats.count;
			dbStats.size = newStats.size;
		}

		return new Promise((resolve, reject) => {
			const transaction = this.db!.transaction(STORE_NAME, 'readwrite');
			const store = transaction.objectStore(STORE_NAME);
			const key = this.getCacheKey(page.notebookId, page.sectionId, page.id);

			// Use key as id for storage
			const storePage = { ...page, id: key };
			const request = store.put(storePage);

			request.onsuccess = () => resolve();
			request.onerror = () => {
				console.error('Failed to add to DB:', request.error);
				resolve();
			};
		});
	}

	/**
	 * Remove page from IndexedDB
	 */
	private async removeFromDB(key: string): Promise<void> {
		if (!this.db) return;

		return new Promise((resolve) => {
			const transaction = this.db!.transaction(STORE_NAME, 'readwrite');
			const store = transaction.objectStore(STORE_NAME);
			const request = store.delete(key);

			request.onsuccess = () => resolve();
			request.onerror = () => resolve();
		});
	}

	/**
	 * Evict oldest item from IndexedDB
	 */
	private async evictFromDB(): Promise<void> {
		if (!this.db) return;

		return new Promise((resolve) => {
			const transaction = this.db!.transaction(STORE_NAME, 'readwrite');
			const store = transaction.objectStore(STORE_NAME);
			const index = store.index('lastAccessed');

			// Get the oldest item
			const request = index.openCursor();

			request.onsuccess = () => {
				const cursor = request.result;
				if (cursor) {
					cursor.delete();
				}
				resolve();
			};

			request.onerror = () => resolve();
		});
	}

	/**
	 * Get IndexedDB statistics
	 */
	private async getDBStats(): Promise<{ count: number; size: number }> {
		if (!this.db) return { count: 0, size: 0 };

		return new Promise((resolve) => {
			const transaction = this.db!.transaction(STORE_NAME, 'readonly');
			const store = transaction.objectStore(STORE_NAME);

			let count = 0;
			let size = 0;

			const request = store.openCursor();

			request.onsuccess = () => {
				const cursor = request.result;
				if (cursor) {
					count++;
					size += (cursor.value as CachedPage).size || 0;
					cursor.continue();
				} else {
					resolve({ count, size });
				}
			};

			request.onerror = () => resolve({ count: 0, size: 0 });
		});
	}

	/**
	 * Update cache statistics store
	 */
	private async updateStats(): Promise<void> {
		const dbStats = await this.getDBStats();
		const total = this.stats.hits + this.stats.misses;

		this.cacheStats.set({
			memoryCount: this.memoryCache.size,
			memorySize: this.getMemoryCacheSize(),
			dbCount: dbStats.count,
			dbSize: dbStats.size,
			hitRate: total > 0 ? (this.stats.hits / total) * 100 : 0,
			hits: this.stats.hits,
			misses: this.stats.misses
		});
	}

	/**
	 * Preload adjacent pages for faster navigation
	 */
	async preloadAdjacent(
		notebookId: string,
		sectionId: string,
		pageIds: string[],
		fetchFn: (pageId: string) => Promise<{ content: string; title: string; icon?: string; lastModified: number; version: number }>
	): Promise<void> {
		if (!this.config.preloadAdjacent) return;

		for (const pageId of pageIds) {
			const key = this.getCacheKey(notebookId, sectionId, pageId);

			// Skip if already cached
			if (this.memoryCache.has(key)) continue;
			const dbItem = await this.getFromDB(key);
			if (dbItem) continue;

			// Fetch and cache in background
			try {
				const data = await fetchFn(pageId);
				await this.set({
					id: pageId,
					notebookId,
					sectionId,
					...data
				});
			} catch (error) {
				console.warn(`Failed to preload page ${pageId}:`, error);
			}
		}
	}

	/**
	 * Invalidate cache for a specific page
	 */
	async invalidate(notebookId: string, sectionId: string, pageId: string): Promise<void> {
		const key = this.getCacheKey(notebookId, sectionId, pageId);
		this.memoryCache.delete(key);
		await this.removeFromDB(key);
		this.updateStats();
	}

	/**
	 * Invalidate all cache for a notebook
	 */
	async invalidateNotebook(notebookId: string): Promise<void> {
		// Clear from memory
		for (const [key, page] of this.memoryCache) {
			if (page.notebookId === notebookId) {
				this.memoryCache.delete(key);
			}
		}

		// Clear from DB
		if (this.db) {
			const transaction = this.db.transaction(STORE_NAME, 'readwrite');
			const store = transaction.objectStore(STORE_NAME);
			const index = store.index('notebookId');
			const request = index.openCursor(IDBKeyRange.only(notebookId));

			request.onsuccess = () => {
				const cursor = request.result;
				if (cursor) {
					cursor.delete();
					cursor.continue();
				}
			};
		}

		this.updateStats();
	}

	/**
	 * Clear all cache
	 */
	async clearAll(): Promise<void> {
		this.memoryCache.clear();

		if (this.db) {
			const transaction = this.db.transaction(STORE_NAME, 'readwrite');
			const store = transaction.objectStore(STORE_NAME);
			store.clear();
		}

		this.stats = { hits: 0, misses: 0 };
		this.updateStats();
	}

	/**
	 * Set loading state (for UI)
	 */
	setLoading(loading: boolean, message = 'Loading...', progress: number | null = null): void {
		this.isLoading.set(loading);
		this.loadingMessage.set(message);
		this.loadingProgress.set(progress);
	}

	/**
	 * Update configuration
	 */
	setConfig(config: Partial<CacheConfig>): void {
		this.config = { ...this.config, ...config };
	}

	/**
	 * Get current configuration
	 */
	getConfig(): CacheConfig {
		return { ...this.config };
	}
}

// Singleton instance
export const pageCacheService = new PageCacheService();

// Export stores for easy access
export const isPageLoading = pageCacheService.isLoading;
export const pageLoadingMessage = pageCacheService.loadingMessage;
export const pageLoadingProgress = pageCacheService.loadingProgress;
export const pageCacheStats = pageCacheService.cacheStats;
