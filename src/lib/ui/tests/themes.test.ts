/**
 * Test Suite: themes/presets.ts and themes/css-generator.ts
 *
 * Comprehensive tests for theme system.
 * Run with: npx vitest run src/lib/ui/tests/themes.test.ts
 */

import { describe, it, expect, beforeEach, afterEach, vi } from 'vitest';
import {
	// Presets
	themes,
	getTheme,
	getThemeNames,
	getLightThemes,
	getDarkThemes,
	getAutoTheme,
	createCustomTheme,
	lightColors,
	darkColors,
	defaultSpacing,
	compactSpacing,
	comfortableSpacing,
	defaultTypography
} from '../themes/presets';

import {
	// CSS Generator
	generateColorVariables,
	generateSpacingVariables,
	generateTypographyVariables,
	generateThemeVariables,
	generateAgGridVariables,
	getContainerStyles,
	getThemeClasses,
	generateScopedCSS
} from '../themes/css-generator';

import type { ThemePreset, ThemeColors } from '../core/types';

// ==================== Theme Presets Tests ====================

describe('Theme Presets', () => {
	describe('themes object', () => {
		it('should have all expected themes', () => {
			const expectedThemes = [
				'light', 'lightCompact', 'lightComfortable',
				'dark', 'darkCompact', 'darkComfortable',
				'blue', 'blueDark',
				'green', 'greenDark',
				'purple', 'purpleDark'
			];

			for (const themeName of expectedThemes) {
				expect(themes).toHaveProperty(themeName);
			}
		});

		it('should have correct structure for each theme', () => {
			for (const theme of Object.values(themes)) {
				expect(theme).toHaveProperty('name');
				expect(theme).toHaveProperty('displayName');
				expect(theme).toHaveProperty('isDark');
				expect(theme).toHaveProperty('colors');
				expect(theme).toHaveProperty('spacing');
				expect(theme).toHaveProperty('typography');
			}
		});
	});

	describe('getTheme', () => {
		it('should return correct theme by name', () => {
			const theme = getTheme('dark');

			expect(theme.name).toBe('dark');
			expect(theme.isDark).toBe(true);
		});

		it('should return light theme for invalid name', () => {
			const theme = getTheme('non-existent');

			expect(theme.name).toBe('light');
		});

		it('should return theme with all required properties', () => {
			const theme = getTheme('blue');

			expect(theme.colors.primary).toBeDefined();
			expect(theme.spacing.rowHeight).toBeDefined();
			expect(theme.typography.fontSize).toBeDefined();
		});
	});

	describe('getThemeNames', () => {
		it('should return array of theme names', () => {
			const names = getThemeNames();

			expect(Array.isArray(names)).toBe(true);
			expect(names).toContain('light');
			expect(names).toContain('dark');
			expect(names.length).toBe(12);
		});
	});

	describe('getLightThemes', () => {
		it('should return only light themes', () => {
			const lightThemes = getLightThemes();

			for (const theme of lightThemes) {
				expect(theme.isDark).toBe(false);
			}
		});

		it('should include expected light themes', () => {
			const lightThemes = getLightThemes();
			const names = lightThemes.map(t => t.name);

			expect(names).toContain('light');
			expect(names).toContain('blue');
			expect(names).toContain('green');
		});
	});

	describe('getDarkThemes', () => {
		it('should return only dark themes', () => {
			const darkThemes = getDarkThemes();

			for (const theme of darkThemes) {
				expect(theme.isDark).toBe(true);
			}
		});

		it('should include expected dark themes', () => {
			const darkThemes = getDarkThemes();
			const names = darkThemes.map(t => t.name);

			expect(names).toContain('dark');
			expect(names).toContain('blueDark');
			expect(names).toContain('greenDark');
		});
	});

	describe('getAutoTheme', () => {
		it('should return light theme when no window', () => {
			// In test environment, window.matchMedia may not exist
			const theme = getAutoTheme();

			expect(theme).toBeDefined();
			expect(theme.name).toBe('light');
		});

		it('should use custom theme names', () => {
			const theme = getAutoTheme('blue', 'blueDark');

			// Without window, should return light theme (blue)
			expect(theme.name).toBe('blue');
		});
	});

	describe('createCustomTheme', () => {
		it('should create custom theme from base', () => {
			const customTheme = createCustomTheme('light', {
				name: 'my-theme',
				displayName: 'My Theme'
			});

			expect(customTheme.name).toBe('my-theme');
			expect(customTheme.displayName).toBe('My Theme');
			expect(customTheme.isDark).toBe(false); // Inherited from light
		});

		it('should override colors', () => {
			const customTheme = createCustomTheme('light', {
				colors: {
					primary: '#ff0000'
				}
			});

			expect(customTheme.colors.primary).toBe('#ff0000');
			expect(customTheme.colors.background).toBe(lightColors.background); // Inherited
		});

		it('should override spacing', () => {
			const customTheme = createCustomTheme('light', {
				spacing: {
					rowHeight: 50
				}
			});

			expect(customTheme.spacing.rowHeight).toBe(50);
			expect(customTheme.spacing.headerHeight).toBe(defaultSpacing.headerHeight);
		});

		it('should use default name if not provided', () => {
			const customTheme = createCustomTheme('dark', {});

			expect(customTheme.name).toBe('custom_dark');
		});
	});
});

// ==================== Color Palettes Tests ====================

describe('Color Palettes', () => {
	describe('lightColors', () => {
		it('should have all required color properties', () => {
			const requiredProps = [
				'background', 'backgroundAlt', 'backgroundHover', 'backgroundSelected',
				'headerBackground', 'headerForeground', 'headerBorder',
				'foreground', 'foregroundSecondary', 'foregroundMuted',
				'border', 'borderLight',
				'primary', 'primaryLight', 'primaryDark',
				'success', 'warning', 'error', 'info',
				'treeLine', 'treeIcon', 'treeIconHover'
			];

			for (const prop of requiredProps) {
				expect(lightColors).toHaveProperty(prop);
				expect(typeof (lightColors as any)[prop]).toBe('string');
			}
		});

		it('should have valid hex color values', () => {
			const hexRegex = /^#[0-9A-Fa-f]{6}$/;

			expect(lightColors.background).toMatch(hexRegex);
			expect(lightColors.primary).toMatch(hexRegex);
		});
	});

	describe('darkColors', () => {
		it('should have darker background than light', () => {
			// Dark background should be a darker color (lower hex value)
			const lightBg = parseInt(lightColors.background.slice(1), 16);
			const darkBg = parseInt(darkColors.background.slice(1), 16);

			expect(darkBg).toBeLessThan(lightBg);
		});
	});
});

// ==================== Spacing Tests ====================

describe('Spacing Presets', () => {
	it('should have correct default spacing', () => {
		expect(defaultSpacing.rowHeight).toBe(36);
		expect(defaultSpacing.headerHeight).toBe(40);
		expect(defaultSpacing.cellPadding).toBe(8);
	});

	it('should have smaller compact spacing', () => {
		expect(compactSpacing.rowHeight).toBeLessThan(defaultSpacing.rowHeight);
		expect(compactSpacing.headerHeight).toBeLessThan(defaultSpacing.headerHeight);
	});

	it('should have larger comfortable spacing', () => {
		expect(comfortableSpacing.rowHeight).toBeGreaterThan(defaultSpacing.rowHeight);
		expect(comfortableSpacing.headerHeight).toBeGreaterThan(defaultSpacing.headerHeight);
	});
});

// ==================== CSS Generator Tests ====================

describe('CSS Generator', () => {
	describe('generateColorVariables', () => {
		it('should generate CSS variables for colors', () => {
			const css = generateColorVariables(lightColors);

			expect(css).toContain('--webui-background');
			expect(css).toContain('--webui-primary');
			expect(css).toContain('--webui-foreground');
		});

		it('should include actual color values', () => {
			const css = generateColorVariables(lightColors);

			expect(css).toContain(lightColors.background);
			expect(css).toContain(lightColors.primary);
		});

		it('should use custom prefix', () => {
			const css = generateColorVariables(lightColors, '--custom');

			expect(css).toContain('--custom-background');
			expect(css).not.toContain('--webui-');
		});
	});

	describe('generateSpacingVariables', () => {
		it('should generate CSS variables for spacing', () => {
			const css = generateSpacingVariables(defaultSpacing);

			expect(css).toContain('--webui-row-height');
			expect(css).toContain('--webui-header-height');
			expect(css).toContain('--webui-cell-padding');
		});

		it('should include px units', () => {
			const css = generateSpacingVariables(defaultSpacing);

			expect(css).toContain('36px'); // rowHeight
			expect(css).toContain('40px'); // headerHeight
		});
	});

	describe('generateTypographyVariables', () => {
		it('should generate CSS variables for typography', () => {
			const css = generateTypographyVariables(defaultTypography);

			expect(css).toContain('--webui-font-family');
			expect(css).toContain('--webui-font-size');
			expect(css).toContain('--webui-font-weight');
		});
	});

	describe('generateThemeVariables', () => {
		it('should generate all variables', () => {
			const theme = getTheme('light');
			const css = generateThemeVariables(theme);

			// Should include colors
			expect(css).toContain('--webui-background');

			// Should include spacing
			expect(css).toContain('--webui-row-height');

			// Should include typography
			expect(css).toContain('--webui-font-size');
		});
	});

	describe('generateAgGridVariables', () => {
		it('should generate AG Grid specific variables', () => {
			const css = generateAgGridVariables(lightColors);

			expect(css).toContain('--ag-background-color');
			expect(css).toContain('--ag-header-background-color');
			expect(css).toContain('--ag-selected-row-background-color');
			expect(css).toContain('--ag-foreground-color');
		});

		it('should map colors correctly', () => {
			const css = generateAgGridVariables(lightColors);

			expect(css).toContain(lightColors.background);
			expect(css).toContain(lightColors.headerBackground);
		});
	});

	describe('getContainerStyles', () => {
		it('should return style object', () => {
			const theme = getTheme('dark');
			const styles = getContainerStyles(theme);

			expect(typeof styles).toBe('object');
			expect(styles['--webui-background']).toBe(theme.colors.background);
			expect(styles['--webui-primary']).toBe(theme.colors.primary);
		});
	});

	describe('getThemeClasses', () => {
		it('should return base class', () => {
			const theme = getTheme('light');
			const classes = getThemeClasses(theme);

			expect(classes).toContain('webui-grid');
		});

		it('should add dark class for dark themes', () => {
			const theme = getTheme('dark');
			const classes = getThemeClasses(theme);

			expect(classes).toContain('webui-grid--dark');
		});

		it('should not add dark class for light themes', () => {
			const theme = getTheme('light');
			const classes = getThemeClasses(theme);

			expect(classes).not.toContain('webui-grid--dark');
		});

		it('should add theme name class', () => {
			const theme = getTheme('blue');
			const classes = getThemeClasses(theme);

			expect(classes).toContain('webui-grid--blue');
		});

		it('should use custom base class', () => {
			const theme = getTheme('light');
			const classes = getThemeClasses(theme, 'my-component');

			expect(classes).toContain('my-component');
			expect(classes).toContain('my-component--light');
		});
	});

	describe('generateScopedCSS', () => {
		it('should generate scoped CSS with component ID', () => {
			const theme = getTheme('light');
			const css = generateScopedCSS(theme, 'my-grid-123');

			expect(css).toContain('#my-grid-123');
			expect(css).toContain('#my-grid-123 .webui-grid-header');
			expect(css).toContain('#my-grid-123 .webui-grid-row');
		});

		it('should include all theme values', () => {
			const theme = getTheme('dark');
			const css = generateScopedCSS(theme, 'test');

			expect(css).toContain(theme.colors.background);
			expect(css).toContain(`${theme.spacing.rowHeight}px`);
			expect(css).toContain(theme.typography.fontFamily);
		});

		it('should include hover and selected styles', () => {
			const theme = getTheme('light');
			const css = generateScopedCSS(theme, 'test');

			expect(css).toContain(':hover');
			expect(css).toContain('.selected');
		});

		it('should include focus styles', () => {
			const theme = getTheme('light');
			const css = generateScopedCSS(theme, 'test');

			expect(css).toContain(':focus-visible');
		});
	});
});

// ==================== Integration Tests ====================

describe('Theme Integration', () => {
	it('should work end-to-end: get theme -> generate CSS', () => {
		const theme = getTheme('blueDark');
		const css = generateThemeVariables(theme);
		const agCss = generateAgGridVariables(theme.colors);

		// CSS should be valid (not empty, has expected content)
		expect(css.length).toBeGreaterThan(100);
		expect(agCss.length).toBeGreaterThan(100);

		// Should reference theme values
		expect(css).toContain(theme.colors.primary);
		expect(agCss).toContain(theme.colors.headerBackground);
	});

	it('should allow customization workflow', () => {
		// Create custom theme
		const custom = createCustomTheme('green', {
			name: 'hbc-brand',
			colors: {
				primary: '#00875A',
				success: '#00875A'
			}
		});

		// Generate CSS
		const css = generateThemeVariables(custom);

		// Should use custom colors
		expect(css).toContain('#00875A');

		// Should still have inherited colors
		expect(css).toContain(custom.colors.background);
	});
});
