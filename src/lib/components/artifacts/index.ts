/**
 * Artifacts Components
 *
 * Auto-detection and rendering of code, diagrams, and documents
 * in AI responses with split-panel view.
 *
 * Usage:
 * ```svelte
 * import { ArtifactsPanel } from '$lib/components/artifacts';
 *
 * <ArtifactsPanel messageContent={message.content} visible={true} />
 * ```
 */

export { default as ArtifactsPanel } from './ArtifactsPanel.svelte';
export { default as ArtifactDetector } from './ArtifactDetector.svelte';
export { default as CodeArtifact } from './CodeArtifact.svelte';
export { default as DiagramArtifact } from './DiagramArtifact.svelte';
export { default as ArtifactViewer } from './ArtifactViewer.svelte';
export { default as SystemTemplates } from './SystemTemplates.svelte';
export { default as UserArtifacts } from './UserArtifacts.svelte';
export { default as ChatDropdown } from './ChatDropdown.svelte';
export { default as ArtifactDetailPanel } from './ArtifactDetailPanel.svelte';
export { default as ArtifactCardInline } from './ArtifactCardInline.svelte';
