/**
 * WebUI Shared Library - CSS Variable Generator
 *
 * Generates CSS custom properties from theme presets for dynamic theming.
 * Supports both AG Grid and custom tree components.
 *
 * @version 1.0.0
 */

import type { ThemePreset, ThemeColors, ThemeSpacing, ThemeTypography } from '../core/types';

// ==================== CSS Variable Generation ====================

/**
 * Generate CSS variables from theme colors
 *
 * @param colors - Theme color configuration
 * @param prefix - CSS variable prefix
 * @returns CSS variable declarations
 */
export function generateColorVariables(
	colors: ThemeColors,
	prefix: string = '--webui'
): string {
	return `
		${prefix}-background: ${colors.background};
		${prefix}-background-alt: ${colors.backgroundAlt};
		${prefix}-background-hover: ${colors.backgroundHover};
		${prefix}-background-selected: ${colors.backgroundSelected};

		${prefix}-header-background: ${colors.headerBackground};
		${prefix}-header-foreground: ${colors.headerForeground};
		${prefix}-header-border: ${colors.headerBorder};

		${prefix}-foreground: ${colors.foreground};
		${prefix}-foreground-secondary: ${colors.foregroundSecondary};
		${prefix}-foreground-muted: ${colors.foregroundMuted};

		${prefix}-border: ${colors.border};
		${prefix}-border-light: ${colors.borderLight};

		${prefix}-primary: ${colors.primary};
		${prefix}-primary-light: ${colors.primaryLight};
		${prefix}-primary-dark: ${colors.primaryDark};

		${prefix}-success: ${colors.success};
		${prefix}-warning: ${colors.warning};
		${prefix}-error: ${colors.error};
		${prefix}-info: ${colors.info};

		${prefix}-tree-line: ${colors.treeLine};
		${prefix}-tree-icon: ${colors.treeIcon};
		${prefix}-tree-icon-hover: ${colors.treeIconHover};
	`.trim();
}

/**
 * Generate CSS variables from theme spacing
 *
 * @param spacing - Theme spacing configuration
 * @param prefix - CSS variable prefix
 * @returns CSS variable declarations
 */
export function generateSpacingVariables(
	spacing: ThemeSpacing,
	prefix: string = '--webui'
): string {
	return `
		${prefix}-grid-size: ${spacing.gridSize}px;
		${prefix}-row-height: ${spacing.rowHeight}px;
		${prefix}-header-height: ${spacing.headerHeight}px;
		${prefix}-cell-padding: ${spacing.cellPadding}px;
		${prefix}-icon-size: ${spacing.iconSize}px;
		${prefix}-indent-size: ${spacing.indentSize}px;
	`.trim();
}

/**
 * Generate CSS variables from theme typography
 *
 * @param typography - Theme typography configuration
 * @param prefix - CSS variable prefix
 * @returns CSS variable declarations
 */
export function generateTypographyVariables(
	typography: ThemeTypography,
	prefix: string = '--webui'
): string {
	return `
		${prefix}-font-family: ${typography.fontFamily};
		${prefix}-font-size: ${typography.fontSize}px;
		${prefix}-font-size-small: ${typography.fontSizeSmall}px;
		${prefix}-font-size-large: ${typography.fontSizeLarge}px;
		${prefix}-font-weight: ${typography.fontWeight};
		${prefix}-font-weight-bold: ${typography.fontWeightBold};
		${prefix}-line-height: ${typography.lineHeight};
	`.trim();
}

/**
 * Generate all CSS variables from a theme preset
 *
 * @param theme - Theme preset
 * @param prefix - CSS variable prefix
 * @returns Complete CSS variable declarations
 */
export function generateThemeVariables(
	theme: ThemePreset,
	prefix: string = '--webui'
): string {
	return `
		${generateColorVariables(theme.colors, prefix)}
		${generateSpacingVariables(theme.spacing, prefix)}
		${generateTypographyVariables(theme.typography, prefix)}
	`.trim();
}

// ==================== AG Grid Variable Mapping ====================

/**
 * Generate AG Grid theme variables from WebUI theme
 *
 * @param colors - Theme color configuration
 * @returns AG Grid CSS variable declarations
 */
export function generateAgGridVariables(colors: ThemeColors): string {
	return `
		--ag-background-color: ${colors.background};
		--ag-header-background-color: ${colors.headerBackground};
		--ag-header-foreground-color: ${colors.headerForeground};
		--ag-odd-row-background-color: ${colors.backgroundAlt};
		--ag-row-hover-color: ${colors.backgroundHover};
		--ag-selected-row-background-color: ${colors.backgroundSelected};
		--ag-foreground-color: ${colors.foreground};
		--ag-secondary-foreground-color: ${colors.foregroundSecondary};
		--ag-border-color: ${colors.border};
		--ag-header-cell-hover-background-color: ${colors.backgroundHover};
		--ag-cell-horizontal-border: solid 1px ${colors.borderLight};
		--ag-range-selection-border-color: ${colors.primary};
		--ag-range-selection-background-color: ${colors.primaryLight}30;
	`.trim();
}

// ==================== Style Injection ====================

const STYLE_ID = 'webui-theme-variables';

/**
 * Inject theme variables into document head
 *
 * @param theme - Theme preset to apply
 * @param selector - CSS selector for variables scope
 */
export function injectThemeVariables(
	theme: ThemePreset,
	selector: string = ':root'
): void {
	if (typeof document === 'undefined') return;

	// Remove existing style
	const existing = document.getElementById(STYLE_ID);
	if (existing) {
		existing.remove();
	}

	// Create new style element
	const style = document.createElement('style');
	style.id = STYLE_ID;
	style.textContent = `
		${selector} {
			${generateThemeVariables(theme)}
		}

		${selector} .ag-theme-quartz,
		${selector} .ag-theme-quartz-dark {
			${generateAgGridVariables(theme.colors)}
		}
	`;

	document.head.appendChild(style);
}

/**
 * Remove injected theme variables
 */
export function removeThemeVariables(): void {
	if (typeof document === 'undefined') return;

	const existing = document.getElementById(STYLE_ID);
	if (existing) {
		existing.remove();
	}
}

// ==================== Inline Style Generation ====================

/**
 * Generate inline style object for a container element
 *
 * @param theme - Theme preset
 * @returns Style object for Svelte style directive
 */
export function getContainerStyles(theme: ThemePreset): Record<string, string> {
	return {
		'--webui-background': theme.colors.background,
		'--webui-foreground': theme.colors.foreground,
		'--webui-primary': theme.colors.primary,
		'--webui-border': theme.colors.border,
		'--webui-row-height': `${theme.spacing.rowHeight}px`,
		'--webui-font-size': `${theme.typography.fontSize}px`
	};
}

/**
 * Generate CSS class string for theme
 *
 * @param theme - Theme preset
 * @param baseClass - Base class name
 * @returns CSS class string
 */
export function getThemeClasses(
	theme: ThemePreset,
	baseClass: string = 'webui-grid'
): string {
	const classes = [baseClass];

	if (theme.isDark) {
		classes.push(`${baseClass}--dark`);
	}

	classes.push(`${baseClass}--${theme.name}`);

	return classes.join(' ');
}

// ==================== Scoped CSS Generation ====================

/**
 * Generate complete CSS for a grid component with theme
 *
 * @param theme - Theme preset
 * @param componentId - Unique component ID for scoping
 * @returns Complete CSS string
 */
export function generateScopedCSS(
	theme: ThemePreset,
	componentId: string
): string {
	const c = theme.colors;
	const s = theme.spacing;
	const t = theme.typography;

	return `
		#${componentId} {
			/* Variables */
			${generateThemeVariables(theme)}

			/* Base styles */
			font-family: ${t.fontFamily};
			font-size: ${t.fontSize}px;
			line-height: ${t.lineHeight};
			color: ${c.foreground};
			background: ${c.background};
		}

		#${componentId} .webui-grid-header {
			background: ${c.headerBackground};
			color: ${c.headerForeground};
			border-bottom: 1px solid ${c.headerBorder};
			height: ${s.headerHeight}px;
			font-weight: ${t.fontWeightBold};
		}

		#${componentId} .webui-grid-row {
			height: ${s.rowHeight}px;
			border-bottom: 1px solid ${c.borderLight};
		}

		#${componentId} .webui-grid-row:hover {
			background: ${c.backgroundHover};
		}

		#${componentId} .webui-grid-row.selected {
			background: ${c.backgroundSelected};
		}

		#${componentId} .webui-grid-row:nth-child(odd) {
			background: ${c.backgroundAlt};
		}

		#${componentId} .webui-grid-cell {
			padding: 0 ${s.cellPadding}px;
		}

		#${componentId} .webui-tree-icon {
			width: ${s.iconSize}px;
			height: ${s.iconSize}px;
			color: ${c.treeIcon};
		}

		#${componentId} .webui-tree-icon:hover {
			color: ${c.treeIconHover};
		}

		#${componentId} .webui-tree-line {
			border-color: ${c.treeLine};
		}

		#${componentId} .webui-tree-indent {
			width: ${s.indentSize}px;
		}

		/* Focus styles */
		#${componentId} .webui-grid-row:focus-visible,
		#${componentId} .webui-grid-cell:focus-visible {
			outline: 2px solid ${c.primary};
			outline-offset: -2px;
		}

		/* Status colors */
		#${componentId} .status-success { color: ${c.success}; }
		#${componentId} .status-warning { color: ${c.warning}; }
		#${componentId} .status-error { color: ${c.error}; }
		#${componentId} .status-info { color: ${c.info}; }
	`;
}
