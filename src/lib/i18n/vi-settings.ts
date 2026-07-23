export interface BilingualText {
	vn: string;
	en: string;
}

export function t(text: BilingualText, lang: 'vn' | 'en' = 'vn'): string {
	return text[lang];
}
