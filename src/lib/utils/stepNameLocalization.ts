/**
 * Step Name Localization - Multi-language step name mapping
 * ============================================================
 *
 * Provides localized step names based on detected language.
 * No hardcoding - uses mapping tables that can be extended.
 *
 * Author: N9 AI Team
 * Version: 1.0.0
 * Created: 2026-02-06
 */

// Step name mappings by locale
// Extensible: Add more languages as needed
const STEP_NAME_MAP: Record<string, Record<string, string>> = {
  // Vietnamese
  vi: {
    // Workflow steps
    routing: 'Phân loại',
    execute: 'Thực thi',
    output: 'Kết luận',
    memory: 'Bộ nhớ',
    'constitutional_check': 'Kiểm tra nguyên tắc',
    resource: 'Tài nguyên',
    evaluation: 'Đánh giá',
    guardrails: 'Kiểm duyệt',

    // ReAct steps
    think: 'Suy nghĩ',
    act: 'Hành động',
    observe: 'Quan sát',

    // Pattern names
    P02_routing: 'Phân loại ý định',
    P05_tool_use: 'Sử dụng công cụ',
    P09_memory: 'Quản lý bộ nhớ',
    P11_resource: 'Quản lý tài nguyên',
    P17_reasoning: 'Lập luận',
    P18_guardrails: 'Kiểm duyệt an toàn',
    P19_evaluation: 'Đánh giá kết quả',
    react_executor: 'Thực thi ReAct',

    // Status messages
    'In progress': 'Đang xử lý',
    'Completed': 'Hoàn thành',
    'Failed': 'Thất bại',
    'Initializing': 'Đang khởi tạo',
    'processing': 'đang xử lý',
    'waiting': 'đợi',
  },

  // English (default)
  en: {
    routing: 'Routing',
    execute: 'Execute',
    output: 'Conclusion',
    memory: 'Memory',
    'constitutional_check': 'Constitutional Check',
    resource: 'Resource',
    evaluation: 'Evaluation',
    guardrails: 'Guardrails',

    think: 'Think',
    act: 'Act',
    observe: 'Observe',

    P02_routing: 'Intent Routing',
    P05_tool_use: 'Tool Execution',
    P09_memory: 'Memory Management',
    P11_resource: 'Resource Management',
    P17_reasoning: 'Reasoning',
    P18_guardrails: 'Safety Guardrails',
    P19_evaluation: 'Result Evaluation',
    react_executor: 'ReAct Executor',

    'In progress': 'In progress',
    'Completed': 'Completed',
    'Failed': 'Failed',
    'Initializing': 'Initializing',
    'processing': 'processing',
    'waiting': 'waiting',
  },
};

// Characters that indicate Vietnamese text (with diacritics)
const VIETNAMESE_CHARS = new Set(
  'àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ'
);

// Common Vietnamese words (detect even without diacritics)
const VIETNAMESE_WORDS = new Set([
  'cua', 'tu', 'theo', 'va', 'la', 'co', 'của', 'từ', 'và', 'là', 'có',
  'cho', 'den', 'đến', 'trong', 'nay', 'nào', 'gì', 'sao', 'như', 'the'
]);

/**
 * Detect if text is likely Vietnamese.
 *
 * @param text - Input text to check
 * @returns True if text appears to be Vietnamese
 */
export function isVietnameseText(text: string): boolean {
  if (!text) return false;

  const textLower = text.toLowerCase();

  // Check for Vietnamese diacritics
  for (const char of textLower) {
    if (VIETNAMESE_CHARS.has(char)) {
      return true;
    }
  }

  // Check for common Vietnamese words (handles non-diacritic typing)
  const words = new Set(textLower.split(/\s+/));
  for (const word of VIETNAMESE_WORDS) {
    if (words.has(word)) {
      return true;
    }
  }

  return false;
}

/**
 * Detect the language of a text query.
 *
 * @param text - Query text to analyze
 * @returns Detected locale code ('vi' or 'en')
 */
export function detectLanguage(text: string): string {
  return isVietnameseText(text) ? 'vi' : 'en';
}

/**
 * Get localized step name based on detected language.
 *
 * @param stepName - Original step name from backend
 * @param queryText - The user's query (for language detection)
 * @param locale - Optional override locale
 * @returns Localized step name
 */
export function getLocalizedStepName(
  stepName: string,
  queryText?: string,
  locale?: string
): string {
  // Determine locale
  const detectedLocale = locale || (queryText ? detectLanguage(queryText) : 'en');

  // Get mapping table for locale
  const localeMap = STEP_NAME_MAP[detectedLocale] || STEP_NAME_MAP['en'];

  // Normalize step name for lookup (lowercase, trim)
  const normalizedName = stepName.toLowerCase().trim().replace(/\s+/g, '_');

  // Return localized name or original if not mapped
  return localeMap[normalizedName] || localeMap[stepName] || stepName;
}

/**
 * Get full localized step display with pattern context.
 *
 * @param stepName - Step name
 * @param patternName - Pattern name (optional)
 * @param queryText - Query for language detection
 * @returns Formatted localized display string
 */
export function getLocalizedStepDisplay(
  stepName: string,
  patternName?: string,
  queryText?: string
): string {
  const locale = queryText ? detectLanguage(queryText) : 'en';
  const localizedStep = getLocalizedStepName(stepName, undefined, locale);

  if (patternName) {
    const localizedPattern = getLocalizedStepName(patternName, undefined, locale);
    return `${localizedStep} (${localizedPattern})`;
  }

  return localizedStep;
}

/**
 * Get localized status message.
 *
 * @param status - Status string
 * @param queryText - Query for language detection
 * @returns Localized status message
 */
export function getLocalizedStatus(status: string, queryText?: string): string {
  return getLocalizedStepName(status, queryText);
}

// Svelte store for current locale (can be updated globally)
import { writable } from 'svelte/store';

export const currentLocale = writable<string>('en');

// Export all utilities
export {
  STEP_NAME_MAP,
  VIETNAMESE_CHARS,
  VIETNAMESE_WORDS,
};
