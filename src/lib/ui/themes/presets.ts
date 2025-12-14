/**
 * WebUI Shared Library - Theme Presets
 *
 * Pre-built theme configurations for grid and tree components.
 * Includes light and dark modes with customizable color palettes.
 *
 * @version 1.0.0
 */

import type { ThemePreset, ThemeColors, ThemeSpacing, ThemeTypography } from '../core/types';

// ==================== Default Spacing & Typography ====================

export const defaultSpacing: ThemeSpacing = {
	gridSize: 4,
	rowHeight: 36,
	headerHeight: 40,
	cellPadding: 8,
	iconSize: 16,
	indentSize: 20
};

export const compactSpacing: ThemeSpacing = {
	gridSize: 2,
	rowHeight: 28,
	headerHeight: 32,
	cellPadding: 4,
	iconSize: 14,
	indentSize: 16
};

export const comfortableSpacing: ThemeSpacing = {
	gridSize: 6,
	rowHeight: 44,
	headerHeight: 48,
	cellPadding: 12,
	iconSize: 18,
	indentSize: 24
};

export const defaultTypography: ThemeTypography = {
	fontFamily: '-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif',
	fontSize: 13,
	fontSizeSmall: 11,
	fontSizeLarge: 15,
	fontWeight: 400,
	fontWeightBold: 600,
	lineHeight: 1.5
};

// ==================== Light Theme Colors ====================

export const lightColors: ThemeColors = {
	// Background
	background: '#ffffff',
	backgroundAlt: '#fafafa',
	backgroundHover: '#f3f4f6',
	backgroundSelected: '#dbeafe',

	// Header
	headerBackground: '#f3f4f6',
	headerForeground: '#111827',
	headerBorder: '#e5e7eb',

	// Text
	foreground: '#111827',
	foregroundSecondary: '#6b7280',
	foregroundMuted: '#9ca3af',

	// Border
	border: '#e5e7eb',
	borderLight: '#f3f4f6',

	// Accent
	primary: '#3b82f6',
	primaryLight: '#93c5fd',
	primaryDark: '#1d4ed8',

	// Status
	success: '#10b981',
	warning: '#f59e0b',
	error: '#ef4444',
	info: '#06b6d4',

	// Tree
	treeLine: '#d1d5db',
	treeIcon: '#6b7280',
	treeIconHover: '#3b82f6'
};

// ==================== Dark Theme Colors ====================

export const darkColors: ThemeColors = {
	// Background
	background: '#1f2937',
	backgroundAlt: '#111827',
	backgroundHover: '#374151',
	backgroundSelected: '#1e3a5f',

	// Header
	headerBackground: '#374151',
	headerForeground: '#f9fafb',
	headerBorder: '#4b5563',

	// Text
	foreground: '#f9fafb',
	foregroundSecondary: '#9ca3af',
	foregroundMuted: '#6b7280',

	// Border
	border: '#4b5563',
	borderLight: '#374151',

	// Accent
	primary: '#60a5fa',
	primaryLight: '#93c5fd',
	primaryDark: '#2563eb',

	// Status
	success: '#34d399',
	warning: '#fbbf24',
	error: '#f87171',
	info: '#22d3ee',

	// Tree
	treeLine: '#4b5563',
	treeIcon: '#9ca3af',
	treeIconHover: '#60a5fa'
};

// ==================== Blue Theme Colors ====================

export const blueColors: ThemeColors = {
	...lightColors,
	primary: '#2563eb',
	primaryLight: '#60a5fa',
	primaryDark: '#1e40af',
	backgroundSelected: '#dbeafe',
	headerBackground: '#eff6ff',
	treeIconHover: '#2563eb'
};

export const blueDarkColors: ThemeColors = {
	...darkColors,
	primary: '#3b82f6',
	primaryLight: '#60a5fa',
	primaryDark: '#1d4ed8',
	backgroundSelected: '#1e3a5f',
	headerBackground: '#1e3a5f',
	treeIconHover: '#3b82f6'
};

// ==================== Green Theme Colors ====================

export const greenColors: ThemeColors = {
	...lightColors,
	primary: '#059669',
	primaryLight: '#34d399',
	primaryDark: '#047857',
	backgroundSelected: '#d1fae5',
	headerBackground: '#ecfdf5',
	treeIconHover: '#059669'
};

export const greenDarkColors: ThemeColors = {
	...darkColors,
	primary: '#10b981',
	primaryLight: '#34d399',
	primaryDark: '#059669',
	backgroundSelected: '#064e3b',
	headerBackground: '#064e3b',
	treeIconHover: '#10b981'
};

// ==================== Purple Theme Colors ====================

export const purpleColors: ThemeColors = {
	...lightColors,
	primary: '#7c3aed',
	primaryLight: '#a78bfa',
	primaryDark: '#5b21b6',
	backgroundSelected: '#ede9fe',
	headerBackground: '#f5f3ff',
	treeIconHover: '#7c3aed'
};

export const purpleDarkColors: ThemeColors = {
	...darkColors,
	primary: '#8b5cf6',
	primaryLight: '#a78bfa',
	primaryDark: '#6d28d9',
	backgroundSelected: '#4c1d95',
	headerBackground: '#4c1d95',
	treeIconHover: '#8b5cf6'
};

// ==================== Theme Presets ====================

export const themes: Record<string, ThemePreset> = {
	// Light themes
	light: {
		name: 'light',
		displayName: 'Light',
		isDark: false,
		colors: lightColors,
		spacing: defaultSpacing,
		typography: defaultTypography
	},
	lightCompact: {
		name: 'lightCompact',
		displayName: 'Light Compact',
		isDark: false,
		colors: lightColors,
		spacing: compactSpacing,
		typography: defaultTypography
	},
	lightComfortable: {
		name: 'lightComfortable',
		displayName: 'Light Comfortable',
		isDark: false,
		colors: lightColors,
		spacing: comfortableSpacing,
		typography: defaultTypography
	},

	// Dark themes
	dark: {
		name: 'dark',
		displayName: 'Dark',
		isDark: true,
		colors: darkColors,
		spacing: defaultSpacing,
		typography: defaultTypography
	},
	darkCompact: {
		name: 'darkCompact',
		displayName: 'Dark Compact',
		isDark: true,
		colors: darkColors,
		spacing: compactSpacing,
		typography: defaultTypography
	},
	darkComfortable: {
		name: 'darkComfortable',
		displayName: 'Dark Comfortable',
		isDark: true,
		colors: darkColors,
		spacing: comfortableSpacing,
		typography: defaultTypography
	},

	// Blue themes
	blue: {
		name: 'blue',
		displayName: 'Blue',
		isDark: false,
		colors: blueColors,
		spacing: defaultSpacing,
		typography: defaultTypography
	},
	blueDark: {
		name: 'blueDark',
		displayName: 'Blue Dark',
		isDark: true,
		colors: blueDarkColors,
		spacing: defaultSpacing,
		typography: defaultTypography
	},

	// Green themes
	green: {
		name: 'green',
		displayName: 'Green',
		isDark: false,
		colors: greenColors,
		spacing: defaultSpacing,
		typography: defaultTypography
	},
	greenDark: {
		name: 'greenDark',
		displayName: 'Green Dark',
		isDark: true,
		colors: greenDarkColors,
		spacing: defaultSpacing,
		typography: defaultTypography
	},

	// Purple themes
	purple: {
		name: 'purple',
		displayName: 'Purple',
		isDark: false,
		colors: purpleColors,
		spacing: defaultSpacing,
		typography: defaultTypography
	},
	purpleDark: {
		name: 'purpleDark',
		displayName: 'Purple Dark',
		isDark: true,
		colors: purpleDarkColors,
		spacing: defaultSpacing,
		typography: defaultTypography
	}
};

// ==================== Theme Utilities ====================

/**
 * Get a theme by name
 *
 * @param name - Theme name
 * @returns Theme preset or default light theme
 */
export function getTheme(name: string): ThemePreset {
	return themes[name] || themes.light;
}

/**
 * Get all available theme names
 *
 * @returns Array of theme names
 */
export function getThemeNames(): string[] {
	return Object.keys(themes);
}

/**
 * Get light themes only
 *
 * @returns Array of light theme presets
 */
export function getLightThemes(): ThemePreset[] {
	return Object.values(themes).filter((t) => !t.isDark);
}

/**
 * Get dark themes only
 *
 * @returns Array of dark theme presets
 */
export function getDarkThemes(): ThemePreset[] {
	return Object.values(themes).filter((t) => t.isDark);
}

/**
 * Auto-select theme based on system preference
 *
 * @param lightTheme - Theme to use for light mode
 * @param darkTheme - Theme to use for dark mode
 * @returns Selected theme
 */
export function getAutoTheme(
	lightTheme: string = 'light',
	darkTheme: string = 'dark'
): ThemePreset {
	if (typeof window !== 'undefined') {
		const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
		return prefersDark ? getTheme(darkTheme) : getTheme(lightTheme);
	}
	return getTheme(lightTheme);
}

/**
 * Create custom theme from base
 *
 * @param baseName - Base theme name
 * @param overrides - Partial overrides
 * @returns Custom theme preset
 */
export function createCustomTheme(
	baseName: string,
	overrides: {
		name?: string;
		displayName?: string;
		colors?: Partial<ThemeColors>;
		spacing?: Partial<ThemeSpacing>;
		typography?: Partial<ThemeTypography>;
	}
): ThemePreset {
	const base = getTheme(baseName);

	return {
		name: overrides.name || `custom_${baseName}`,
		displayName: overrides.displayName || `Custom ${base.displayName}`,
		isDark: base.isDark,
		colors: { ...base.colors, ...overrides.colors },
		spacing: { ...base.spacing, ...overrides.spacing },
		typography: { ...base.typography, ...overrides.typography }
	};
}
