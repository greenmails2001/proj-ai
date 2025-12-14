<script lang="ts">
	/**
	 * Pattern Manager - Admin GUI for Smart Classifier Patterns
	 * Following Open WebUI Admin theme standards
	 */
	import { onMount, getContext } from 'svelte';
	import { toast } from 'svelte-sonner';

	const i18n = getContext('i18n');

	// API Base - goes through Open WebUI backend proxy (vanna router)
	const API_BASE = '/api/vanna';

	// State
	let activeTab: 'patterns' | 'learned' | 'suggestions' | 'stats' = 'patterns';
	let isLoading = false;

	// Pattern data
	let configPatterns: any = null;
	let learnedPatterns: any[] = [];
	let suggestions: any[] = [];
	let stats: any = null;

	// Selected items
	let selectedBranch: string = 'simple';

	// Expansion
	let expandSeedPattern = '';
	let expandResults: string[] = [];
	let isExpanding = false;
	let expandCategory = 'data_analysis';
	let isSavingExpanded = false;

	// Track expanded categories (for +more click)
	let expandedCategories: Set<string> = new Set();

	onMount(async () => {
		await loadData();
	});

	async function loadData() {
		isLoading = true;

		try {
			const [patternsRes, learnedRes, suggestionsRes, statsRes] = await Promise.all([
				fetch(`${API_BASE}/patterns`, {
					headers: { Authorization: `Bearer ${localStorage.token}` }
				}),
				fetch(`${API_BASE}/learned-patterns`, {
					headers: { Authorization: `Bearer ${localStorage.token}` }
				}),
				fetch(`${API_BASE}/pattern-suggestions`, {
					headers: { Authorization: `Bearer ${localStorage.token}` }
				}),
				fetch(`${API_BASE}/classification-stats`, {
					headers: { Authorization: `Bearer ${localStorage.token}` }
				})
			]);

			if (patternsRes.ok) configPatterns = await patternsRes.json();
			if (learnedRes.ok) learnedPatterns = await learnedRes.json();
			if (suggestionsRes.ok) suggestions = await suggestionsRes.json();
			if (statsRes.ok) stats = await statsRes.json();

		} catch (e: any) {
			toast.error(`Failed to load data: ${e.message}`);
		} finally {
			isLoading = false;
		}
	}

	async function expandPattern() {
		if (!expandSeedPattern.trim()) {
			toast.error('Please enter a pattern');
			return;
		}

		isExpanding = true;
		expandResults = [];

		try {
			const response = await fetch(`${API_BASE}/expand-pattern`, {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
					Authorization: `Bearer ${localStorage.token}`
				},
				body: JSON.stringify({
					seed_pattern: expandSeedPattern,
					category: expandCategory
				})
			});

			if (response.ok) {
				const data = await response.json();
				expandResults = data.variations || [];
				toast.success(`Generated ${expandResults.length} variations`);
			} else {
				toast.error('Failed to expand pattern');
			}
		} catch (e: any) {
			toast.error(`Error: ${e.message}`);
		} finally {
			isExpanding = false;
		}
	}

	function getBranchPercent(branch: string): string {
		if (branch === 'simple') return '60%';
		if (branch === 'moderate') return '30%';
		return '10%';
	}

	function getCategoryCount(branch: string): number {
		if (!configPatterns?.layer1_config_patterns?.[branch]) return 0;
		return Object.keys(configPatterns.layer1_config_patterns[branch]).length;
	}

	function getPatterns(branch: string): Array<{name: string, patterns: string[], keywords?: string[]}> {
		if (!configPatterns?.layer1_config_patterns?.[branch]) return [];
		const branchData = configPatterns.layer1_config_patterns[branch];
		return Object.entries(branchData).map(([name, data]: [string, any]) => ({
			name,
			patterns: [...(data.vi || []), ...(data.en || [])],
			keywords: [...(data.keywords?.vi || []), ...(data.keywords?.en || [])]
		}));
	}

	// Toggle category expansion - create new Set to trigger Svelte reactivity
	function toggleCategory(categoryName: string) {
		const newSet = new Set(expandedCategories);
		if (newSet.has(categoryName)) {
			newSet.delete(categoryName);
		} else {
			newSet.add(categoryName);
		}
		expandedCategories = newSet; // New Set triggers Svelte reactivity
	}

	// Save expanded patterns to learned
	async function saveExpandedToLearned() {
		if (expandResults.length === 0) {
			toast.error('No patterns to save');
			return;
		}

		isSavingExpanded = true;
		try {
			const response = await fetch(`${API_BASE}/save-expanded-patterns`, {
				method: 'POST',
				headers: {
					'Content-Type': 'application/json',
					Authorization: `Bearer ${localStorage.token}`
				},
				body: JSON.stringify({
					seed_pattern: expandSeedPattern,
					category: expandCategory,
					patterns: expandResults,
					branch: selectedBranch
				})
			});

			if (response.ok) {
				const data = await response.json();
				toast.success(`Saved ${data.saved_count || expandResults.length} patterns to suggestions`);
				expandResults = [];
				expandSeedPattern = '';
				await loadData(); // Refresh data
			} else {
				const err = await response.json();
				toast.error(err.detail || 'Failed to save patterns');
			}
		} catch (e: any) {
			toast.error(`Error: ${e.message}`);
		} finally {
			isSavingExpanded = false;
		}
	}

	// Approve/Reject suggestion
	async function handleSuggestion(suggestionId: string, action: 'approve' | 'reject') {
		try {
			const response = await fetch(`${API_BASE}/suggestion/${suggestionId}/${action}`, {
				method: 'POST',
				headers: {
					Authorization: `Bearer ${localStorage.token}`
				}
			});

			if (response.ok) {
				toast.success(`Pattern ${action}d successfully`);
				await loadData(); // Refresh
			} else {
				toast.error(`Failed to ${action} pattern`);
			}
		} catch (e: any) {
			toast.error(`Error: ${e.message}`);
		}
	}

	// Delete learned pattern
	async function deleteLearnedPattern(patternId: string) {
		if (!confirm('Delete this learned pattern?')) return;

		try {
			const response = await fetch(`${API_BASE}/learned-pattern/${patternId}`, {
				method: 'DELETE',
				headers: {
					Authorization: `Bearer ${localStorage.token}`
				}
			});

			if (response.ok) {
				toast.success('Pattern deleted');
				await loadData();
			} else {
				toast.error('Failed to delete pattern');
			}
		} catch (e: any) {
			toast.error(`Error: ${e.message}`);
		}
	}
</script>

<div class="flex flex-col h-full justify-between space-y-3 text-sm">
	<div class="mt-0.5 space-y-3 overflow-y-scroll scrollbar-hidden h-full">

		<!-- Header -->
		<div class="mb-3">
			<div class="flex items-center justify-between mb-2.5">
				<div class="text-base font-medium">{$i18n.t('Pattern Management')}</div>
				<div class="flex items-center gap-2">
					<!-- Help tooltip -->
					<div class="relative group">
						<button class="text-xs px-2 py-1.5 text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200 transition">
							❓
						</button>
						<div class="absolute right-0 top-8 w-80 p-3 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-50">
							<div class="text-xs font-medium mb-2 text-gray-900 dark:text-gray-100">🧠 Smart Classifier là gì?</div>
							<div class="text-xs text-gray-600 dark:text-gray-300 space-y-2">
								<p>Hệ thống phân loại 4 lớp giúp AI hiểu ý định user nhanh và tiết kiệm token:</p>
								<ul class="list-disc list-inside space-y-1">
									<li><strong>Layer 1 - Config:</strong> Patterns cố định từ YAML (~1ms)</li>
									<li><strong>Layer 2 - Learned:</strong> Patterns học từ user (~10ms)</li>
									<li><strong>Layer 3 - Semantic:</strong> So sánh embedding (~50ms)</li>
									<li><strong>Layer 4 - LLM:</strong> Dùng AI khi không chắc (~500ms)</li>
								</ul>
								<p class="mt-2 text-gray-500">💡 60% queries được xử lý ở Layer 1-2 (không tốn token!)</p>
							</div>
						</div>
					</div>
					<button
						on:click={loadData}
						disabled={isLoading}
						class="text-xs px-3 py-1.5 bg-gray-50 hover:bg-gray-100 dark:bg-gray-850 dark:hover:bg-gray-800 transition rounded-lg font-medium"
					>
						{isLoading ? $i18n.t('Loading...') : $i18n.t('Refresh')}
					</button>
				</div>
			</div>
			<div class="text-xs text-gray-500">
				{$i18n.t('Manage Smart Classifier patterns (4-layer: Config → Learned → Semantic → LLM)')}
			</div>
		</div>

		<hr class="border-gray-100 dark:border-gray-850" />

		<!-- Tabs -->
		<div class="flex gap-1 mb-3">
			{#each [
				{ id: 'patterns', label: 'Config Patterns' },
				{ id: 'learned', label: 'Learned', count: learnedPatterns.length },
				{ id: 'suggestions', label: 'Suggestions', count: suggestions.filter(s => s.status === 'pending').length },
				{ id: 'stats', label: 'Statistics' }
			] as tab}
				<button
					on:click={() => activeTab = tab.id}
					class="text-xs px-3 py-1.5 rounded-lg font-medium transition
					       {activeTab === tab.id
						? 'bg-primary-600 text-white'
						: 'bg-gray-50 hover:bg-gray-100 dark:bg-gray-850 dark:hover:bg-gray-800 text-gray-700 dark:text-gray-200'}"
				>
					{$i18n.t(tab.label)}
					{#if tab.count !== undefined && tab.count > 0}
						<span class="ml-1 px-1.5 py-0.5 text-xs bg-red-500 text-white rounded-full">
							{tab.count}
						</span>
					{/if}
				</button>
			{/each}
		</div>

		<!-- Tab Content -->
		{#if activeTab === 'patterns'}
			<!-- Config Patterns Tab -->
			<div class="space-y-3">
				<!-- Branch Selector -->
				<div class="mb-3">
					<div class="flex items-center gap-2 mb-2">
						<div class="text-xs font-medium">{$i18n.t('Token-Efficient Branches')}</div>
						<div class="relative group">
							<span class="text-xs text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 cursor-help">ⓘ</span>
							<div class="absolute left-0 top-5 w-72 p-2.5 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-50">
								<div class="text-xs text-gray-600 dark:text-gray-300">
									<p class="font-medium mb-1.5">🎯 3 nhánh xử lý theo độ phức tạp:</p>
									<ul class="space-y-1">
										<li><span class="text-green-600 font-medium">Simple (60%):</span> Chào hỏi, xác nhận → Trả lời ngay</li>
										<li><span class="text-yellow-600 font-medium">Moderate (30%):</span> Query data, RAG → 1 tool call</li>
										<li><span class="text-red-600 font-medium">Complex (10%):</span> Phân tích, automation → Multi-step</li>
									</ul>
									<p class="mt-1.5 text-gray-500">💰 Tiết kiệm ~70% chi phí so với dùng LLM cho mọi query</p>
								</div>
							</div>
						</div>
					</div>
					<div class="flex gap-2">
						{#each ['simple', 'moderate', 'complex'] as branch}
							<button
								on:click={() => selectedBranch = branch}
								class="flex-1 text-xs px-3 py-2 rounded-lg font-medium transition
								       {selectedBranch === branch
									? 'bg-primary-600 text-white'
									: 'bg-gray-50 hover:bg-gray-100 dark:bg-gray-850 dark:hover:bg-gray-800'}"
							>
								<span class="capitalize">{branch}</span>
								<span class="ml-1 opacity-75">({getBranchPercent(branch)})</span>
							</button>
						{/each}
					</div>
				</div>

				<!-- Categories -->
				<div class="mb-3">
					<div class="flex items-center gap-2 mb-2">
						<div class="text-xs font-medium">
							{$i18n.t('Categories')} ({getCategoryCount(selectedBranch)})
						</div>
						<div class="relative group">
							<span class="text-xs text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 cursor-help">ⓘ</span>
							<div class="absolute left-0 top-5 w-72 p-2.5 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-50">
								<div class="text-xs text-gray-600 dark:text-gray-300">
									<p class="font-medium mb-1.5">📂 Categories = Nhóm ý định</p>
									<p>Mỗi category chứa các patterns (từ khóa) để nhận diện ý định user.</p>
									<p class="mt-1.5"><strong>Ví dụ:</strong></p>
									<ul class="list-disc list-inside mt-1">
										<li><code>sql_query</code>: "bao nhiêu", "thống kê", "danh sách"</li>
										<li><code>rag_lookup</code>: "tra cứu", "quy định", "TCVN"</li>
									</ul>
									<p class="mt-1.5 text-gray-500">👆 Click "+more" để xem tất cả patterns</p>
								</div>
							</div>
						</div>
					</div>
					<div class="bg-gray-50 dark:bg-gray-850 rounded-lg p-3 max-h-80 overflow-y-auto">
						{#each getPatterns(selectedBranch) as category}
							{@const allPatterns = [...category.patterns, ...(category.keywords || [])]}
							{@const hasMore = allPatterns.length > 5}
							<div class="mb-3 last:mb-0">
								<div class="text-xs font-medium text-gray-700 dark:text-gray-200 mb-1.5">
									{category.name}
									<span class="text-gray-400 font-normal">({allPatterns.length})</span>
								</div>
								<div class="flex flex-wrap gap-1">
									{#each expandedCategories.has(category.name) ? allPatterns : allPatterns.slice(0, 5) as pattern}
										<span class="text-xs px-2 py-0.5 bg-gray-200 dark:bg-gray-700 rounded hover:bg-gray-300 dark:hover:bg-gray-600 cursor-default">
											{pattern}
										</span>
									{/each}
									{#if hasMore}
										<button
											on:click={() => toggleCategory(category.name)}
											class="text-xs px-2 py-0.5 bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 rounded hover:bg-blue-200 dark:hover:bg-blue-800 cursor-pointer transition"
										>
											{expandedCategories.has(category.name) ? '▲ collapse' : `+${allPatterns.length - 5} more`}
										</button>
									{/if}
								</div>
							</div>
						{/each}
						{#if getCategoryCount(selectedBranch) === 0}
							<div class="text-xs text-gray-500 text-center py-4">
								{$i18n.t('No patterns for this branch')}
							</div>
						{/if}
					</div>
				</div>

				<!-- Pattern Expansion -->
				<div class="mb-3">
					<div class="flex items-center gap-2 mb-2">
						<div class="text-xs font-medium">{$i18n.t('Pattern Expansion (LLM)')}</div>
						<div class="relative group">
							<span class="text-xs text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 cursor-help">ⓘ</span>
							<div class="absolute left-0 top-5 w-80 p-2.5 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-50">
								<div class="text-xs text-gray-600 dark:text-gray-300">
									<p class="font-medium mb-1.5">🤖 Sinh biến thể bằng AI</p>
									<p>Nhập 1 pattern gốc, AI sẽ sinh các biến thể tiếng Việt (informal, slang, regional).</p>
									<p class="mt-1.5"><strong>Cách dùng:</strong></p>
									<ol class="list-decimal list-inside mt-1 space-y-0.5">
										<li>Nhập pattern gốc: "thống kê kho"</li>
										<li>Chọn category phù hợp</li>
										<li>Nhấn <strong>Expand</strong> → AI sinh biến thể</li>
										<li>Review và <strong>Save to Suggestions</strong></li>
									</ol>
									<p class="mt-1.5 text-gray-500">💡 Biến thể sẽ chờ approve ở tab Suggestions</p>
								</div>
							</div>
						</div>
					</div>
					<div class="bg-gray-50 dark:bg-gray-850 rounded-lg p-3">
						<div class="flex gap-2 mb-2">
							<input
								type="text"
								bind:value={expandSeedPattern}
								placeholder={$i18n.t("Enter seed pattern (e.g., 'sales report')")}
								class="flex-1 text-xs rounded-lg px-3 py-2 bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700 outline-none"
							/>
							<select
								bind:value={expandCategory}
								class="text-xs rounded-lg px-2 py-2 bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-700 outline-none"
							>
								<option value="data_analysis">Data Analysis</option>
								<option value="research">Research</option>
								<option value="code_generation">Code Gen</option>
								<option value="automation">Automation</option>
							</select>
							<button
								on:click={expandPattern}
								disabled={isExpanding}
								class="text-xs px-4 py-2 bg-primary-600 hover:bg-primary-700 text-white rounded-lg font-medium transition"
							>
								{isExpanding ? $i18n.t('Expanding...') : $i18n.t('Expand')}
							</button>
						</div>

						{#if expandResults.length > 0}
							<div class="mt-2 p-2 bg-white dark:bg-gray-900 rounded border border-gray-200 dark:border-gray-700">
								<div class="flex justify-between items-center mb-2">
									<div class="text-xs font-medium">
										{$i18n.t('Generated Variations')} ({expandResults.length})
									</div>
									<button
										on:click={saveExpandedToLearned}
										disabled={isSavingExpanded}
										class="text-xs px-3 py-1 bg-green-600 hover:bg-green-700 text-white rounded font-medium transition disabled:opacity-50"
									>
										{isSavingExpanded ? $i18n.t('Saving...') : $i18n.t('💾 Save to Suggestions')}
									</button>
								</div>
								<div class="flex flex-wrap gap-1 max-h-32 overflow-y-auto">
									{#each expandResults as variation}
										<span class="text-xs px-2 py-0.5 bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-200 rounded">
											{variation}
										</span>
									{/each}
								</div>
							</div>
						{/if}
					</div>
				</div>
			</div>

		{:else if activeTab === 'learned'}
			<!-- Learned Patterns Tab -->
			<div class="space-y-3">
				<div class="flex items-center gap-2 mb-2">
					<div class="text-xs font-medium">
						{$i18n.t('Learned Patterns')} ({learnedPatterns.length})
					</div>
					<div class="relative group">
						<span class="text-xs text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 cursor-help">ⓘ</span>
						<div class="absolute left-0 top-5 w-80 p-2.5 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-50">
							<div class="text-xs text-gray-600 dark:text-gray-300">
								<p class="font-medium mb-1.5">📚 Patterns tự học (Layer 2)</p>
								<p>Patterns được thêm vào từ 2 nguồn:</p>
								<ul class="list-disc list-inside mt-1 space-y-0.5">
									<li><strong>User corrections:</strong> Khi user nói "không phải, ý tôi là..."</li>
									<li><strong>Approved suggestions:</strong> Patterns được approve từ tab Suggestions</li>
								</ul>
								<p class="mt-1.5 text-gray-500">⚡ Layer 2 nhanh hơn LLM (~10ms vs ~500ms)</p>
							</div>
						</div>
					</div>
				</div>
				<div class="bg-gray-50 dark:bg-gray-850 rounded-lg p-3">
					{#if learnedPatterns.length === 0}
						<div class="text-xs text-gray-500 text-center py-6">
							<div class="text-2xl mb-2">📚</div>
							{$i18n.t('No learned patterns yet.')}
							<div class="mt-1 text-gray-400">
								{$i18n.t('Patterns are learned from:')}
								<ul class="list-disc list-inside mt-1">
									<li>{$i18n.t('User corrections ("không phải, ý tôi là...")')}</li>
									<li>{$i18n.t('Approved suggestions from Pattern Expansion')}</li>
								</ul>
							</div>
						</div>
					{:else}
						<div class="space-y-2 max-h-64 overflow-y-auto">
							{#each learnedPatterns as pattern}
								<div class="p-2 bg-white dark:bg-gray-900 rounded border border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600 transition">
									<div class="flex justify-between items-start">
										<div class="flex-1">
											<div class="text-xs font-medium">{pattern.pattern}</div>
											<div class="text-xs text-gray-500 mt-1">
												<span class="px-1.5 py-0.5 bg-gray-100 dark:bg-gray-800 rounded">{pattern.category}</span>
												<span class="mx-1">•</span>
												<span class="capitalize">{pattern.branch}</span>
												<span class="mx-1">•</span>
												<span class="text-green-600">{(pattern.confidence * 100).toFixed(0)}%</span>
											</div>
										</div>
										<div class="flex items-center gap-2">
											<span class="text-xs px-2 py-0.5 bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200 rounded">
												{pattern.occurrence_count}x
											</span>
											<button
												on:click={() => deleteLearnedPattern(pattern.id)}
												class="text-xs px-2 py-0.5 bg-red-100 hover:bg-red-200 dark:bg-red-900 dark:hover:bg-red-800 text-red-700 dark:text-red-300 rounded transition"
												title="Delete pattern"
											>
												🗑️
											</button>
										</div>
									</div>
								</div>
							{/each}
						</div>
					{/if}
				</div>
			</div>

		{:else if activeTab === 'suggestions'}
			<!-- Suggestions Tab -->
			<div class="space-y-3">
				<div class="flex items-center gap-2 mb-2">
					<div class="text-xs font-medium">
						{$i18n.t('Pattern Suggestions')} ({suggestions.length})
					</div>
					<div class="relative group">
						<span class="text-xs text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 cursor-help">ⓘ</span>
						<div class="absolute left-0 top-5 w-80 p-2.5 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-50">
							<div class="text-xs text-gray-600 dark:text-gray-300">
								<p class="font-medium mb-1.5">💡 Hàng chờ duyệt</p>
								<p>Các biến thể được AI sinh ra cần admin review trước khi dùng.</p>
								<p class="mt-1.5"><strong>Actions:</strong></p>
								<ul class="list-disc list-inside mt-1 space-y-0.5">
									<li><span class="text-green-600">✅ Approve:</span> Thêm vào Learned → Dùng cho classification</li>
									<li><span class="text-red-600">❌ Reject:</span> Bỏ qua → Không dùng</li>
								</ul>
								<p class="mt-1.5 text-gray-500">⚠️ Review cẩn thận để tránh false positive!</p>
							</div>
						</div>
					</div>
				</div>
				<div class="bg-gray-50 dark:bg-gray-850 rounded-lg p-3">
					{#if suggestions.length === 0}
						<div class="text-xs text-gray-500 text-center py-6">
							<div class="text-2xl mb-2">💡</div>
							{$i18n.t('No suggestions yet.')}
							<div class="mt-1 text-gray-400">
								{$i18n.t('Generate suggestions by:')}
								<ol class="list-decimal list-inside mt-1">
									<li>{$i18n.t('Enter a seed pattern in "Pattern Expansion (LLM)"')}</li>
									<li>{$i18n.t('Click "Expand" to generate variations')}</li>
									<li>{$i18n.t('Click "Save to Suggestions" to add them here')}</li>
								</ol>
							</div>
						</div>
					{:else}
						<!-- Filter tabs -->
						<div class="flex gap-2 mb-3 border-b border-gray-200 dark:border-gray-700 pb-2">
							<span class="text-xs text-gray-500">Filter:</span>
							<span class="text-xs px-2 py-0.5 bg-yellow-100 text-yellow-800 rounded">
								Pending: {suggestions.filter(s => s.status === 'pending').length}
							</span>
							<span class="text-xs px-2 py-0.5 bg-green-100 text-green-800 rounded">
								Approved: {suggestions.filter(s => s.status === 'approved').length}
							</span>
							<span class="text-xs px-2 py-0.5 bg-red-100 text-red-800 rounded">
								Rejected: {suggestions.filter(s => s.status === 'rejected').length}
							</span>
						</div>
						<div class="space-y-2 max-h-64 overflow-y-auto">
							{#each suggestions as suggestion}
								<div class="p-2 bg-white dark:bg-gray-900 rounded border border-gray-200 dark:border-gray-700 hover:border-gray-300 dark:hover:border-gray-600 transition
									{suggestion.status === 'pending' ? 'border-l-2 border-l-yellow-500' : ''}">
									<div class="flex justify-between items-start">
										<div class="flex-1">
											<div class="text-xs font-medium">{suggestion.suggested_pattern}</div>
											<div class="text-xs text-gray-500 mt-1">
												<span class="px-1.5 py-0.5 bg-gray-100 dark:bg-gray-800 rounded">{suggestion.category}</span>
												<span class="mx-1">•</span>
												From: "{suggestion.seed_pattern}"
											</div>
										</div>
										<div class="flex items-center gap-2">
											{#if suggestion.status === 'pending'}
												<button
													on:click={() => handleSuggestion(suggestion.id, 'approve')}
													class="text-xs px-2 py-1 bg-green-100 hover:bg-green-200 dark:bg-green-900 dark:hover:bg-green-800 text-green-700 dark:text-green-300 rounded transition"
													title="Approve and add to Learned"
												>
													✅ Approve
												</button>
												<button
													on:click={() => handleSuggestion(suggestion.id, 'reject')}
													class="text-xs px-2 py-1 bg-red-100 hover:bg-red-200 dark:bg-red-900 dark:hover:bg-red-800 text-red-700 dark:text-red-300 rounded transition"
													title="Reject suggestion"
												>
													❌ Reject
												</button>
											{:else}
												<span class="text-xs px-2 py-0.5 rounded
													{suggestion.status === 'approved' ? 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200' : 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200'}">
													{suggestion.status === 'approved' ? '✅' : '❌'} {suggestion.status}
												</span>
											{/if}
										</div>
									</div>
								</div>
							{/each}
						</div>
					{/if}
				</div>
			</div>

		{:else if activeTab === 'stats'}
			<!-- Statistics Tab -->
			<div class="space-y-3">
				<!-- Stats Header with help -->
				<div class="flex items-center gap-2 mb-2">
					<div class="text-xs font-medium">{$i18n.t('Classification Statistics')}</div>
					<div class="relative group">
						<span class="text-xs text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 cursor-help">ⓘ</span>
						<div class="absolute left-0 top-5 w-80 p-2.5 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-50">
							<div class="text-xs text-gray-600 dark:text-gray-300">
								<p class="font-medium mb-1.5">📊 Hiệu quả phân loại</p>
								<ul class="space-y-1">
									<li><strong>Total Queries:</strong> Số lượng câu hỏi đã xử lý</li>
									<li><strong>Accuracy:</strong> Tỷ lệ phân loại đúng (user không sửa)</li>
									<li><strong>Efficiency:</strong> % queries không cần LLM</li>
								</ul>
								<p class="mt-1.5"><strong>Mục tiêu:</strong></p>
								<ul class="list-disc list-inside mt-1">
									<li>Zero-token ≥ 60% (từ cache/config)</li>
									<li>LLM fallback ≤ 15% (tiết kiệm chi phí)</li>
								</ul>
							</div>
						</div>
					</div>
				</div>

				{#if stats}
					<!-- Summary -->
					<div class="grid grid-cols-3 gap-3">
						<div class="bg-gray-50 dark:bg-gray-850 rounded-lg p-3 text-center">
							<div class="text-2xl font-bold text-gray-900 dark:text-gray-100">
								{stats.summary?.total_queries || 0}
							</div>
							<div class="text-xs text-gray-500">{$i18n.t('Total Queries')}</div>
						</div>
						<div class="bg-gray-50 dark:bg-gray-850 rounded-lg p-3 text-center">
							<div class="text-2xl font-bold text-green-600">
								{((stats.summary?.overall_accuracy || 0) * 100).toFixed(0)}%
							</div>
							<div class="text-xs text-gray-500">{$i18n.t('Accuracy')}</div>
						</div>
						<div class="bg-gray-50 dark:bg-gray-850 rounded-lg p-3 text-center">
							<div class="text-2xl font-bold text-blue-600">
								{stats.rates?.efficiency_score || 0}%
							</div>
							<div class="text-xs text-gray-500">{$i18n.t('Efficiency')}</div>
						</div>
					</div>

					<!-- Token Efficiency -->
					<div class="mb-3">
						<div class="flex items-center gap-2 mb-2">
							<div class="text-xs font-medium">{$i18n.t('Token Efficiency')}</div>
							<div class="relative group">
								<span class="text-xs text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 cursor-help">ⓘ</span>
								<div class="absolute left-0 top-5 w-72 p-2.5 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-50">
									<div class="text-xs text-gray-600 dark:text-gray-300">
										<p class="font-medium mb-1.5">💰 Tiết kiệm token = Tiết kiệm tiền</p>
										<ul class="space-y-1">
											<li><span class="text-green-600">Zero-token:</span> Trả lời từ cache/config (FREE!)</li>
											<li><span class="text-blue-600">Cache hit:</span> Đã xử lý tương tự trước đó</li>
											<li><span class="text-yellow-600">LLM fallback:</span> Phải dùng AI (tốn tiền)</li>
										</ul>
									</div>
								</div>
							</div>
						</div>
						<div class="bg-gray-50 dark:bg-gray-850 rounded-lg p-3">
							<div class="flex justify-between text-xs mb-2">
								<span>{$i18n.t('Zero-token (cached)')}</span>
								<span class="font-medium">{stats.rates?.zero_token_rate || 0}%</span>
							</div>
							<div class="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2 mb-3">
								<div
									class="bg-green-500 h-2 rounded-full"
									style="width: {stats.rates?.zero_token_rate || 0}%"
								></div>
							</div>
							<div class="flex justify-between text-xs mb-2">
								<span>{$i18n.t('Cache hit rate')}</span>
								<span class="font-medium">{stats.rates?.cache_rate || 0}%</span>
							</div>
							<div class="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2 mb-3">
								<div
									class="bg-blue-500 h-2 rounded-full"
									style="width: {stats.rates?.cache_rate || 0}%"
								></div>
							</div>
							<div class="flex justify-between text-xs mb-2">
								<span>{$i18n.t('LLM fallback rate')}</span>
								<span class="font-medium">{stats.rates?.llm_rate || 0}%</span>
							</div>
							<div class="w-full bg-gray-200 dark:bg-gray-700 rounded-full h-2">
								<div
									class="bg-yellow-500 h-2 rounded-full"
									style="width: {stats.rates?.llm_rate || 0}%"
								></div>
							</div>
						</div>
					</div>

					<!-- Token Cost Estimate -->
					<div class="mb-3">
						<div class="flex items-center gap-2 mb-2">
							<div class="text-xs font-medium">{$i18n.t('Estimated Token Cost')}</div>
							<div class="relative group">
								<span class="text-xs text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 cursor-help">ⓘ</span>
								<div class="absolute left-0 top-5 w-80 p-2.5 bg-white dark:bg-gray-800 rounded-lg shadow-lg border border-gray-200 dark:border-gray-700 opacity-0 invisible group-hover:opacity-100 group-hover:visible transition-all z-50">
									<div class="text-xs text-gray-600 dark:text-gray-300">
										<p class="font-medium mb-1.5">💵 Chi phí ước tính per query (GPT-4)</p>
										<ul class="space-y-1">
											<li><span class="text-green-600">Simple:</span> Chào hỏi → ~100 tokens → $0.0001</li>
											<li><span class="text-yellow-600">Moderate:</span> 1 tool call → ~1K tokens → $0.001</li>
											<li><span class="text-red-600">Complex:</span> Multi-step → ~20K tokens → $0.02</li>
										</ul>
										<p class="mt-1.5 text-gray-500">📈 1000 queries/ngày ≈ $3-5/tháng với 3-branch routing</p>
									</div>
								</div>
							</div>
						</div>
						<div class="bg-gray-50 dark:bg-gray-850 rounded-lg p-3">
							<div class="grid grid-cols-3 gap-3 text-center">
								<div>
									<div class="text-xs text-gray-500">Simple (60%)</div>
									<div class="text-sm font-bold text-green-600">~$0.0001</div>
									<div class="text-xs text-gray-400">per query</div>
								</div>
								<div>
									<div class="text-xs text-gray-500">Moderate (30%)</div>
									<div class="text-sm font-bold text-yellow-600">~$0.001</div>
									<div class="text-xs text-gray-400">per query</div>
								</div>
								<div>
									<div class="text-xs text-gray-500">Complex (10%)</div>
									<div class="text-sm font-bold text-red-600">~$0.02</div>
									<div class="text-xs text-gray-400">per query</div>
								</div>
							</div>
						</div>
					</div>
				{:else}
					<div class="text-xs text-gray-500 text-center py-8">
						{$i18n.t('Loading statistics...')}
					</div>
				{/if}
			</div>
		{/if}
	</div>
</div>
