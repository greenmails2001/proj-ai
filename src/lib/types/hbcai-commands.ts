/**
 * HbcAI Enterprise Command Center - Command Types
 *
 * 120+ commands across 13 categories
 * Integrates with LangGraph tools (108+ tools)
 */

export type CommandCategory =
  | 'budget'      // 📊 Budget & Cost (18 commands)
  | 'schedule'    // 📅 Schedule (12 commands)
  | 'labor'       // 👷 Labor (15 commands)
  | 'equipment'   // 🔧 Equipment (8 commands)
  | 'quality'     // ✅ Quality (10 commands)
  | 'hse'         // ⚠️ HSE (8 commands)
  | 'documents'   // 📄 Documents (8 commands)
  | 'contracts'   // 📋 Contracts (10 commands)
  | 'materials'   // 🧱 Materials (10 commands)
  | 'analysis'    // 🔍 Analysis (10 commands)
  | 'automation'  // ⚡ Automation (6 commands)
  | 'projects'    // 🏗️ Projects (10 commands)
  | 'system';     // ⚙️ System (5 commands)

export interface HbcAICommand {
  id: string;
  command: string;           // e.g., "/boq", "/evm"
  name: string;              // e.g., "BOQ Summary"
  nameVi: string;            // Vietnamese: "Tổng hợp BOQ"
  description: string;       // Short description
  descriptionVi: string;     // Vietnamese description
  category: CommandCategory;
  icon: string;              // Emoji or icon name
  keywords: string[];        // For fuzzy search
  tool: string;              // LangGraph tool name
  params?: CommandParam[];   // Required parameters
  queryTemplate?: string;    // Template with {placeholders}
  shortcut?: string;         // Keyboard shortcut
  isPopular?: boolean;       // Show in popular section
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
