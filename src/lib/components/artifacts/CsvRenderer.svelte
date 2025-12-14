<script lang="ts">
	/**
	 * CSV Renderer - Renders CSV data as a table
	 */
	import type { Artifact } from '$lib/utils/artifacts';

	export let artifact: Artifact;
	export let darkMode: boolean = false;

	// Parse CSV content
	$: parsedData = parseCSV(artifact.content);

	function parseCSV(content: string): { headers: string[]; rows: string[][] } {
		const lines = content.trim().split('\n');
		if (lines.length === 0) {
			return { headers: [], rows: [] };
		}

		// Simple CSV parsing (handles basic cases)
		const parseRow = (line: string): string[] => {
			const result: string[] = [];
			let current = '';
			let inQuotes = false;

			for (let i = 0; i < line.length; i++) {
				const char = line[i];
				if (char === '"') {
					inQuotes = !inQuotes;
				} else if (char === ',' && !inQuotes) {
					result.push(current.trim());
					current = '';
				} else {
					current += char;
				}
			}
			result.push(current.trim());
			return result;
		};

		const headers = parseRow(lines[0]);
		const rows = lines.slice(1).map(parseRow);

		return { headers, rows };
	}
</script>

<div class="csv-renderer h-full flex flex-col bg-white dark:bg-gray-900">
	<!-- Header -->
	<div class="flex items-center justify-between px-4 py-2 bg-gray-100 dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
		<div class="flex items-center gap-2">
			<span class="text-lg">📊</span>
			<span class="text-sm font-medium text-gray-700 dark:text-gray-300">
				{artifact.title || 'CSV Data'}
			</span>
		</div>
		<span class="text-xs text-gray-500">
			{parsedData.rows.length} rows × {parsedData.headers.length} columns
		</span>
	</div>

	<!-- Table -->
	<div class="flex-1 overflow-auto p-4">
		{#if parsedData.headers.length > 0}
			<table class="w-full border-collapse text-sm">
				<thead>
					<tr class="bg-gray-50 dark:bg-gray-800 sticky top-0">
						{#each parsedData.headers as header, i}
							<th class="px-3 py-2 text-left font-semibold text-gray-700 dark:text-gray-300
							          border border-gray-200 dark:border-gray-700">
								{header}
							</th>
						{/each}
					</tr>
				</thead>
				<tbody>
					{#each parsedData.rows as row, rowIndex}
						<tr class="hover:bg-gray-50 dark:hover:bg-gray-800 transition-colors">
							{#each row as cell, cellIndex}
								<td class="px-3 py-2 text-gray-600 dark:text-gray-400
								          border border-gray-200 dark:border-gray-700">
									{cell}
								</td>
							{/each}
						</tr>
					{/each}
				</tbody>
			</table>
		{:else}
			<div class="flex items-center justify-center h-full text-gray-500">
				<p>No data to display</p>
			</div>
		{/if}
	</div>
</div>

<style>
	.csv-renderer table {
		min-width: 100%;
	}

	.csv-renderer th,
	.csv-renderer td {
		white-space: nowrap;
	}
</style>
