/**
 * Shared types for BI Insights components
 */

export type BIDomain = 'PMO' | 'FIN' | 'PROC' | 'HRP';

export interface QueryResult {
	sql: string;
	data: Record<string, any>[];
	chart_type: string;
	chart_config: any;
	insights: string;
	row_count: number;
	execution_time_ms: number;
}

export interface SQLTemplate {
	id: string;
	question_text: string;
	sql_text: string;
	domain: BIDomain;
	verified: boolean;
	usage_count: number;
	tables_used: string[];
}

export interface DAGStatus {
	dag_id: string;
	last_run_state: 'success' | 'failed' | 'running' | 'none';
	last_run_date: string;
	next_run_date: string;
	duration_seconds: number;
}

export interface BIStats {
	tables: Record<string, number>;
	clickhouse_connected: boolean;
	last_etl_run: string;
}
