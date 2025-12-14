/**
 * Workflow Tracker Store
 *
 * Manages state for N9 workflow visualization in Frame B
 * User can toggle to view real-time agent execution status
 */
import { writable, derived } from 'svelte/store';

export interface WorkflowTrackerState {
	visible: boolean;
	threadId: string | null;
	langgraphUrl: string;
}

// Initial state
const initialState: WorkflowTrackerState = {
	visible: false,
	threadId: null,
	langgraphUrl: 'http://192.168.1.247:8100'  // Default LangGraph server URL
};

// Create the store
function createWorkflowTrackerStore() {
	const { subscribe, set, update } = writable<WorkflowTrackerState>(initialState);

	return {
		subscribe,

		// Open tracker (optionally with specific thread)
		open: (threadId?: string, langgraphUrl?: string) => {
			update(state => ({
				...state,
				visible: true,
				threadId: threadId || state.threadId,
				langgraphUrl: langgraphUrl || state.langgraphUrl
			}));
		},

		// Close tracker
		close: () => {
			update(state => ({
				...state,
				visible: false
			}));
		},

		// Toggle visibility
		toggle: () => {
			update(state => ({
				...state,
				visible: !state.visible
			}));
		},

		// Update thread ID
		setThreadId: (threadId: string) => {
			update(state => ({
				...state,
				threadId
			}));
		},

		// Update LangGraph URL
		setLanggraphUrl: (url: string) => {
			update(state => ({
				...state,
				langgraphUrl: url
			}));
		},

		// Reset to initial state
		reset: () => {
			set(initialState);
		}
	};
}

export const workflowTracker = createWorkflowTrackerStore();

// Derived stores for convenience
export const workflowTrackerVisible = derived(
	workflowTracker,
	$store => $store.visible
);

export const workflowThreadId = derived(
	workflowTracker,
	$store => $store.threadId
);
