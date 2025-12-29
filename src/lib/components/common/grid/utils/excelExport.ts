/**
 * Excel Export Utility for AG Grid
 *
 * Provides Excel export with styling using xlsx library.
 * Simulates AG Grid Enterprise Excel Export feature.
 */

import * as XLSX from 'xlsx';
import type { GridApi, ColDef } from 'ag-grid-community';

export interface ExcelExportOptions {
	/** Output filename (default: 'export.xlsx') */
	fileName?: string;
	/** Sheet name (default: 'Sheet1') */
	sheetName?: string;
	/** Include header row (default: true) */
	includeHeaders?: boolean;
	/** Export only selected rows (default: false) */
	onlySelected?: boolean;
	/** Auto-adjust column widths (default: true) */
	autoWidth?: boolean;
	/** Apply header styling (default: true) */
	styleHeaders?: boolean;
	/** Header background color (hex, default: '#4472C4') */
	headerBgColor?: string;
	/** Header font color (hex, default: '#FFFFFF') */
	headerFontColor?: string;
	/** Header font weight (default: 'bold') */
	headerFontWeight?: 'normal' | 'bold';
	/** Include filters in export (default: false) */
	includeFilters?: boolean;
	/** Column definitions (auto-detected if not provided) */
	columnDefs?: ColDef[];
	/** Format dates (default: true) */
	formatDates?: boolean;
	/** Date format string (default: 'yyyy-mm-dd') */
	dateFormat?: string;
	/** Format numbers (default: true) */
	formatNumbers?: boolean;
	/** Number format string (default: '#,##0.00') */
	numberFormat?: string;
}

export interface ExcelStyle {
	font?: {
		bold?: boolean;
		color?: { rgb: string };
		size?: number;
		name?: string;
	};
	fill?: {
		fgColor?: { rgb: string };
	};
	alignment?: {
		horizontal?: 'left' | 'center' | 'right';
		vertical?: 'top' | 'center' | 'bottom';
		wrapText?: boolean;
	};
	border?: {
		top?: { style: string; color: { rgb: string } };
		bottom?: { style: string; color: { rgb: string } };
		left?: { style: string; color: { rgb: string } };
		right?: { style: string; color: { rgb: string } };
	};
	numFmt?: string;
}

/**
 * Export AG Grid data to Excel with styling
 */
export async function exportToExcel(
	gridApi: GridApi,
	options: ExcelExportOptions = {}
): Promise<void> {
	const {
		fileName = 'export.xlsx',
		sheetName = 'Sheet1',
		includeHeaders = true,
		onlySelected = false,
		autoWidth = true,
		styleHeaders = true,
		headerBgColor = '#4472C4',
		headerFontColor = '#FFFFFF',
		headerFontWeight = 'bold',
		includeFilters = false,
		columnDefs = null,
		formatDates = true,
		dateFormat = 'yyyy-mm-dd',
		formatNumbers = true,
		numberFormat = '#,##0.00'
	} = options;

	try {
		// Get column definitions
		const columns = columnDefs || gridApi.getAllDisplayedColumns();
		const visibleColumns = columns.filter((col: any) => {
			const colDef = col.getColDef ? col.getColDef() : col;
			return !colDef.hide;
		});

		// Get row data
		let rowData: any[] = [];
		if (onlySelected) {
			rowData = gridApi.getSelectedRows();
		} else {
			gridApi.forEachNodeAfterFilterAndSort((node) => {
				if (node.data) {
					rowData.push(node.data);
				}
			});
		}

		// Build data array
		const data: any[][] = [];

		// Add headers
		if (includeHeaders) {
			const headers = visibleColumns.map((col: any) => {
				const colDef = col.getColDef ? col.getColDef() : col;
				return colDef.headerName || colDef.field || '';
			});
			data.push(headers);
		}

		// Add rows
		rowData.forEach((row) => {
			const rowArray = visibleColumns.map((col: any) => {
				const colDef = col.getColDef ? col.getColDef() : col;
				const field = colDef.field;
				let value = field ? row[field] : null;

				// Apply value formatter if exists
				if (colDef.valueFormatter) {
					value = colDef.valueFormatter({ value, data: row, node: null, colDef, api: gridApi });
				}

				return value;
			});
			data.push(rowArray);
		});

		// Create worksheet
		const ws = XLSX.utils.aoa_to_sheet(data);

		// Apply column widths
		if (autoWidth) {
			const columnWidths = visibleColumns.map((col: any, index: number) => {
				let maxWidth = 10; // Minimum width

				// Check header width
				if (includeHeaders && data[0][index]) {
					maxWidth = Math.max(maxWidth, String(data[0][index]).length);
				}

				// Check data widths (sample first 100 rows for performance)
				const sampleSize = Math.min(100, data.length);
				for (let i = 1; i < sampleSize; i++) {
					if (data[i] && data[i][index]) {
						const cellWidth = String(data[i][index]).length;
						maxWidth = Math.max(maxWidth, cellWidth);
					}
				}

				// Cap at 50 characters
				return { wch: Math.min(maxWidth + 2, 50) };
			});

			ws['!cols'] = columnWidths;
		}

		// Apply styles
		if (styleHeaders && includeHeaders) {
			const range = XLSX.utils.decode_range(ws['!ref'] || 'A1');

			// Style header row
			for (let col = range.s.c; col <= range.e.c; col++) {
				const cellAddress = XLSX.utils.encode_cell({ r: 0, c: col });
				if (!ws[cellAddress]) continue;

				// Convert hex to RGB (remove #)
				const bgRgb = headerBgColor.replace('#', '');
				const fontRgb = headerFontColor.replace('#', '');

				ws[cellAddress].s = {
					font: {
						bold: headerFontWeight === 'bold',
						color: { rgb: fontRgb },
						size: 11,
						name: 'Calibri'
					},
					fill: {
						fgColor: { rgb: bgRgb }
					},
					alignment: {
						horizontal: 'center',
						vertical: 'center'
					},
					border: {
						top: { style: 'thin', color: { rgb: '000000' } },
						bottom: { style: 'thin', color: { rgb: '000000' } },
						left: { style: 'thin', color: { rgb: '000000' } },
						right: { style: 'thin', color: { rgb: '000000' } }
					}
				};
			}
		}

		// Apply number/date formatting
		if (formatNumbers || formatDates) {
			const range = XLSX.utils.decode_range(ws['!ref'] || 'A1');
			const startRow = includeHeaders ? 1 : 0;

			for (let row = startRow; row <= range.e.r; row++) {
				for (let col = range.s.c; col <= range.e.c; col++) {
					const cellAddress = XLSX.utils.encode_cell({ r: row, c: col });
					if (!ws[cellAddress]) continue;

					const cellValue = ws[cellAddress].v;

					// Format dates
					if (formatDates && cellValue instanceof Date) {
						ws[cellAddress].t = 'd';
						ws[cellAddress].z = dateFormat;
					}
					// Format numbers
					else if (formatNumbers && typeof cellValue === 'number' && !isNaN(cellValue)) {
						ws[cellAddress].t = 'n';
						ws[cellAddress].z = numberFormat;
					}
				}
			}
		}

		// Apply filters
		if (includeFilters && includeHeaders) {
			const range = XLSX.utils.decode_range(ws['!ref'] || 'A1');
			ws['!autofilter'] = { ref: XLSX.utils.encode_range(range) };
		}

		// Create workbook
		const wb = XLSX.utils.book_new();
		XLSX.utils.book_append_sheet(wb, ws, sheetName);

		// Write file
		XLSX.writeFile(wb, fileName);
	} catch (error) {
		console.error('Excel export failed:', error);
		throw new Error(`Failed to export to Excel: ${error}`);
	}
}

/**
 * Export multiple sheets to Excel
 */
export async function exportMultipleSheets(
	sheets: Array<{
		gridApi: GridApi;
		sheetName: string;
		options?: Omit<ExcelExportOptions, 'fileName' | 'sheetName'>;
	}>,
	fileName: string = 'export.xlsx'
): Promise<void> {
	try {
		const wb = XLSX.utils.book_new();

		for (const sheet of sheets) {
			const { gridApi, sheetName, options = {} } = sheet;

			// Get data (similar to exportToExcel but without file write)
			const columns = gridApi.getAllDisplayedColumns();
			const visibleColumns = columns.filter((col: any) => {
				const colDef = col.getColDef();
				return !colDef.hide;
			});

			let rowData: any[] = [];
			gridApi.forEachNodeAfterFilterAndSort((node) => {
				if (node.data) {
					rowData.push(node.data);
				}
			});

			const data: any[][] = [];

			// Headers
			if (options.includeHeaders !== false) {
				const headers = visibleColumns.map((col: any) => {
					const colDef = col.getColDef();
					return colDef.headerName || colDef.field || '';
				});
				data.push(headers);
			}

			// Rows
			rowData.forEach((row) => {
				const rowArray = visibleColumns.map((col: any) => {
					const colDef = col.getColDef();
					const field = colDef.field;
					return field ? row[field] : null;
				});
				data.push(rowArray);
			});

			// Create worksheet
			const ws = XLSX.utils.aoa_to_sheet(data);

			// Add to workbook
			XLSX.utils.book_append_sheet(wb, ws, sheetName);
		}

		// Write file
		XLSX.writeFile(wb, fileName);
	} catch (error) {
		console.error('Multi-sheet export failed:', error);
		throw new Error(`Failed to export multiple sheets: ${error}`);
	}
}

/**
 * Get Excel-compatible data from grid (without file export)
 */
export function getExcelData(
	gridApi: GridApi,
	options: Omit<ExcelExportOptions, 'fileName'> = {}
): any[][] {
	const { includeHeaders = true, onlySelected = false, columnDefs = null } = options;

	// Get columns
	const columns = columnDefs || gridApi.getAllDisplayedColumns();
	const visibleColumns = columns.filter((col: any) => {
		const colDef = col.getColDef ? col.getColDef() : col;
		return !colDef.hide;
	});

	// Get row data
	let rowData: any[] = [];
	if (onlySelected) {
		rowData = gridApi.getSelectedRows();
	} else {
		gridApi.forEachNodeAfterFilterAndSort((node) => {
			if (node.data) {
				rowData.push(node.data);
			}
		});
	}

	// Build data array
	const data: any[][] = [];

	// Add headers
	if (includeHeaders) {
		const headers = visibleColumns.map((col: any) => {
			const colDef = col.getColDef ? col.getColDef() : col;
			return colDef.headerName || colDef.field || '';
		});
		data.push(headers);
	}

	// Add rows
	rowData.forEach((row) => {
		const rowArray = visibleColumns.map((col: any) => {
			const colDef = col.getColDef ? col.getColDef() : col;
			const field = colDef.field;
			let value = field ? row[field] : null;

			// Apply value formatter if exists
			if (colDef.valueFormatter) {
				value = colDef.valueFormatter({ value, data: row, node: null, colDef, api: gridApi });
			}

			return value;
		});
		data.push(rowArray);
	});

	return data;
}
