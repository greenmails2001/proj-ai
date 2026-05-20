/**
 * HbcAI Enterprise Command Center - Tree-based Command Types
 *
 * Hierarchical command structure with multiple levels
 * Example: /budget/boq/summary, /schedule/milestone/create
 */

export type CommandCategory =
  | 'budget'      // 📊 Budget & Cost
  | 'schedule'    // 📅 Schedule
  | 'labor'       // 👷 Labor
  | 'equipment'   // 🔧 Equipment
  | 'quality'     // ✅ Quality
  | 'hse'         // ⚠️ HSE
  | 'documents'   // 📄 Documents
  | 'contracts'   // 📋 Contracts
  | 'materials'   // 🧱 Materials
  | 'analysis'    // 🔍 Analysis
  | 'automation'  // ⚡ Automation
  | 'projects'    // 🏗️ Projects
  | 'system';     // ⚙️ System

/**
 * Tree node - can be either a folder (has children) or a command (executable)
 */
export interface CommandTreeNode {
  id: string;
  segment: string;           // This level's name: "boq", "summary"
  name: string;              // Display name: "BOQ Summary"
  nameVi: string;            // Vietnamese: "Tổng hợp BOQ"
  icon: string;              // Emoji icon
  code?: string;             // Hierarchical code: "A1", "A1.1", "A1.2"
  description?: string;
  descriptionVi?: string;
  keywords?: string[];       // For fuzzy search

  // Folder properties
  children?: CommandTreeNode[];

  // Command properties (leaf nodes)
  tool?: string;             // LangGraph tool name
  queryTemplate?: string;    // Template with {placeholders}
  isPopular?: boolean;       // Show in popular section
  params?: CommandParam[];   // Required parameters
}

/**
 * Flat command interface (for backward compatibility and search results)
 */
export interface HbcAICommand {
  id: string;
  path?: string;             // Full path: "/budget/boq/summary" (optional, uses command if not set)
  command: string;           // Same as path (for compatibility)
  name: string;
  nameVi: string;
  description: string;
  descriptionVi: string;
  category: CommandCategory;
  icon: string;
  keywords: string[];
  tool: string;
  params?: CommandParam[];
  queryTemplate?: string;
  shortcut?: string;
  isPopular?: boolean;
}

export interface CommandParam {
  name: string;
  type: 'string' | 'number' | 'date' | 'project' | 'select';
  label: string;
  labelVi: string;
  required: boolean;
  defaultValue?: any;
  options?: { value: string; label: string; labelVi: string }[];
}

export interface SelectedProject {
  id: number;
  name: string;
}

export interface CategoryInfo {
  id: CommandCategory;
  name: string;
  nameVi: string;
  icon: string;
  count: number;
  description: string;
  descriptionVi: string;
}

/**
 * Navigation state for tree browsing
 */
export interface CommandNavState {
  currentPath: string[];     // ["budget", "boq"] means at /budget/boq
  breadcrumbs: { segment: string; name: string; nameVi: string }[];
}

export const CATEGORY_INFO: Record<CommandCategory, CategoryInfo> = {
  budget: {
    id: 'budget',
    name: 'Budget & Cost',
    nameVi: 'Ngân sách & Chi phí',
    icon: '📊',
    count: 18,
    description: 'BOQ, WBS, EVM, Cost tracking',
    descriptionVi: 'BOQ, WBS, EVM, Theo dõi chi phí'
  },
  schedule: {
    id: 'schedule',
    name: 'Schedule',
    nameVi: 'Tiến độ',
    icon: '📅',
    count: 12,
    description: 'Gantt, Milestones, Critical path',
    descriptionVi: 'Gantt, Mốc tiến độ, Đường găng'
  },
  labor: {
    id: 'labor',
    name: 'Labor',
    nameVi: 'Nhân công',
    icon: '👷',
    count: 15,
    description: 'Workforce, Productivity, Skills',
    descriptionVi: 'Nhân lực, Năng suất, Kỹ năng'
  },
  equipment: {
    id: 'equipment',
    name: 'Equipment',
    nameVi: 'Thiết bị',
    icon: '🔧',
    count: 8,
    description: 'Equipment tracking, Maintenance',
    descriptionVi: 'Theo dõi thiết bị, Bảo trì'
  },
  quality: {
    id: 'quality',
    name: 'Quality',
    nameVi: 'Chất lượng',
    icon: '✅',
    count: 10,
    description: 'NCR, Inspections, Punch lists',
    descriptionVi: 'NCR, Kiểm tra, Danh sách punch'
  },
  hse: {
    id: 'hse',
    name: 'HSE',
    nameVi: 'An toàn',
    icon: '⚠️',
    count: 8,
    description: 'Safety, Incidents, Observations',
    descriptionVi: 'An toàn, Sự cố, Quan sát'
  },
  documents: {
    id: 'documents',
    name: 'Documents',
    nameVi: 'Tài liệu',
    icon: '📄',
    count: 8,
    description: 'RFI, Submittals, Transmittals',
    descriptionVi: 'RFI, Trình duyệt, Chuyển giao'
  },
  contracts: {
    id: 'contracts',
    name: 'Contracts',
    nameVi: 'Hợp đồng',
    icon: '📋',
    count: 10,
    description: 'Change orders, Claims, Payments',
    descriptionVi: 'Phát sinh, Khiếu nại, Thanh toán'
  },
  materials: {
    id: 'materials',
    name: 'Materials',
    nameVi: 'Vật tư',
    icon: '🧱',
    count: 10,
    description: 'Material tracking, Waste',
    descriptionVi: 'Theo dõi vật tư, Hao phí'
  },
  analysis: {
    id: 'analysis',
    name: 'Analysis',
    nameVi: 'Phân tích',
    icon: '🔍',
    count: 10,
    description: 'SQL queries, Data analysis',
    descriptionVi: 'Truy vấn SQL, Phân tích dữ liệu'
  },
  automation: {
    id: 'automation',
    name: 'Automation',
    nameVi: 'Tự động hóa',
    icon: '⚡',
    count: 6,
    description: 'n8n workflows, Scheduled tasks',
    descriptionVi: 'Quy trình n8n, Tác vụ định kỳ'
  },
  projects: {
    id: 'projects',
    name: 'Projects',
    nameVi: 'Dự án',
    icon: '🏗️',
    count: 10,
    description: 'Project management, Portfolios',
    descriptionVi: 'Quản lý dự án, Danh mục'
  },
  system: {
    id: 'system',
    name: 'System',
    nameVi: 'Hệ thống',
    icon: '⚙️',
    count: 5,
    description: 'Settings, Help, About',
    descriptionVi: 'Cài đặt, Trợ giúp, Giới thiệu'
  }
};
