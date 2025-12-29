/**
 * Pure JavaScript Cell Renderers for AG Grid Community Edition
 *
 * These are function-based renderers that return HTML strings,
 * compatible with AG Grid Community (no ag-grid-svelte needed).
 *
 * @author HBC AI Team
 * @version 1.0.0
 */
import type { ICellRendererParams, ICellRendererComp } from 'ag-grid-community';

// ==================== Types ====================

type ColorType = 'success' | 'warning' | 'error' | 'info' | 'neutral' | 'primary';
type VariantType = 'filled' | 'outlined' | 'soft';
type SizeType = 'xs' | 'sm' | 'md';

interface ColorDef {
	bg: string;
	text: string;
	border: string;
	dot: string;
}

// ==================== Color Definitions ====================

const colors: Record<ColorType, ColorDef> = {
	success: { bg: 'rgba(16, 185, 129, 0.1)', text: '#059669', border: '#10B981', dot: '#10B981' },
	warning: { bg: 'rgba(245, 158, 11, 0.1)', text: '#D97706', border: '#F59E0B', dot: '#F59E0B' },
	error: { bg: 'rgba(239, 68, 68, 0.1)', text: '#DC2626', border: '#EF4444', dot: '#EF4444' },
	info: { bg: 'rgba(59, 130, 246, 0.1)', text: '#2563EB', border: '#3B82F6', dot: '#3B82F6' },
	neutral: { bg: 'rgba(107, 114, 128, 0.1)', text: '#4B5563', border: '#9CA3AF', dot: '#9CA3AF' },
	primary: { bg: 'rgba(217, 119, 6, 0.1)', text: '#B45309', border: '#D97706', dot: '#D97706' }
};

const sizes: Record<SizeType, { fontSize: string; padding: string; height: string }> = {
	xs: { fontSize: '10px', padding: '2px 6px', height: '18px' },
	sm: { fontSize: '11px', padding: '3px 8px', height: '22px' },
	md: { fontSize: '12px', padding: '4px 10px', height: '26px' }
};

// ==================== Helper Functions ====================

function escapeHtml(text: string): string {
	const div = document.createElement('div');
	div.textContent = text;
	return div.innerHTML;
}

function getVariantStyle(variant: VariantType, colorDef: ColorDef): string {
	switch (variant) {
		case 'filled':
			return `background: ${colorDef.border}; color: white;`;
		case 'outlined':
			return `background: transparent; color: ${colorDef.text}; border: 1px solid ${colorDef.border};`;
		case 'soft':
		default:
			return `background: ${colorDef.bg}; color: ${colorDef.text};`;
	}
}

function generateInitials(name: string): string {
	if (!name) return '?';
	const parts = name.split(' ').filter(Boolean);
	if (parts.length === 1) return parts[0].charAt(0).toUpperCase();
	return (parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase();
}

function stringToColor(str: string): string {
	let hash = 0;
	for (let i = 0; i < str.length; i++) {
		hash = str.charCodeAt(i) + ((hash << 5) - hash);
	}
	const colors = ['#D97706', '#059669', '#2563EB', '#DC2626', '#7C3AED', '#0891B2', '#CA8A04'];
	return colors[Math.abs(hash) % colors.length];
}

// ==================== Badge Renderer ====================

export interface BadgeRendererParams {
	colorMap?: Record<string, ColorType>;
	variant?: VariantType;
	size?: SizeType;
	dot?: boolean;
	icon?: string;
}

export function BadgeRenderer(params: ICellRendererParams & BadgeRendererParams): string {
	const value = params.value ?? '';
	if (!value) return '';

	const displayValue = String(value);
	const colorMap = params.colorMap ?? { default: 'neutral' };
	const variant = params.variant ?? 'soft';
	const size = params.size ?? 'sm';
	const showDot = params.dot ?? false;
	const icon = params.icon;

	const colorKey = (colorMap[displayValue] ?? colorMap['default'] ?? 'neutral') as ColorType;
	const colorDef = colors[colorKey] || colors.neutral;
	const sizeDef = sizes[size] || sizes.sm;
	const variantStyle = getVariantStyle(variant, colorDef);

	let html = `<span style="display: inline-flex; align-items: center; justify-content: center; gap: 5px; border-radius: 9999px; font-weight: 500; white-space: nowrap; line-height: 1; ${variantStyle} font-size: ${sizeDef.fontSize}; padding: ${sizeDef.padding}; height: ${sizeDef.height};">`;

	if (showDot) {
		html += `<span style="width: 6px; height: 6px; border-radius: 50%; background: ${colorDef.dot};"></span>`;
	}

	if (icon) {
		html += `<span style="font-size: 1em; line-height: 1;">${escapeHtml(icon)}</span>`;
	}

	html += `<span style="line-height: 1;">${escapeHtml(displayValue)}</span></span>`;

	return html;
}

// ==================== Avatar Renderer ====================

export interface AvatarRendererParams {
	nameField?: string;
	emailField?: string;
	avatarField?: string;
	showName?: boolean;
	showEmail?: boolean;
	size?: number;
}

export function AvatarRenderer(params: ICellRendererParams & AvatarRendererParams): string {
	const data = params.data;
	if (!data) return '';

	const nameField = params.nameField ?? 'name';
	const emailField = params.emailField ?? 'email';
	const avatarField = params.avatarField ?? 'avatar';
	const showName = params.showName ?? true;
	const showEmail = params.showEmail ?? false;
	const size = params.size ?? 36;

	const name = data[nameField] ?? '';
	const email = data[emailField] ?? '';
	const avatar = data[avatarField];

	const initials = generateInitials(name);
	const bgColor = stringToColor(name);

	let avatarHtml: string;
	if (avatar) {
		avatarHtml = `<img src="${escapeHtml(avatar)}" alt="${escapeHtml(name)}" style="width: ${size}px; height: ${size}px; border-radius: 50%; object-fit: cover;" />`;
	} else {
		avatarHtml = `<div style="width: ${size}px; height: ${size}px; border-radius: 50%; background: ${bgColor}; color: white; display: flex; align-items: center; justify-content: center; font-weight: 600; font-size: ${size * 0.4}px;">${initials}</div>`;
	}

	let textHtml = '';
	if (showName || showEmail) {
		textHtml = '<div style="display: flex; flex-direction: column; gap: 2px; overflow: hidden;">';
		if (showName && name) {
			textHtml += `<span style="font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${escapeHtml(name)}</span>`;
		}
		if (showEmail && email) {
			textHtml += `<span style="font-size: 12px; color: #6B7280; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${escapeHtml(email)}</span>`;
		}
		textHtml += '</div>';
	}

	return `<div style="display: flex; align-items: center; gap: 10px; height: 100%; padding: 4px 0;">${avatarHtml}${textHtml}</div>`;
}

// ==================== Progress Renderer ====================

export interface ProgressRendererParams {
	type?: 'bar' | 'circle';
	showValue?: boolean;
	height?: number;
	colorThresholds?: Array<{ value: number; color: string }>;
}

export function ProgressRenderer(params: ICellRendererParams & ProgressRendererParams): string {
	const value = Number(params.value) || 0;
	const type = params.type ?? 'bar';
	const showValue = params.showValue ?? true;
	const height = params.height ?? 8;

	const colorThresholds = params.colorThresholds ?? [
		{ value: 40, color: '#EF4444' },
		{ value: 70, color: '#F59E0B' },
		{ value: 100, color: '#10B981' }
	];

	let color = '#10B981';
	for (const threshold of colorThresholds) {
		if (value <= threshold.value) {
			color = threshold.color;
			break;
		}
	}

	if (type === 'bar') {
		return `
			<div style="display: flex; align-items: center; gap: 8px; height: 100%;">
				<div style="flex: 1; height: ${height}px; background: #E5E7EB; border-radius: ${height / 2}px; overflow: hidden;">
					<div style="height: 100%; width: ${Math.min(value, 100)}%; background: ${color}; border-radius: ${height / 2}px; transition: width 0.3s ease;"></div>
				</div>
				${showValue ? `<span style="min-width: 36px; text-align: right; font-size: 12px; color: #6B7280;">${value}%</span>` : ''}
			</div>
		`;
	}

	// Circle progress
	const radius = 16;
	const circumference = 2 * Math.PI * radius;
	const offset = circumference - (value / 100) * circumference;

	return `
		<div style="display: flex; align-items: center; justify-content: center; height: 100%;">
			<svg width="40" height="40" viewBox="0 0 40 40">
				<circle cx="20" cy="20" r="${radius}" fill="none" stroke="#E5E7EB" stroke-width="4"/>
				<circle cx="20" cy="20" r="${radius}" fill="none" stroke="${color}" stroke-width="4"
					stroke-dasharray="${circumference}" stroke-dashoffset="${offset}"
					transform="rotate(-90 20 20)" style="transition: stroke-dashoffset 0.3s ease;"/>
				${showValue ? `<text x="20" y="20" text-anchor="middle" dominant-baseline="middle" font-size="10" fill="#374151">${value}%</text>` : ''}
			</svg>
		</div>
	`;
}

// ==================== Rating Renderer ====================

export interface RatingRendererParams {
	maxStars?: number;
	color?: string;
	size?: number;
	showValue?: boolean;
}

export function RatingRenderer(params: ICellRendererParams & RatingRendererParams): string {
	const value = Number(params.value) || 0;
	const maxStars = params.maxStars ?? 5;
	const color = params.color ?? '#D97706';
	const size = params.size ?? 16;
	const showValue = params.showValue ?? false;

	let starsHtml = '';
	for (let i = 1; i <= maxStars; i++) {
		if (i <= Math.floor(value)) {
			// Full star
			starsHtml += `<span style="color: ${color}; font-size: ${size}px;">★</span>`;
		} else if (i - 0.5 <= value) {
			// Half star (approximate with full)
			starsHtml += `<span style="color: ${color}; font-size: ${size}px; opacity: 0.5;">★</span>`;
		} else {
			// Empty star
			starsHtml += `<span style="color: #D1D5DB; font-size: ${size}px;">★</span>`;
		}
	}

	return `
		<div style="display: flex; align-items: center; gap: 4px; height: 100%;">
			<span style="display: flex; gap: 1px;">${starsHtml}</span>
			${showValue ? `<span style="font-size: 12px; color: #6B7280; margin-left: 4px;">${value.toFixed(1)}</span>` : ''}
		</div>
	`;
}

// ==================== Currency Renderer ====================

export interface CurrencyRendererParams {
	currency?: string;
	locale?: string;
	colorPositive?: boolean;
	colorNegative?: boolean;
}

export function CurrencyRenderer(params: ICellRendererParams & CurrencyRendererParams): string {
	const value = Number(params.value);
	if (isNaN(value)) return '';

	const currency = params.currency ?? 'USD';
	const locale = params.locale ?? 'en-US';
	const colorPositive = params.colorPositive ?? false;
	const colorNegative = params.colorNegative ?? true;

	const formatted = new Intl.NumberFormat(locale, {
		style: 'currency',
		currency: currency
	}).format(value);

	let color = 'inherit';
	if (value > 0 && colorPositive) color = '#059669';
	if (value < 0 && colorNegative) color = '#DC2626';

	return `<span style="color: ${color}; font-variant-numeric: tabular-nums;">${formatted}</span>`;
}

// ==================== Date Renderer ====================

export interface DateRendererParams {
	format?: string;
	locale?: string;
	relative?: boolean;
}

export function DateRenderer(params: ICellRendererParams & DateRendererParams): string {
	const value = params.value;
	if (!value) return '';

	const locale = params.locale ?? 'en-US';
	const relative = params.relative ?? false;

	let date: Date;
	if (value instanceof Date) {
		date = value;
	} else if (typeof value === 'string' || typeof value === 'number') {
		date = new Date(value);
	} else {
		return '';
	}

	if (isNaN(date.getTime())) return '';

	if (relative) {
		const now = new Date();
		const diff = now.getTime() - date.getTime();
		const days = Math.floor(diff / (1000 * 60 * 60 * 24));

		if (days === 0) return 'Today';
		if (days === 1) return 'Yesterday';
		if (days < 7) return `${days} days ago`;
		if (days < 30) return `${Math.floor(days / 7)} weeks ago`;
		if (days < 365) return `${Math.floor(days / 30)} months ago`;
		return `${Math.floor(days / 365)} years ago`;
	}

	return date.toLocaleDateString(locale, { year: 'numeric', month: 'short', day: 'numeric' });
}

// ==================== Checkbox Renderer ====================

export function CheckboxRenderer(params: ICellRendererParams): string {
	const value = Boolean(params.value);
	return value
		? '<span style="color: #059669; font-size: 16px;">✓</span>'
		: '<span style="color: #D1D5DB; font-size: 16px;">✗</span>';
}

// ==================== Link Renderer ====================

export interface LinkRendererParams {
	label?: string;
	target?: '_blank' | '_self';
	showIcon?: boolean;
}

export function LinkRenderer(params: ICellRendererParams & LinkRendererParams): string {
	const value = params.value;
	if (!value) return '';

	const label = params.label ?? 'Link';
	const target = params.target ?? '_blank';
	const showIcon = params.showIcon ?? true;

	const icon = showIcon ? '<span style="margin-left: 4px;">↗</span>' : '';

	return `<a href="${escapeHtml(String(value))}" target="${target}" rel="noopener noreferrer" style="color: #2563EB; text-decoration: none; display: flex; align-items: center;">${escapeHtml(label)}${icon}</a>`;
}

// ==================== Icon/Flag Renderer ====================

export interface IconRendererParams {
	type?: 'flag' | 'icon';
	showLabel?: boolean;
	labelField?: string;
	size?: number;
}

const flagEmojis: Record<string, string> = {
	US: '🇺🇸',
	UK: '🇬🇧',
	GB: '🇬🇧',
	VN: '🇻🇳',
	JP: '🇯🇵',
	KR: '🇰🇷',
	CN: '🇨🇳',
	DE: '🇩🇪',
	FR: '🇫🇷',
	ES: '🇪🇸',
	IT: '🇮🇹',
	AU: '🇦🇺',
	BR: '🇧🇷',
	IN: '🇮🇳',
	RU: '🇷🇺',
	CA: '🇨🇦',
	MX: '🇲🇽',
	PL: '🇵🇱'
};

export function IconRenderer(params: ICellRendererParams & IconRendererParams): string {
	const value = params.value;
	if (!value) return '';

	const type = params.type ?? 'flag';
	const showLabel = params.showLabel ?? true;
	const size = params.size ?? 20;

	let icon = '';
	let label = String(value);

	if (type === 'flag') {
		const countryCode = String(value).toUpperCase();
		icon = flagEmojis[countryCode] ?? '🏳️';
	} else {
		icon = String(value);
	}

	return `
		<div style="display: flex; align-items: center; gap: 6px; height: 100%;">
			<span style="font-size: ${size}px; line-height: 1;">${icon}</span>
			${showLabel ? `<span>${escapeHtml(label)}</span>` : ''}
		</div>
	`;
}

// ==================== Actions Renderer ====================

export interface ActionButton {
	icon: string;
	tooltip?: string;
	variant?: 'default' | 'danger';
	onClick?: (data: any) => void;
	confirm?: boolean;
	confirmMessage?: string;
}

export interface ActionsRendererParams {
	buttons?: ActionButton[];
}

// Action buttons need to use class-based renderer for event handling
export class ActionsRenderer implements ICellRendererComp {
	private eGui!: HTMLElement;
	private params!: ICellRendererParams & ActionsRendererParams;

	init(params: ICellRendererParams & ActionsRendererParams): void {
		this.params = params;
		this.eGui = document.createElement('div');
		this.eGui.style.cssText =
			'display: flex; align-items: center; gap: 4px; height: 100%; justify-content: center;';

		const buttons = params.buttons ?? [];

		const iconMap: Record<string, string> = {
			view: '👁️',
			edit: '✏️',
			delete: '🗑️',
			copy: '📋',
			download: '⬇️',
			share: '🔗'
		};

		buttons.forEach((btn, index) => {
			const button = document.createElement('button');
			button.innerHTML = iconMap[btn.icon] ?? btn.icon;
			button.title = btn.tooltip ?? '';
			button.style.cssText = `
				width: 28px; height: 28px; border: none; border-radius: 4px;
				cursor: pointer; display: flex; align-items: center; justify-content: center;
				font-size: 14px; transition: all 0.15s ease;
				background: ${btn.variant === 'danger' ? 'rgba(239, 68, 68, 0.1)' : 'transparent'};
				color: ${btn.variant === 'danger' ? '#DC2626' : '#374151'};
			`;

			button.onmouseenter = () => {
				button.style.background =
					btn.variant === 'danger' ? 'rgba(239, 68, 68, 0.2)' : 'rgba(0, 0, 0, 0.05)';
			};
			button.onmouseleave = () => {
				button.style.background =
					btn.variant === 'danger' ? 'rgba(239, 68, 68, 0.1)' : 'transparent';
			};

			button.onclick = (e) => {
				e.stopPropagation();
				if (btn.confirm) {
					if (confirm(btn.confirmMessage ?? 'Are you sure?')) {
						btn.onClick?.(params.data);
					}
				} else {
					btn.onClick?.(params.data);
				}
			};

			this.eGui.appendChild(button);
		});
	}

	getGui(): HTMLElement {
		return this.eGui;
	}

	refresh(): boolean {
		return false;
	}
}

// ==================== Column Utilities ====================

export function createRowNumberColumn(): any {
	return {
		headerName: '#',
		width: 60,
		pinned: 'left',
		sortable: false,
		filter: false,
		suppressMenu: true,
		valueGetter: (params: any) => (params.node?.rowIndex ?? 0) + 1,
		cellStyle: { textAlign: 'center', color: '#9CA3AF' }
	};
}

export function createCheckboxColumn(): any {
	return {
		headerName: '',
		width: 50,
		pinned: 'left',
		checkboxSelection: true,
		headerCheckboxSelection: true,
		sortable: false,
		filter: false,
		suppressMenu: true
	};
}

export function createActionsColumn(config: ActionsRendererParams): any {
	return {
		headerName: 'Actions',
		width: 120,
		pinned: 'right',
		sortable: false,
		filter: false,
		suppressMenu: true,
		cellRenderer: ActionsRenderer,
		cellRendererParams: config
	};
}
