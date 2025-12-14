import typography from '@tailwindcss/typography';
import containerQueries from '@tailwindcss/container-queries';

/** @type {import('tailwindcss').Config} */
export default {
	darkMode: 'class',
	content: ['./src/**/*.{html,js,svelte,ts}'],
	theme: {
		extend: {
			screens: {
				'3xl': '1920px' // 4K and ultra-wide monitors
			},
			colors: {
				gray: {
					50: 'var(--color-gray-50, #fafafa)',
					100: 'var(--color-gray-100, #f4f4f5)',
					200: 'var(--color-gray-200, #e4e4e7)',
					300: 'var(--color-gray-300, #d4d4d8)',
					400: 'var(--color-gray-400, #a1a1aa)',
					500: 'var(--color-gray-500, #71717a)',
					600: 'var(--color-gray-600, #52525b)',
					700: 'var(--color-gray-700, #3f3f46)',
					800: 'var(--color-gray-800, #27272a)',
					850: 'var(--color-gray-850, #1f1f23)',
					900: 'var(--color-gray-900, #18181b)',
					950: 'var(--color-gray-950, #0f0f12)'
				},
				primary: {
					50: '#fdf4ff',
					100: '#fae8ff',
					200: '#f5d0fe',
					300: '#f0abfc',
					400: '#e879f9',
					500: '#d946ef',
					600: '#c026d3',
					700: '#a21caf',
					800: '#86198f',
					900: '#701a75'
				},
				claude: {
					light: {
						bg: {
							primary: '#FFFFFF',
							secondary: '#F8F7F5',
							tertiary: '#F0EDE8',
							accent: '#FFF9F0'
						},
						text: {
							primary: '#1A1818',
							secondary: '#5C5856',
							tertiary: '#8B8785',
							inverse: '#FFFFFF'
						},
						border: {
							light: '#E8E4DF',
							medium: '#D4CDC5',
							dark: '#B8AFA5'
						},
						accent: {
							primary: '#D97706',
							secondary: '#EA580C',
							tertiary: '#92400E'
						}
					},
					dark: {
						bg: {
							primary: '#1A1818',
							secondary: '#2B2725',
							tertiary: '#3A3530',
							accent: '#2D2419'
						},
						text: {
							primary: '#F8F7F5',
							secondary: '#C9C5C0',
							tertiary: '#9B9590',
							inverse: '#1A1818'
						},
						border: {
							light: '#3A3530',
							medium: '#4A443D',
							dark: '#5C5451'
						},
						accent: {
							primary: '#F59E0B',
							secondary: '#FB923C',
							tertiary: '#FBBF24'
						}
					}
				}
			},
			typography: {
				DEFAULT: {
					css: {
						pre: false,
						code: false,
						'pre code': false,
						'code::before': false,
						'code::after': false
					}
				}
			},
			padding: {
				'safe-bottom': 'env(safe-area-inset-bottom)'
			},
			transitionProperty: {
				width: 'width'
			}
		}
	},
	plugins: [typography, containerQueries]
};
