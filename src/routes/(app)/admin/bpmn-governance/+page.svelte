<script lang="ts">
	/**
	 * BPMN Governance Admin Page
	 *
	 * Admin panel for managing BPMN policies and compliance.
	 * Features:
	 * - Policy management (list, view, create)
	 * - Gap tracking (pending, in-review, resolved)
	 * - Audit log viewer
	 * - Compliance statistics
	 */

	import BpmnGovernanceDashboard from '$lib/components/bpmn-governance/BpmnGovernanceDashboard.svelte';
</script>

<svelte:head>
	<title>BPMN Governance - Open WebUI</title>
</svelte:head>

<div class="bpmn-governance-container">
	<BpmnGovernanceDashboard />
</div>

<style>
	.bpmn-governance-container {
		height: 100vh;
		width: 100%;
		overflow: hidden;
	}
</style>
