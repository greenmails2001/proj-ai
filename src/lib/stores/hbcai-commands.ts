/**
 * HbcAI Enterprise Command Center - Command Store
 *
 * 3-level hierarchical tree mapping to 138 LangGraph tools + 4711 templates:
 * - Level 1: 12 Categories (budget, schedule, labor, ..., templates)
 * - Level 2: Subcategories/Groups (boq, wbs, cost, etc.)
 * - Level 3: Individual tools (create, summary, list, etc.)
 *
 * Templates: 120 groups with 4711 construction use cases
 *
 * Version: 4.0 - Hybrid Mode (Tools + Templates)
 * Last updated: 2026-01-26
 */

import { writable, derived, get } from 'svelte/store';
import type { HbcAICommand, CommandCategory, CategoryInfo, SelectedProject, CommandTreeNode, CommandNavState } from '$lib/types/hbcai-commands';
import { CATEGORY_INFO } from '$lib/types/hbcai-commands';
import { TEMPLATE_TREE } from './hbcai-templates';

// Re-export CATEGORY_INFO for components that import from this store
export { CATEGORY_INFO };

// ============================================================
// COMMAND REGISTRY (120+ commands)
// ============================================================

export const HBCAI_COMMANDS: HbcAICommand[] = [
  // ========== BUDGET & COST (18 commands) ==========
  {
    id: 'boq-summary',
    command: '/boq',
    name: 'BOQ Summary',
    nameVi: 'Tổng hợp BOQ',
    description: 'Get Bill of Quantities summary by CBS',
    descriptionVi: 'Tổng hợp BOQ theo CBS',
    category: 'budget',
    icon: '📊',
    keywords: ['boq', 'bill', 'quantities', 'khoi luong'],
    tool: 'openproject_get_boq_summary',
    queryTemplate: 'Tổng hợp BOQ dự án {project} theo CBS',
    isPopular: true
  },
  {
    id: 'boq-create',
    command: '/boq-create',
    name: 'Create BOQ Item',
    nameVi: 'Tạo mục BOQ',
    description: 'Create new BOQ item',
    descriptionVi: 'Tạo mục BOQ mới',
    category: 'budget',
    icon: '➕',
    keywords: ['boq', 'create', 'add', 'tao'],
    tool: 'openproject_create_boq_item'
  },
  {
    id: 'wbs-summary',
    command: '/wbs',
    name: 'WBS Summary',
    nameVi: 'Tổng hợp WBS',
    description: 'Work Breakdown Structure summary',
    descriptionVi: 'Tổng hợp cấu trúc phân chia công việc',
    category: 'budget',
    icon: '🌳',
    keywords: ['wbs', 'breakdown', 'structure', 'phan chia'],
    tool: 'openproject_get_wbs_summary'
  },
  {
    id: 'evm',
    command: '/evm',
    name: 'EVM Analysis',
    nameVi: 'Phân tích EVM',
    description: 'Earned Value Management metrics (SPI, CPI, EAC)',
    descriptionVi: 'Phân tích giá trị đạt được (SPI, CPI, EAC)',
    category: 'budget',
    icon: '📈',
    keywords: ['evm', 'earned', 'value', 'spi', 'cpi', 'gia tri'],
    tool: 'openproject_calculate_evm_metrics',
    queryTemplate: 'Phân tích EVM dự án {project} với SPI, CPI, EAC',
    isPopular: true
  },
  {
    id: 'cost-variance',
    command: '/cost-var',
    name: 'Cost Variance',
    nameVi: 'Biến động chi phí',
    description: 'Compare actual vs budget costs',
    descriptionVi: 'So sánh chi phí thực tế với dự toán',
    category: 'budget',
    icon: '📉',
    keywords: ['cost', 'variance', 'budget', 'chi phi', 'bien dong'],
    tool: 'openproject_calculate_cost_variance',
    isPopular: true
  },
  {
    id: 'cost-forecast',
    command: '/forecast',
    name: 'Cost Forecast',
    nameVi: 'Dự báo chi phí',
    description: 'Forecast project costs',
    descriptionVi: 'Dự báo chi phí dự án',
    category: 'budget',
    icon: '🔮',
    keywords: ['forecast', 'prediction', 'du bao'],
    tool: 'openproject_forecast_costs'
  },
  {
    id: 'cbs-summary',
    command: '/cbs',
    name: 'CBS Summary',
    nameVi: 'Tổng hợp CBS',
    description: 'Cost Breakdown Structure summary',
    descriptionVi: 'Tổng hợp cấu trúc phân chia chi phí',
    category: 'budget',
    icon: '💰',
    keywords: ['cbs', 'cost', 'breakdown', 'phan chia'],
    tool: 'openproject_get_cbs_summary'
  },
  {
    id: 'budget-status',
    command: '/budget',
    name: 'Budget Status',
    nameVi: 'Trạng thái ngân sách',
    description: 'Overall budget status',
    descriptionVi: 'Trạng thái ngân sách tổng thể',
    category: 'budget',
    icon: '💵',
    keywords: ['budget', 'status', 'ngan sach'],
    tool: 'openproject_get_budget_status',
    isPopular: true
  },
  {
    id: 'rate-analysis',
    command: '/rates',
    name: 'Rate Analysis',
    nameVi: 'Phân tích đơn giá',
    description: 'Unit rate analysis',
    descriptionVi: 'Phân tích đơn giá',
    category: 'budget',
    icon: '📋',
    keywords: ['rate', 'unit', 'analysis', 'don gia'],
    tool: 'openproject_analyze_rates'
  },
  {
    id: 'cost-report',
    command: '/cost-report',
    name: 'Cost Report',
    nameVi: 'Báo cáo chi phí',
    description: 'Generate cost report',
    descriptionVi: 'Tạo báo cáo chi phí',
    category: 'budget',
    icon: '📑',
    keywords: ['cost', 'report', 'bao cao', 'chi phi'],
    tool: 'openproject_generate_cost_report'
  },
  {
    id: 'eac',
    command: '/eac',
    name: 'EAC Forecast',
    nameVi: 'Dự báo EAC',
    description: 'Estimate at Completion forecast',
    descriptionVi: 'Dự báo ước tính khi hoàn thành',
    category: 'budget',
    icon: '🎯',
    keywords: ['eac', 'estimate', 'completion', 'hoan thanh'],
    tool: 'openproject_calculate_eac'
  },
  {
    id: 'etc',
    command: '/etc',
    name: 'ETC Forecast',
    nameVi: 'Dự báo ETC',
    description: 'Estimate to Complete forecast',
    descriptionVi: 'Dự báo ước tính còn lại',
    category: 'budget',
    icon: '⏱️',
    keywords: ['etc', 'estimate', 'remaining', 'con lai'],
    tool: 'openproject_calculate_etc'
  },
  {
    id: 'commitment',
    command: '/commitment',
    name: 'Commitments',
    nameVi: 'Cam kết chi phí',
    description: 'View cost commitments',
    descriptionVi: 'Xem các cam kết chi phí',
    category: 'budget',
    icon: '🔒',
    keywords: ['commitment', 'cam ket'],
    tool: 'openproject_get_commitments'
  },
  {
    id: 'acwp',
    command: '/acwp',
    name: 'ACWP Report',
    nameVi: 'Báo cáo ACWP',
    description: 'Actual Cost of Work Performed',
    descriptionVi: 'Chi phí thực tế công việc đã thực hiện',
    category: 'budget',
    icon: '💳',
    keywords: ['acwp', 'actual', 'cost', 'thuc te'],
    tool: 'openproject_calculate_acwp'
  },
  {
    id: 'bcwp',
    command: '/bcwp',
    name: 'BCWP Report',
    nameVi: 'Báo cáo BCWP',
    description: 'Budgeted Cost of Work Performed',
    descriptionVi: 'Chi phí dự toán công việc đã thực hiện',
    category: 'budget',
    icon: '📘',
    keywords: ['bcwp', 'budgeted', 'performed', 'du toan'],
    tool: 'openproject_calculate_bcwp'
  },
  {
    id: 'bcws',
    command: '/bcws',
    name: 'BCWS Report',
    nameVi: 'Báo cáo BCWS',
    description: 'Budgeted Cost of Work Scheduled',
    descriptionVi: 'Chi phí dự toán công việc theo kế hoạch',
    category: 'budget',
    icon: '📗',
    keywords: ['bcws', 'budgeted', 'scheduled', 'ke hoach'],
    tool: 'openproject_calculate_bcws'
  },
  {
    id: 'variance-report',
    command: '/variance',
    name: 'Variance Report',
    nameVi: 'Báo cáo biến động',
    description: 'Cost and schedule variance report',
    descriptionVi: 'Báo cáo biến động chi phí và tiến độ',
    category: 'budget',
    icon: '📊',
    keywords: ['variance', 'report', 'bien dong'],
    tool: 'openproject_variance_report'
  },
  {
    id: 'cashflow',
    command: '/cashflow',
    name: 'Cash Flow',
    nameVi: 'Dòng tiền',
    description: 'Cash flow projection',
    descriptionVi: 'Dự báo dòng tiền',
    category: 'budget',
    icon: '💸',
    keywords: ['cashflow', 'cash', 'flow', 'dong tien'],
    tool: 'openproject_project_cashflow'
  },

  // ========== SCHEDULE (12 commands) ==========
  {
    id: 'gantt',
    command: '/gantt',
    name: 'Gantt Chart',
    nameVi: 'Biểu đồ Gantt',
    description: 'View Gantt chart data',
    descriptionVi: 'Xem dữ liệu biểu đồ Gantt',
    category: 'schedule',
    icon: '📅',
    keywords: ['gantt', 'chart', 'schedule', 'bieu do'],
    tool: 'openproject_get_gantt_data',
    isPopular: true
  },
  {
    id: 'milestones',
    command: '/milestones',
    name: 'Milestones',
    nameVi: 'Mốc tiến độ',
    description: 'View project milestones',
    descriptionVi: 'Xem các mốc tiến độ dự án',
    category: 'schedule',
    icon: '🎯',
    keywords: ['milestone', 'moc', 'tien do'],
    tool: 'openproject_list_milestones',
    isPopular: true
  },
  {
    id: 'critical-path',
    command: '/critical',
    name: 'Critical Path',
    nameVi: 'Đường găng',
    description: 'Analyze critical path',
    descriptionVi: 'Phân tích đường găng',
    category: 'schedule',
    icon: '🔴',
    keywords: ['critical', 'path', 'duong gang'],
    tool: 'openproject_analyze_critical_path'
  },
  {
    id: 'delays',
    command: '/delays',
    name: 'Delay Analysis',
    nameVi: 'Phân tích chậm tiến độ',
    description: 'Analyze schedule delays',
    descriptionVi: 'Phân tích các chậm trễ tiến độ',
    category: 'schedule',
    icon: '⏰',
    keywords: ['delay', 'cham', 'tre'],
    tool: 'openproject_analyze_schedule_delays',
    isPopular: true
  },
  {
    id: 'lookahead',
    command: '/lookahead',
    name: 'Lookahead Schedule',
    nameVi: 'Kế hoạch tuần tới',
    description: 'Weekly lookahead schedule',
    descriptionVi: 'Kế hoạch tuần tới',
    category: 'schedule',
    icon: '👁️',
    keywords: ['lookahead', 'weekly', 'tuan toi'],
    tool: 'openproject_get_lookahead_schedule'
  },
  {
    id: 'progress',
    command: '/progress',
    name: 'Progress Update',
    nameVi: 'Cập nhật tiến độ',
    description: 'Update task progress',
    descriptionVi: 'Cập nhật tiến độ công việc',
    category: 'schedule',
    icon: '📊',
    keywords: ['progress', 'update', 'cap nhat'],
    tool: 'openproject_update_progress'
  },
  {
    id: 'baseline',
    command: '/baseline',
    name: 'Baseline Comparison',
    nameVi: 'So sánh baseline',
    description: 'Compare with schedule baseline',
    descriptionVi: 'So sánh với kế hoạch gốc',
    category: 'schedule',
    icon: '📐',
    keywords: ['baseline', 'comparison', 'so sanh'],
    tool: 'openproject_compare_baseline'
  },
  {
    id: 'schedule-report',
    command: '/schedule-report',
    name: 'Schedule Report',
    nameVi: 'Báo cáo tiến độ',
    description: 'Generate schedule report',
    descriptionVi: 'Tạo báo cáo tiến độ',
    category: 'schedule',
    icon: '📑',
    keywords: ['schedule', 'report', 'bao cao'],
    tool: 'openproject_generate_schedule_report'
  },
  {
    id: 'spi',
    command: '/spi',
    name: 'SPI Analysis',
    nameVi: 'Phân tích SPI',
    description: 'Schedule Performance Index',
    descriptionVi: 'Chỉ số hiệu suất tiến độ',
    category: 'schedule',
    icon: '📈',
    keywords: ['spi', 'performance', 'hieu suat'],
    tool: 'openproject_calculate_spi'
  },
  {
    id: 'float',
    command: '/float',
    name: 'Float Analysis',
    nameVi: 'Phân tích dự trữ',
    description: 'Analyze schedule float',
    descriptionVi: 'Phân tích thời gian dự trữ',
    category: 'schedule',
    icon: '⏳',
    keywords: ['float', 'slack', 'du tru'],
    tool: 'openproject_analyze_float'
  },
  {
    id: 'dependencies',
    command: '/dependencies',
    name: 'Task Dependencies',
    nameVi: 'Phụ thuộc công việc',
    description: 'View task dependencies',
    descriptionVi: 'Xem các phụ thuộc công việc',
    category: 'schedule',
    icon: '🔗',
    keywords: ['dependencies', 'links', 'phu thuoc'],
    tool: 'openproject_get_dependencies'
  },
  {
    id: 'reschedule',
    command: '/reschedule',
    name: 'Reschedule Tasks',
    nameVi: 'Điều chỉnh lịch',
    description: 'Reschedule project tasks',
    descriptionVi: 'Điều chỉnh lịch công việc',
    category: 'schedule',
    icon: '🔄',
    keywords: ['reschedule', 'adjust', 'dieu chinh'],
    tool: 'openproject_reschedule_tasks'
  },

  // ========== LABOR (15 commands) ==========
  {
    id: 'labor-report',
    command: '/labor',
    name: 'Labor Report',
    nameVi: 'Báo cáo nhân công',
    description: 'Generate labor report',
    descriptionVi: 'Tạo báo cáo nhân công',
    category: 'labor',
    icon: '👷',
    keywords: ['labor', 'report', 'nhan cong'],
    tool: 'openproject_get_labor_report',
    isPopular: true
  },
  {
    id: 'workforce',
    command: '/workforce',
    name: 'Workforce Summary',
    nameVi: 'Tổng hợp nhân lực',
    description: 'View workforce summary',
    descriptionVi: 'Xem tổng hợp nhân lực',
    category: 'labor',
    icon: '👥',
    keywords: ['workforce', 'summary', 'nhan luc'],
    tool: 'openproject_get_workforce_summary'
  },
  {
    id: 'productivity',
    command: '/productivity',
    name: 'Productivity Analysis',
    nameVi: 'Phân tích năng suất',
    description: 'Analyze labor productivity',
    descriptionVi: 'Phân tích năng suất lao động',
    category: 'labor',
    icon: '📊',
    keywords: ['productivity', 'nang suat'],
    tool: 'openproject_analyze_productivity',
    isPopular: true
  },
  {
    id: 'overtime',
    command: '/overtime',
    name: 'Overtime Report',
    nameVi: 'Báo cáo tăng ca',
    description: 'View overtime report',
    descriptionVi: 'Xem báo cáo tăng ca',
    category: 'labor',
    icon: '⏰',
    keywords: ['overtime', 'tang ca'],
    tool: 'openproject_get_overtime_report'
  },
  {
    id: 'skills',
    command: '/skills',
    name: 'Skills Matrix',
    nameVi: 'Ma trận kỹ năng',
    description: 'View skills matrix',
    descriptionVi: 'Xem ma trận kỹ năng',
    category: 'labor',
    icon: '🎓',
    keywords: ['skills', 'matrix', 'ky nang'],
    tool: 'openproject_get_skills_matrix'
  },
  {
    id: 'subcontractors',
    command: '/subcontractors',
    name: 'Subcontractors',
    nameVi: 'Nhà thầu phụ',
    description: 'List subcontractors',
    descriptionVi: 'Danh sách nhà thầu phụ',
    category: 'labor',
    icon: '🏢',
    keywords: ['subcontractor', 'nha thau phu'],
    tool: 'openproject_list_subcontractors'
  },
  {
    id: 'timesheet',
    command: '/timesheet',
    name: 'Timesheet',
    nameVi: 'Bảng chấm công',
    description: 'View timesheet data',
    descriptionVi: 'Xem bảng chấm công',
    category: 'labor',
    icon: '📋',
    keywords: ['timesheet', 'cham cong'],
    tool: 'openproject_get_timesheet'
  },
  {
    id: 'allocation',
    command: '/allocation',
    name: 'Resource Allocation',
    nameVi: 'Phân bổ nguồn lực',
    description: 'View resource allocation',
    descriptionVi: 'Xem phân bổ nguồn lực',
    category: 'labor',
    icon: '📊',
    keywords: ['allocation', 'resource', 'phan bo'],
    tool: 'openproject_get_resource_allocation'
  },
  {
    id: 'training',
    command: '/training',
    name: 'Training Status',
    nameVi: 'Trạng thái đào tạo',
    description: 'View training status',
    descriptionVi: 'Xem trạng thái đào tạo',
    category: 'labor',
    icon: '📚',
    keywords: ['training', 'dao tao'],
    tool: 'openproject_get_training_status'
  },
  {
    id: 'attendance',
    command: '/attendance',
    name: 'Attendance Report',
    nameVi: 'Báo cáo điểm danh',
    description: 'View attendance report',
    descriptionVi: 'Xem báo cáo điểm danh',
    category: 'labor',
    icon: '✅',
    keywords: ['attendance', 'diem danh'],
    tool: 'openproject_get_attendance'
  },
  {
    id: 'labor-cost',
    command: '/labor-cost',
    name: 'Labor Cost',
    nameVi: 'Chi phí nhân công',
    description: 'Analyze labor costs',
    descriptionVi: 'Phân tích chi phí nhân công',
    category: 'labor',
    icon: '💰',
    keywords: ['labor', 'cost', 'chi phi'],
    tool: 'openproject_analyze_labor_cost'
  },
  {
    id: 'manpower',
    command: '/manpower',
    name: 'Manpower Plan',
    nameVi: 'Kế hoạch nhân lực',
    description: 'View manpower plan',
    descriptionVi: 'Xem kế hoạch nhân lực',
    category: 'labor',
    icon: '📅',
    keywords: ['manpower', 'plan', 'ke hoach'],
    tool: 'openproject_get_manpower_plan'
  },
  {
    id: 'crew',
    command: '/crew',
    name: 'Crew Composition',
    nameVi: 'Thành phần tổ đội',
    description: 'View crew composition',
    descriptionVi: 'Xem thành phần tổ đội',
    category: 'labor',
    icon: '👷',
    keywords: ['crew', 'composition', 'to doi'],
    tool: 'openproject_get_crew_composition'
  },
  {
    id: 'efficiency',
    command: '/efficiency',
    name: 'Efficiency Report',
    nameVi: 'Báo cáo hiệu quả',
    description: 'View efficiency report',
    descriptionVi: 'Xem báo cáo hiệu quả',
    category: 'labor',
    icon: '📈',
    keywords: ['efficiency', 'hieu qua'],
    tool: 'openproject_get_efficiency_report'
  },
  {
    id: 'headcount',
    command: '/headcount',
    name: 'Headcount',
    nameVi: 'Số lượng nhân sự',
    description: 'View headcount summary',
    descriptionVi: 'Xem số lượng nhân sự',
    category: 'labor',
    icon: '📊',
    keywords: ['headcount', 'so luong'],
    tool: 'openproject_get_headcount'
  },

  // ========== EQUIPMENT (8 commands) ==========
  {
    id: 'equipment-status',
    command: '/equipment',
    name: 'Equipment Status',
    nameVi: 'Trạng thái thiết bị',
    description: 'View equipment status',
    descriptionVi: 'Xem trạng thái thiết bị',
    category: 'equipment',
    icon: '🔧',
    keywords: ['equipment', 'status', 'thiet bi'],
    tool: 'openproject_get_equipment_status',
    isPopular: true
  },
  {
    id: 'utilization',
    command: '/utilization',
    name: 'Equipment Utilization',
    nameVi: 'Hiệu suất sử dụng',
    description: 'Analyze equipment utilization',
    descriptionVi: 'Phân tích hiệu suất sử dụng',
    category: 'equipment',
    icon: '📊',
    keywords: ['utilization', 'hieu suat'],
    tool: 'openproject_analyze_equipment_utilization'
  },
  {
    id: 'maintenance',
    command: '/maintenance',
    name: 'Maintenance Schedule',
    nameVi: 'Lịch bảo trì',
    description: 'View maintenance schedule',
    descriptionVi: 'Xem lịch bảo trì',
    category: 'equipment',
    icon: '🛠️',
    keywords: ['maintenance', 'bao tri'],
    tool: 'openproject_get_maintenance_schedule'
  },
  {
    id: 'fuel',
    command: '/fuel',
    name: 'Fuel Consumption',
    nameVi: 'Tiêu thụ nhiên liệu',
    description: 'View fuel consumption report',
    descriptionVi: 'Xem báo cáo tiêu thụ nhiên liệu',
    category: 'equipment',
    icon: '⛽',
    keywords: ['fuel', 'nhien lieu'],
    tool: 'openproject_get_fuel_consumption'
  },
  {
    id: 'equipment-cost',
    command: '/equip-cost',
    name: 'Equipment Cost',
    nameVi: 'Chi phí thiết bị',
    description: 'Analyze equipment costs',
    descriptionVi: 'Phân tích chi phí thiết bị',
    category: 'equipment',
    icon: '💰',
    keywords: ['equipment', 'cost', 'chi phi'],
    tool: 'openproject_analyze_equipment_cost'
  },
  {
    id: 'rental',
    command: '/rental',
    name: 'Rental Equipment',
    nameVi: 'Thiết bị thuê',
    description: 'View rental equipment',
    descriptionVi: 'Xem thiết bị thuê',
    category: 'equipment',
    icon: '📋',
    keywords: ['rental', 'thue'],
    tool: 'openproject_list_rental_equipment'
  },
  {
    id: 'breakdown',
    command: '/breakdown',
    name: 'Equipment Breakdown',
    nameVi: 'Hỏng hóc thiết bị',
    description: 'View equipment breakdown report',
    descriptionVi: 'Xem báo cáo hỏng hóc',
    category: 'equipment',
    icon: '🔴',
    keywords: ['breakdown', 'hong hoc'],
    tool: 'openproject_get_breakdown_report'
  },
  {
    id: 'idle',
    command: '/idle',
    name: 'Idle Equipment',
    nameVi: 'Thiết bị nhàn rỗi',
    description: 'View idle equipment',
    descriptionVi: 'Xem thiết bị nhàn rỗi',
    category: 'equipment',
    icon: '⏸️',
    keywords: ['idle', 'nhan roi'],
    tool: 'openproject_get_idle_equipment'
  },

  // ========== QUALITY (10 commands) ==========
  {
    id: 'quality-summary',
    command: '/quality',
    name: 'Quality Summary',
    nameVi: 'Tổng hợp chất lượng',
    description: 'View quality summary',
    descriptionVi: 'Xem tổng hợp chất lượng',
    category: 'quality',
    icon: '✅',
    keywords: ['quality', 'summary', 'chat luong'],
    tool: 'openproject_get_quality_summary',
    isPopular: true
  },
  {
    id: 'ncr',
    command: '/ncr',
    name: 'NCR Report',
    nameVi: 'Báo cáo NCR',
    description: 'Non-Conformance Reports',
    descriptionVi: 'Báo cáo không phù hợp',
    category: 'quality',
    icon: '❌',
    keywords: ['ncr', 'non-conformance', 'khong phu hop'],
    tool: 'openproject_list_ncr',
    isPopular: true
  },
  {
    id: 'punch-list',
    command: '/punch',
    name: 'Punch List',
    nameVi: 'Danh sách Punch',
    description: 'View punch list items',
    descriptionVi: 'Xem danh sách punch',
    category: 'quality',
    icon: '📋',
    keywords: ['punch', 'list', 'danh sach'],
    tool: 'openproject_get_punch_list'
  },
  {
    id: 'inspection',
    command: '/inspection',
    name: 'Inspection Schedule',
    nameVi: 'Lịch kiểm tra',
    description: 'View inspection schedule',
    descriptionVi: 'Xem lịch kiểm tra',
    category: 'quality',
    icon: '🔍',
    keywords: ['inspection', 'kiem tra'],
    tool: 'openproject_get_inspection_schedule'
  },
  {
    id: 'qc-checklist',
    command: '/qc-check',
    name: 'QC Checklist',
    nameVi: 'Checklist QC',
    description: 'View QC checklists',
    descriptionVi: 'Xem checklist kiểm tra chất lượng',
    category: 'quality',
    icon: '☑️',
    keywords: ['qc', 'checklist', 'kiem tra'],
    tool: 'openproject_get_qc_checklists'
  },
  {
    id: 'defects',
    command: '/defects',
    name: 'Defects List',
    nameVi: 'Danh sách lỗi',
    description: 'View defects list',
    descriptionVi: 'Xem danh sách lỗi',
    category: 'quality',
    icon: '🔴',
    keywords: ['defects', 'loi'],
    tool: 'openproject_list_defects'
  },
  {
    id: 'test-results',
    command: '/test-results',
    name: 'Test Results',
    nameVi: 'Kết quả thử nghiệm',
    description: 'View test results',
    descriptionVi: 'Xem kết quả thử nghiệm',
    category: 'quality',
    icon: '🧪',
    keywords: ['test', 'results', 'thu nghiem'],
    tool: 'openproject_get_test_results'
  },
  {
    id: 'itp',
    command: '/itp',
    name: 'ITP Status',
    nameVi: 'Trạng thái ITP',
    description: 'Inspection Test Plan status',
    descriptionVi: 'Trạng thái kế hoạch thử nghiệm',
    category: 'quality',
    icon: '📋',
    keywords: ['itp', 'inspection', 'test', 'plan'],
    tool: 'openproject_get_itp_status'
  },
  {
    id: 'warranty',
    command: '/warranty',
    name: 'Warranty Tracking',
    nameVi: 'Theo dõi bảo hành',
    description: 'View warranty tracking',
    descriptionVi: 'Xem theo dõi bảo hành',
    category: 'quality',
    icon: '🛡️',
    keywords: ['warranty', 'bao hanh'],
    tool: 'openproject_track_warranty'
  },
  {
    id: 'snag',
    command: '/snag',
    name: 'Snag List',
    nameVi: 'Danh sách snag',
    description: 'View snag list',
    descriptionVi: 'Xem danh sách snag',
    category: 'quality',
    icon: '📝',
    keywords: ['snag', 'list'],
    tool: 'openproject_get_snag_list'
  },

  // ========== HSE (8 commands) ==========
  {
    id: 'hse-summary',
    command: '/hse',
    name: 'HSE Summary',
    nameVi: 'Tổng hợp HSE',
    description: 'Health, Safety, Environment summary',
    descriptionVi: 'Tổng hợp An toàn, Sức khỏe, Môi trường',
    category: 'hse',
    icon: '⚠️',
    keywords: ['hse', 'safety', 'an toan'],
    tool: 'openproject_get_hse_summary',
    isPopular: true
  },
  {
    id: 'incidents',
    command: '/incidents',
    name: 'Incident Report',
    nameVi: 'Báo cáo sự cố',
    description: 'View incident reports',
    descriptionVi: 'Xem báo cáo sự cố',
    category: 'hse',
    icon: '🚨',
    keywords: ['incident', 'su co'],
    tool: 'openproject_list_incidents'
  },
  {
    id: 'observations',
    command: '/observations',
    name: 'Safety Observations',
    nameVi: 'Quan sát an toàn',
    description: 'View safety observations',
    descriptionVi: 'Xem quan sát an toàn',
    category: 'hse',
    icon: '👁️',
    keywords: ['observation', 'quan sat'],
    tool: 'openproject_list_observations'
  },
  {
    id: 'permits',
    command: '/permits',
    name: 'Work Permits',
    nameVi: 'Giấy phép làm việc',
    description: 'View work permits',
    descriptionVi: 'Xem giấy phép làm việc',
    category: 'hse',
    icon: '📋',
    keywords: ['permit', 'giay phep'],
    tool: 'openproject_list_permits'
  },
  {
    id: 'toolbox',
    command: '/toolbox',
    name: 'Toolbox Talk',
    nameVi: 'Họp an toàn',
    description: 'View toolbox talk records',
    descriptionVi: 'Xem hồ sơ họp an toàn',
    category: 'hse',
    icon: '🗣️',
    keywords: ['toolbox', 'talk', 'hop an toan'],
    tool: 'openproject_list_toolbox_talks'
  },
  {
    id: 'near-miss',
    command: '/near-miss',
    name: 'Near Miss',
    nameVi: 'Suýt xảy ra sự cố',
    description: 'View near miss reports',
    descriptionVi: 'Xem báo cáo suýt xảy ra sự cố',
    category: 'hse',
    icon: '⚡',
    keywords: ['near', 'miss', 'suyt'],
    tool: 'openproject_list_near_misses'
  },
  {
    id: 'trir',
    command: '/trir',
    name: 'TRIR Report',
    nameVi: 'Báo cáo TRIR',
    description: 'Total Recordable Incident Rate',
    descriptionVi: 'Tỷ lệ sự cố ghi nhận tổng',
    category: 'hse',
    icon: '📊',
    keywords: ['trir', 'incident', 'rate'],
    tool: 'openproject_calculate_trir'
  },
  {
    id: 'ltir',
    command: '/ltir',
    name: 'LTIR Report',
    nameVi: 'Báo cáo LTIR',
    description: 'Lost Time Injury Rate',
    descriptionVi: 'Tỷ lệ thương tích mất thời gian',
    category: 'hse',
    icon: '📉',
    keywords: ['ltir', 'lost', 'time', 'injury'],
    tool: 'openproject_calculate_ltir'
  },

  // ========== DOCUMENTS (8 commands) ==========
  {
    id: 'rfi',
    command: '/rfi',
    name: 'RFI List',
    nameVi: 'Danh sách RFI',
    description: 'Request for Information list',
    descriptionVi: 'Danh sách yêu cầu thông tin',
    category: 'documents',
    icon: '📄',
    keywords: ['rfi', 'request', 'information'],
    tool: 'openproject_list_rfis',
    isPopular: true
  },
  {
    id: 'submittals',
    command: '/submittals',
    name: 'Submittals',
    nameVi: 'Hồ sơ trình duyệt',
    description: 'View submittals status',
    descriptionVi: 'Xem trạng thái hồ sơ trình duyệt',
    category: 'documents',
    icon: '📋',
    keywords: ['submittal', 'trinh duyet'],
    tool: 'openproject_list_submittals'
  },
  {
    id: 'transmittals',
    command: '/transmittals',
    name: 'Transmittals',
    nameVi: 'Phiếu chuyển giao',
    description: 'View transmittals',
    descriptionVi: 'Xem phiếu chuyển giao',
    category: 'documents',
    icon: '📨',
    keywords: ['transmittal', 'chuyen giao'],
    tool: 'openproject_list_transmittals'
  },
  {
    id: 'drawings',
    command: '/drawings',
    name: 'Drawing Register',
    nameVi: 'Danh mục bản vẽ',
    description: 'View drawing register',
    descriptionVi: 'Xem danh mục bản vẽ',
    category: 'documents',
    icon: '📐',
    keywords: ['drawing', 'ban ve'],
    tool: 'openproject_list_drawings'
  },
  {
    id: 'specs',
    command: '/specs',
    name: 'Specifications',
    nameVi: 'Thông số kỹ thuật',
    description: 'View specifications',
    descriptionVi: 'Xem thông số kỹ thuật',
    category: 'documents',
    icon: '📑',
    keywords: ['spec', 'thong so'],
    tool: 'openproject_list_specifications'
  },
  {
    id: 'correspondence',
    command: '/correspondence',
    name: 'Correspondence Log',
    nameVi: 'Sổ thư từ',
    description: 'View correspondence log',
    descriptionVi: 'Xem sổ thư từ',
    category: 'documents',
    icon: '✉️',
    keywords: ['correspondence', 'thu tu'],
    tool: 'openproject_list_correspondence'
  },
  {
    id: 'mom',
    command: '/mom',
    name: 'Meeting Minutes',
    nameVi: 'Biên bản họp',
    description: 'View meeting minutes',
    descriptionVi: 'Xem biên bản họp',
    category: 'documents',
    icon: '📝',
    keywords: ['meeting', 'minutes', 'bien ban'],
    tool: 'openproject_list_meeting_minutes'
  },
  {
    id: 'photos',
    command: '/photos',
    name: 'Site Photos',
    nameVi: 'Hình ảnh công trường',
    description: 'View site photos',
    descriptionVi: 'Xem hình ảnh công trường',
    category: 'documents',
    icon: '📷',
    keywords: ['photo', 'hinh anh'],
    tool: 'openproject_list_site_photos'
  },

  // ========== ANALYSIS (10 commands) ==========
  {
    id: 'sql-query',
    command: '/sql',
    name: 'SQL Query',
    nameVi: 'Truy vấn SQL',
    description: 'Generate SQL from natural language',
    descriptionVi: 'Tạo SQL từ ngôn ngữ tự nhiên',
    category: 'analysis',
    icon: '🔍',
    keywords: ['sql', 'query', 'truy van'],
    tool: 'vanna_generate_sql',
    isPopular: true
  },
  {
    id: 'data-search',
    command: '/search',
    name: 'Document Search',
    nameVi: 'Tìm kiếm tài liệu',
    description: 'Search documents with RAGFlow',
    descriptionVi: 'Tìm kiếm tài liệu với RAGFlow',
    category: 'analysis',
    icon: '🔎',
    keywords: ['search', 'document', 'tim kiem'],
    tool: 'ragflow_search',
    isPopular: true
  },
  {
    id: 'trend-analysis',
    command: '/trend',
    name: 'Trend Analysis',
    nameVi: 'Phân tích xu hướng',
    description: 'Analyze data trends',
    descriptionVi: 'Phân tích xu hướng dữ liệu',
    category: 'analysis',
    icon: '📈',
    keywords: ['trend', 'xu huong'],
    tool: 'execute_pandas_query'
  },
  {
    id: 'comparison',
    command: '/compare',
    name: 'Data Comparison',
    nameVi: 'So sánh dữ liệu',
    description: 'Compare project data',
    descriptionVi: 'So sánh dữ liệu dự án',
    category: 'analysis',
    icon: '⚖️',
    keywords: ['compare', 'so sanh'],
    tool: 'calculate_statistics'
  },
  {
    id: 'dashboard',
    command: '/dashboard',
    name: 'Project Dashboard',
    nameVi: 'Dashboard dự án',
    description: 'View project dashboard',
    descriptionVi: 'Xem dashboard dự án',
    category: 'analysis',
    icon: '📊',
    keywords: ['dashboard', 'overview'],
    tool: 'openproject_get_project_dashboard',
    isPopular: true
  },
  {
    id: 'kpi',
    command: '/kpi',
    name: 'KPI Report',
    nameVi: 'Báo cáo KPI',
    description: 'View KPI metrics',
    descriptionVi: 'Xem các chỉ số KPI',
    category: 'analysis',
    icon: '🎯',
    keywords: ['kpi', 'metrics', 'chi so'],
    tool: 'openproject_get_kpi_metrics'
  },
  {
    id: 'risk-analysis',
    command: '/risk',
    name: 'Risk Analysis',
    nameVi: 'Phân tích rủi ro',
    description: 'Analyze project risks',
    descriptionVi: 'Phân tích rủi ro dự án',
    category: 'analysis',
    icon: '⚠️',
    keywords: ['risk', 'rui ro'],
    tool: 'openproject_analyze_risks'
  },
  {
    id: 'benchmark',
    command: '/benchmark',
    name: 'Benchmarking',
    nameVi: 'So sánh chuẩn',
    description: 'Compare with benchmarks',
    descriptionVi: 'So sánh với chuẩn ngành',
    category: 'analysis',
    icon: '📏',
    keywords: ['benchmark', 'chuan'],
    tool: 'openproject_benchmark_comparison'
  },
  {
    id: 'statistics',
    command: '/stats',
    name: 'Statistics',
    nameVi: 'Thống kê',
    description: 'View statistics',
    descriptionVi: 'Xem thống kê',
    category: 'analysis',
    icon: '📊',
    keywords: ['stats', 'statistics', 'thong ke'],
    tool: 'calculate_statistics'
  },
  {
    id: 'report',
    command: '/report',
    name: 'Generate Report',
    nameVi: 'Tạo báo cáo',
    description: 'Generate custom report',
    descriptionVi: 'Tạo báo cáo tùy chỉnh',
    category: 'analysis',
    icon: '📑',
    keywords: ['report', 'bao cao'],
    tool: 'openproject_generate_report'
  },

  // ========== AUTOMATION (6 commands) ==========
  {
    id: 'workflow',
    command: '/workflow',
    name: 'Workflows',
    nameVi: 'Quy trình tự động',
    description: 'View n8n workflows',
    descriptionVi: 'Xem quy trình n8n',
    category: 'automation',
    icon: '⚡',
    keywords: ['workflow', 'n8n', 'quy trinh'],
    tool: 'n8n_list_workflows',
    isPopular: true
  },
  {
    id: 'auto-report',
    command: '/auto-report',
    name: 'Auto Report',
    nameVi: 'Báo cáo tự động',
    description: 'Schedule automatic reports',
    descriptionVi: 'Lên lịch báo cáo tự động',
    category: 'automation',
    icon: '🔄',
    keywords: ['auto', 'report', 'tu dong'],
    tool: 'n8n_trigger_workflow'
  },
  {
    id: 'notifications',
    command: '/notify',
    name: 'Notifications',
    nameVi: 'Thông báo',
    description: 'Configure notifications',
    descriptionVi: 'Cấu hình thông báo',
    category: 'automation',
    icon: '🔔',
    keywords: ['notify', 'notification', 'thong bao'],
    tool: 'n8n_configure_notification'
  },
  {
    id: 'alerts',
    command: '/alerts',
    name: 'Alert Rules',
    nameVi: 'Quy tắc cảnh báo',
    description: 'View alert rules',
    descriptionVi: 'Xem quy tắc cảnh báo',
    category: 'automation',
    icon: '🚨',
    keywords: ['alert', 'canh bao'],
    tool: 'n8n_list_alerts'
  },
  {
    id: 'triggers',
    command: '/triggers',
    name: 'Workflow Triggers',
    nameVi: 'Trigger quy trình',
    description: 'View workflow triggers',
    descriptionVi: 'Xem trigger quy trình',
    category: 'automation',
    icon: '⏰',
    keywords: ['trigger', 'khoi dong'],
    tool: 'n8n_list_triggers'
  },
  {
    id: 'integration',
    command: '/integrations',
    name: 'Integrations',
    nameVi: 'Tích hợp',
    description: 'View system integrations',
    descriptionVi: 'Xem các tích hợp hệ thống',
    category: 'automation',
    icon: '🔗',
    keywords: ['integration', 'tich hop'],
    tool: 'n8n_list_integrations'
  },

  // ========== PROJECTS (10 commands) ==========
  {
    id: 'projects-list',
    command: '/projects',
    name: 'Projects List',
    nameVi: 'Danh sách dự án',
    description: 'View all projects',
    descriptionVi: 'Xem tất cả dự án',
    category: 'projects',
    icon: '🏗️',
    keywords: ['project', 'list', 'du an'],
    tool: 'openproject_list_projects',
    isPopular: true
  },
  {
    id: 'project-summary',
    command: '/project',
    name: 'Project Summary',
    nameVi: 'Tổng hợp dự án',
    description: 'View project summary',
    descriptionVi: 'Xem tổng hợp dự án',
    category: 'projects',
    icon: '📋',
    keywords: ['project', 'summary', 'tong hop'],
    tool: 'openproject_get_project_summary'
  },
  {
    id: 'tasks',
    command: '/tasks',
    name: 'Task List',
    nameVi: 'Danh sách công việc',
    description: 'View project tasks',
    descriptionVi: 'Xem danh sách công việc',
    category: 'projects',
    icon: '✅',
    keywords: ['task', 'cong viec'],
    tool: 'openproject_list_work_packages',
    isPopular: true
  },
  {
    id: 'members',
    command: '/members',
    name: 'Team Members',
    nameVi: 'Thành viên nhóm',
    description: 'View project members',
    descriptionVi: 'Xem thành viên dự án',
    category: 'projects',
    icon: '👥',
    keywords: ['member', 'team', 'thanh vien'],
    tool: 'openproject_list_members'
  },
  {
    id: 'versions',
    command: '/versions',
    name: 'Project Versions',
    nameVi: 'Phiên bản dự án',
    description: 'View project versions',
    descriptionVi: 'Xem các phiên bản dự án',
    category: 'projects',
    icon: '🏷️',
    keywords: ['version', 'phien ban'],
    tool: 'openproject_list_versions'
  },
  {
    id: 'activities',
    command: '/activities',
    name: 'Recent Activities',
    nameVi: 'Hoạt động gần đây',
    description: 'View recent activities',
    descriptionVi: 'Xem hoạt động gần đây',
    category: 'projects',
    icon: '📰',
    keywords: ['activity', 'hoat dong'],
    tool: 'openproject_list_activities'
  },
  {
    id: 'status',
    command: '/status',
    name: 'Project Status',
    nameVi: 'Trạng thái dự án',
    description: 'View project status',
    descriptionVi: 'Xem trạng thái dự án',
    category: 'projects',
    icon: '📊',
    keywords: ['status', 'trang thai'],
    tool: 'openproject_get_project_status'
  },
  {
    id: 'create-task',
    command: '/create-task',
    name: 'Create Task',
    nameVi: 'Tạo công việc',
    description: 'Create new task',
    descriptionVi: 'Tạo công việc mới',
    category: 'projects',
    icon: '➕',
    keywords: ['create', 'task', 'tao'],
    tool: 'openproject_create_work_package'
  },
  {
    id: 'assign',
    command: '/assign',
    name: 'Assign Task',
    nameVi: 'Gán công việc',
    description: 'Assign task to member',
    descriptionVi: 'Gán công việc cho thành viên',
    category: 'projects',
    icon: '👤',
    keywords: ['assign', 'gan'],
    tool: 'openproject_update_work_package'
  },
  {
    id: 'close-task',
    command: '/close',
    name: 'Close Task',
    nameVi: 'Đóng công việc',
    description: 'Close completed task',
    descriptionVi: 'Đóng công việc hoàn thành',
    category: 'projects',
    icon: '✓',
    keywords: ['close', 'dong'],
    tool: 'openproject_update_work_package'
  },

  // ========== SYSTEM (5 commands) ==========
  {
    id: 'help',
    command: '/help',
    name: 'Help',
    nameVi: 'Trợ giúp',
    description: 'Show help information',
    descriptionVi: 'Hiển thị thông tin trợ giúp',
    category: 'system',
    icon: '❓',
    keywords: ['help', 'tro giup'],
    tool: 'system_help'
  },
  {
    id: 'settings',
    command: '/settings',
    name: 'Settings',
    nameVi: 'Cài đặt',
    description: 'Open settings',
    descriptionVi: 'Mở cài đặt',
    category: 'system',
    icon: '⚙️',
    keywords: ['settings', 'cai dat'],
    tool: 'system_settings'
  },
  {
    id: 'about',
    command: '/about',
    name: 'About',
    nameVi: 'Giới thiệu',
    description: 'About HbcAI Enterprise',
    descriptionVi: 'Giới thiệu HbcAI Enterprise',
    category: 'system',
    icon: 'ℹ️',
    keywords: ['about', 'gioi thieu'],
    tool: 'system_about'
  },
  {
    id: 'clear',
    command: '/clear',
    name: 'Clear Chat',
    nameVi: 'Xóa chat',
    description: 'Clear chat history',
    descriptionVi: 'Xóa lịch sử chat',
    category: 'system',
    icon: '🗑️',
    keywords: ['clear', 'xoa'],
    tool: 'system_clear'
  },
  {
    id: 'export',
    command: '/export',
    name: 'Export Chat',
    nameVi: 'Xuất chat',
    description: 'Export chat history',
    descriptionVi: 'Xuất lịch sử chat',
    category: 'system',
    icon: '📤',
    keywords: ['export', 'xuat'],
    tool: 'system_export'
  }
];

// ============================================================
// STORES
// ============================================================

// All commands
export const hbcaiCommands = writable<HbcAICommand[]>(HBCAI_COMMANDS);

// Selected project context
export const selectedProject = writable<SelectedProject | null>(null);

// Recent commands (for quick access)
export const recentCommands = writable<string[]>([]);

// Favorite commands
export const favoriteCommands = writable<string[]>([]);

// ============================================================
// DERIVED STORES
// ============================================================

// Popular commands (isPopular = true)
export const popularCommands = derived(hbcaiCommands, ($commands) =>
  $commands.filter((cmd) => cmd.isPopular)
);

// Commands grouped by category
export const commandsByCategory = derived(hbcaiCommands, ($commands) => {
  const grouped: Record<CommandCategory, HbcAICommand[]> = {
    budget: [],
    schedule: [],
    labor: [],
    equipment: [],
    quality: [],
    hse: [],
    documents: [],
    contracts: [],
    materials: [],
    analysis: [],
    automation: [],
    projects: [],
    system: []
  };

  for (const cmd of $commands) {
    grouped[cmd.category].push(cmd);
  }

  return grouped;
});

// ============================================================
// HELPER FUNCTIONS
// ============================================================

/**
 * Filter commands by query (fuzzy search)
 */
export function filterCommands(commands: HbcAICommand[], query: string): HbcAICommand[] {
  if (!query) return commands;

  const lowerQuery = query.toLowerCase();
  return commands.filter(
    (cmd) =>
      cmd.command.toLowerCase().includes(lowerQuery) ||
      cmd.name.toLowerCase().includes(lowerQuery) ||
      cmd.nameVi.toLowerCase().includes(lowerQuery) ||
      cmd.keywords.some((k) => k.includes(lowerQuery))
  );
}

/**
 * Get command by command string (e.g., "/boq")
 */
export function getCommandBySlash(commands: HbcAICommand[], slash: string): HbcAICommand | undefined {
  return commands.find((cmd) => cmd.command === slash);
}

/**
 * Add to recent commands
 */
export function addToRecent(commandId: string) {
  recentCommands.update((recent) => {
    const filtered = recent.filter((id) => id !== commandId);
    return [commandId, ...filtered].slice(0, 10); // Keep last 10
  });
}

/**
 * Toggle favorite
 */
export function toggleFavorite(commandId: string) {
  favoriteCommands.update((favorites) => {
    if (favorites.includes(commandId)) {
      return favorites.filter((id) => id !== commandId);
    }
    return [...favorites, commandId];
  });
}

/**
 * Build query from template
 */
export function buildQuery(
  template: string,
  params: Record<string, any>,
  projectName?: string
): string {
  let query = template;

  // Replace {project} with selected project name
  if (projectName) {
    query = query.replace('{project}', projectName);
  }

  // Replace other placeholders
  for (const [key, value] of Object.entries(params)) {
    query = query.replace(new RegExp(`{${key}}`, 'g'), String(value));
  }

  return query;
}

// ============================================================
// TREE NAVIGATION (For HbcAICommands component)
// ============================================================

/**
 * Navigation state for tree browsing
 */
export const navState = writable<CommandNavState>({
  currentPath: [],
  breadcrumbs: []
});

/**
 * Current tab: 'tools' or 'templates'
 */
export type TabType = 'tools' | 'templates';
export const currentTab = writable<TabType>('tools');

/**
 * Get the tree for current tab
 */
export function getTreeForTab(tab: TabType): CommandTreeNode[] {
  return tab === 'tools' ? TOOLS_TREE : TEMPLATES_TREE;
}

/**
 * COMMAND_TREE - Tools organized by MCP/Service source
 *
 * Structure:
 * - OpenProject (01): Project management tools (~100 tools)
 * - VannaAI (02): SQL generation tools (5 tools)
 * - RAGFlow (03): Document search tools (3 tools)
 * - n8n (04): Automation tools (10 tools)
 * - Analysis (05): Data analysis tools (15 tools)
 * - System (06): Local commands (6 tools)
 *
 * Total: ~139 tools
 * Last updated: 2026-01-27
 */
export const COMMAND_TREE: CommandTreeNode[] = [
  // ========== 01. OPENPROJECT ==========
  {
    id: 'openproject',
    segment: 'openproject',
    code: '01',
    name: 'OpenProject',
    nameVi: 'OpenProject',
    icon: '📋',
    description: 'Project management, Budget, Schedule, Resources',
    descriptionVi: 'Quản lý dự án, Ngân sách, Tiến độ, Nguồn lực',
    children: [
      // 01.1 Projects
      {
        id: 'op-projects',
        segment: 'projects',
        code: '01.1',
        name: 'Projects',
        nameVi: 'Dự án',
        icon: '🏗️',
        description: 'Project management',
        descriptionVi: 'Quản lý dự án',
        children: [
          { id: 'op-proj-list', segment: 'list', code: '01.1.1', name: 'List Projects', nameVi: 'Danh sách dự án', icon: '📋', tool: 'openproject_list_projects', isPopular: true, descriptionVi: 'Xem danh sách dự án' },
          { id: 'op-proj-get', segment: 'get', code: '01.1.2', name: 'Get Project', nameVi: 'Chi tiết dự án', icon: '🔍', tool: 'openproject_get_project', descriptionVi: 'Xem chi tiết dự án' },
          { id: 'op-proj-create', segment: 'create', code: '01.1.3', name: 'Create Project', nameVi: 'Tạo dự án', icon: '➕', tool: 'openproject_create_project', descriptionVi: 'Tạo dự án mới' },
          { id: 'op-proj-health', segment: 'health', code: '01.1.4', name: 'Health Check', nameVi: 'Kiểm tra API', icon: '❤️', tool: 'openproject_health_check', descriptionVi: 'Kiểm tra kết nối API' }
        ]
      },
      // 01.2 Work Packages
      {
        id: 'op-wp',
        segment: 'wp',
        code: '01.2',
        name: 'Work Packages',
        nameVi: 'Gói công việc',
        icon: '📦',
        description: 'Tasks and work packages',
        descriptionVi: 'Nhiệm vụ và gói công việc',
        children: [
          { id: 'op-wp-list', segment: 'list', code: '01.2.1', name: 'List WPs', nameVi: 'Danh sách', icon: '📋', tool: 'openproject_list_work_packages', isPopular: true, descriptionVi: 'Xem danh sách gói công việc' },
          { id: 'op-wp-get', segment: 'get', code: '01.2.2', name: 'Get WP', nameVi: 'Chi tiết', icon: '🔍', tool: 'openproject_get_work_package', descriptionVi: 'Xem chi tiết gói công việc' },
          { id: 'op-wp-create', segment: 'create', code: '01.2.3', name: 'Create WP', nameVi: 'Tạo mới', icon: '➕', tool: 'openproject_create_work_package', descriptionVi: 'Tạo gói công việc mới' },
          { id: 'op-wp-update', segment: 'update', code: '01.2.4', name: 'Update WP', nameVi: 'Cập nhật', icon: '✏️', tool: 'openproject_update_work_package', descriptionVi: 'Cập nhật gói công việc' },
          { id: 'op-wp-delete', segment: 'delete', code: '01.2.5', name: 'Delete WP', nameVi: 'Xóa', icon: '🗑️', tool: 'openproject_delete_work_package', descriptionVi: 'Xóa gói công việc' },
          { id: 'op-wp-comment', segment: 'comment', code: '01.2.6', name: 'Add Comment', nameVi: 'Thêm bình luận', icon: '💬', tool: 'openproject_add_comment', descriptionVi: 'Thêm bình luận vào WP' }
        ]
      },
      // 01.3 Budget
      {
        id: 'op-budget',
        segment: 'budget',
        code: '01.3',
        name: 'Budget & Cost',
        nameVi: 'Ngân sách & Chi phí',
        icon: '📊',
        description: 'BOQ, WBS, CBS, EVM, Cost tracking',
        descriptionVi: 'BOQ, WBS, CBS, EVM, Theo dõi chi phí',
        children: [
          { id: 'op-boq-summary', segment: 'boq', code: '01.3.1', name: 'BOQ Summary', nameVi: 'Tổng hợp BOQ', icon: '📋', tool: 'openproject_get_boq_summary', queryTemplate: 'Tổng hợp BOQ dự án {project} theo CBS', isPopular: true, descriptionVi: 'Xem tổng hợp BOQ theo CBS' },
          { id: 'op-boq-create', segment: 'boq-create', code: '01.3.2', name: 'Create BOQ', nameVi: 'Tạo BOQ', icon: '➕', tool: 'openproject_create_boq_item', descriptionVi: 'Tạo mục BOQ mới' },
          { id: 'op-wbs-create', segment: 'wbs', code: '01.3.3', name: 'Create WBS', nameVi: 'Tạo WBS', icon: '🌳', tool: 'openproject_create_wbs_structure', descriptionVi: 'Tạo cấu trúc WBS' },
          { id: 'op-cbs-create', segment: 'cbs', code: '01.3.4', name: 'Create CBS', nameVi: 'Tạo CBS', icon: '💰', tool: 'openproject_create_cbs_category', descriptionVi: 'Tạo danh mục CBS' },
          { id: 'op-budget-list', segment: 'list', code: '01.3.5', name: 'List Budgets', nameVi: 'Danh sách ngân sách', icon: '📋', tool: 'openproject_list_budgets', descriptionVi: 'Xem danh sách ngân sách' },
          { id: 'op-budget-create', segment: 'create', code: '01.3.6', name: 'Create Budget', nameVi: 'Tạo ngân sách', icon: '➕', tool: 'openproject_create_budget', descriptionVi: 'Tạo ngân sách mới' },
          { id: 'op-cost-variance', segment: 'variance', code: '01.3.7', name: 'Cost Variance', nameVi: 'Biến động chi phí', icon: '📉', tool: 'openproject_calculate_cost_variance', isPopular: true, descriptionVi: 'So sánh chi phí thực tế với dự toán' },
          { id: 'op-evm', segment: 'evm', code: '01.3.8', name: 'EVM Metrics', nameVi: 'Chỉ số EVM', icon: '📈', tool: 'openproject_calculate_evm_metrics', isPopular: true, queryTemplate: 'Phân tích EVM dự án {project} với SPI, CPI, EAC', descriptionVi: 'Tính toán SPI, CPI, EAC, ETC' },
          { id: 'op-rate', segment: 'rate', code: '01.3.9', name: 'Unit Rates', nameVi: 'Đơn giá', icon: '💲', tool: 'openproject_set_unit_rate', descriptionVi: 'Quản lý đơn giá' }
        ]
      },
      // 01.4 Schedule
      {
        id: 'op-schedule',
        segment: 'schedule',
        code: '01.4',
        name: 'Schedule',
        nameVi: 'Tiến độ',
        icon: '📅',
        description: 'Gantt, Milestones, Critical path',
        descriptionVi: 'Gantt, Mốc tiến độ, Đường găng',
        children: [
          { id: 'op-gantt', segment: 'gantt', code: '01.4.1', name: 'Gantt Chart', nameVi: 'Biểu đồ Gantt', icon: '📅', tool: 'openproject_get_gantt_data', isPopular: true, descriptionVi: 'Xem biểu đồ Gantt' },
          { id: 'op-milestone-list', segment: 'milestone', code: '01.4.2', name: 'Milestones', nameVi: 'Mốc tiến độ', icon: '🎯', tool: 'openproject_list_versions', isPopular: true, descriptionVi: 'Xem danh sách mốc' },
          { id: 'op-milestone-create', segment: 'milestone-create', code: '01.4.3', name: 'Create Milestone', nameVi: 'Tạo mốc', icon: '➕', tool: 'openproject_create_milestone', descriptionVi: 'Tạo mốc mới' },
          { id: 'op-critical', segment: 'critical', code: '01.4.4', name: 'Critical Path', nameVi: 'Đường găng', icon: '🔴', tool: 'openproject_calculate_critical_path', descriptionVi: 'Phân tích đường găng' },
          { id: 'op-lookahead', segment: 'lookahead', code: '01.4.5', name: 'Lookahead', nameVi: 'Kế hoạch tuần', icon: '👁️', tool: 'openproject_get_lookahead_schedule', descriptionVi: 'Xem kế hoạch tuần' },
          { id: 'op-delay', segment: 'delay', code: '01.4.6', name: 'Delay Analysis', nameVi: 'Phân tích chậm trễ', icon: '⏰', tool: 'openproject_analyze_schedule_delay', isPopular: true, descriptionVi: 'Phân tích chậm trễ' }
        ]
      },
      // 01.5 Labor
      {
        id: 'op-labor',
        segment: 'labor',
        code: '01.5',
        name: 'Labor',
        nameVi: 'Nhân công',
        icon: '👷',
        description: 'Workforce, Productivity, Skills',
        descriptionVi: 'Nhân lực, Năng suất, Kỹ năng',
        children: [
          { id: 'op-labor-report', segment: 'report', code: '01.5.1', name: 'Labor Report', nameVi: 'Báo cáo nhân công', icon: '📊', tool: 'openproject_get_labor_report', isPopular: true, descriptionVi: 'Xem báo cáo nhân công' },
          { id: 'op-labor-rate', segment: 'rate', code: '01.5.2', name: 'Labor Rates', nameVi: 'Đơn giá nhân công', icon: '💲', tool: 'openproject_create_labor_rate', descriptionVi: 'Quản lý đơn giá nhân công' },
          { id: 'op-labor-hours', segment: 'hours', code: '01.5.3', name: 'Log Hours', nameVi: 'Ghi giờ công', icon: '⏱️', tool: 'openproject_log_labor_hours', descriptionVi: 'Ghi nhận giờ làm việc' },
          { id: 'op-labor-prod', segment: 'productivity', code: '01.5.4', name: 'Productivity', nameVi: 'Năng suất', icon: '📈', tool: 'openproject_calculate_labor_productivity', isPopular: true, descriptionVi: 'Phân tích năng suất' },
          { id: 'op-labor-team', segment: 'team', code: '01.5.5', name: 'Assign Team', nameVi: 'Phân công tổ đội', icon: '👥', tool: 'openproject_assign_labor_team', descriptionVi: 'Phân công tổ đội' },
          { id: 'op-labor-workforce', segment: 'workforce', code: '01.5.6', name: 'Workforce Summary', nameVi: 'Tổng hợp nhân lực', icon: '👷', tool: 'openproject_get_workforce_summary', descriptionVi: 'Xem tổng hợp nhân lực' },
          { id: 'op-labor-cost', segment: 'cost', code: '01.5.7', name: 'Labor Cost', nameVi: 'Chi phí nhân công', icon: '💰', tool: 'openproject_calculate_labor_cost', descriptionVi: 'Tính chi phí nhân công' },
          { id: 'op-labor-skills', segment: 'skills', code: '01.5.8', name: 'Skills Matrix', nameVi: 'Ma trận kỹ năng', icon: '🎓', tool: 'openproject_get_skill_matrix', descriptionVi: 'Xem ma trận kỹ năng' },
          { id: 'op-labor-sub', segment: 'subcontractor', code: '01.5.9', name: 'Subcontractors', nameVi: 'Nhà thầu phụ', icon: '🏢', tool: 'openproject_create_subcontractor_package', descriptionVi: 'Quản lý nhà thầu phụ' }
        ]
      },
      // 01.6 Equipment
      {
        id: 'op-equipment',
        segment: 'equipment',
        code: '01.6',
        name: 'Equipment',
        nameVi: 'Thiết bị',
        icon: '🔧',
        description: 'Equipment tracking, Maintenance',
        descriptionVi: 'Theo dõi thiết bị, Bảo trì',
        children: [
          { id: 'op-equip-summary', segment: 'summary', code: '01.6.1', name: 'Summary', nameVi: 'Tổng hợp', icon: '📊', tool: 'openproject_get_equipment_summary', isPopular: true, descriptionVi: 'Xem tổng hợp thiết bị' },
          { id: 'op-equip-rate', segment: 'rate', code: '01.6.2', name: 'Equipment Rates', nameVi: 'Đơn giá thiết bị', icon: '💲', tool: 'openproject_create_equipment_rate', descriptionVi: 'Quản lý đơn giá' },
          { id: 'op-equip-log', segment: 'log', code: '01.6.3', name: 'Log Usage', nameVi: 'Ghi nhận sử dụng', icon: '📝', tool: 'openproject_log_equipment_usage', descriptionVi: 'Ghi nhận sử dụng' },
          { id: 'op-equip-rental', segment: 'rental', code: '01.6.4', name: 'Rental', nameVi: 'Thuê thiết bị', icon: '📋', tool: 'openproject_create_equipment_rental', descriptionVi: 'Quản lý thuê' },
          { id: 'op-equip-maint', segment: 'maintenance', code: '01.6.5', name: 'Maintenance', nameVi: 'Bảo trì', icon: '🛠️', tool: 'openproject_create_maintenance_request', descriptionVi: 'Yêu cầu bảo trì' },
          { id: 'op-equip-util', segment: 'utilization', code: '01.6.6', name: 'Utilization', nameVi: 'Hiệu suất', icon: '📈', tool: 'openproject_calculate_equipment_utilization', descriptionVi: 'Phân tích hiệu suất' },
          { id: 'op-equip-fuel', segment: 'fuel', code: '01.6.7', name: 'Fuel Report', nameVi: 'Nhiên liệu', icon: '⛽', tool: 'openproject_get_fuel_report', descriptionVi: 'Báo cáo nhiên liệu' }
        ]
      },
      // 01.7 Materials
      {
        id: 'op-materials',
        segment: 'materials',
        code: '01.7',
        name: 'Materials',
        nameVi: 'Vật tư',
        icon: '🧱',
        description: 'Material tracking, Waste',
        descriptionVi: 'Theo dõi vật tư, Hao phí',
        children: [
          { id: 'op-mat-summary', segment: 'summary', code: '01.7.1', name: 'Summary', nameVi: 'Tổng hợp', icon: '📊', tool: 'openproject_get_material_summary', isPopular: true, descriptionVi: 'Xem tổng hợp vật tư' },
          { id: 'op-mat-req', segment: 'requisition', code: '01.7.2', name: 'Requisition', nameVi: 'Yêu cầu vật tư', icon: '📝', tool: 'openproject_create_material_requisition', descriptionVi: 'Tạo yêu cầu vật tư' },
          { id: 'op-mat-track', segment: 'track', code: '01.7.3', name: 'Track Usage', nameVi: 'Theo dõi sử dụng', icon: '📋', tool: 'openproject_track_material_usage', descriptionVi: 'Theo dõi sử dụng' },
          { id: 'op-mat-variance', segment: 'variance', code: '01.7.4', name: 'Variance', nameVi: 'Biến động', icon: '📉', tool: 'openproject_calculate_material_variance', descriptionVi: 'Tính biến động' },
          { id: 'op-mat-rate', segment: 'rate', code: '01.7.5', name: 'Material Rates', nameVi: 'Đơn giá', icon: '💲', tool: 'openproject_create_material_rate', descriptionVi: 'Quản lý đơn giá' },
          { id: 'op-mat-waste', segment: 'waste', code: '01.7.6', name: 'Waste Report', nameVi: 'Hao phí', icon: '🗑️', tool: 'openproject_get_waste_report', descriptionVi: 'Báo cáo hao phí' },
          { id: 'op-mat-link', segment: 'link', code: '01.7.7', name: 'Link to BOQ', nameVi: 'Liên kết BOQ', icon: '🔗', tool: 'openproject_link_material_to_boq', descriptionVi: 'Liên kết với BOQ' }
        ]
      },
      // 01.8 Quality
      {
        id: 'op-quality',
        segment: 'quality',
        code: '01.8',
        name: 'Quality',
        nameVi: 'Chất lượng',
        icon: '✅',
        description: 'NCR, Inspections, Punch lists',
        descriptionVi: 'NCR, Kiểm tra, Danh sách punch',
        children: [
          { id: 'op-quality-summary', segment: 'summary', code: '01.8.1', name: 'Quality Summary', nameVi: 'Tổng hợp', icon: '📊', tool: 'openproject_get_quality_summary', isPopular: true, descriptionVi: 'Xem tổng hợp chất lượng' },
          { id: 'op-quality-ncr', segment: 'ncr', code: '01.8.2', name: 'NCR', nameVi: 'Phiếu NCR', icon: '❌', tool: 'openproject_create_ncr', isPopular: true, descriptionVi: 'Tạo phiếu NCR' },
          { id: 'op-quality-punch', segment: 'punch', code: '01.8.3', name: 'Punch Items', nameVi: 'Danh sách Punch', icon: '📋', tool: 'openproject_create_punch_item', descriptionVi: 'Tạo mục punch' },
          { id: 'op-quality-insp', segment: 'inspection', code: '01.8.4', name: 'Inspection', nameVi: 'Kiểm tra', icon: '🔍', tool: 'openproject_create_inspection_record', descriptionVi: 'Ghi nhận kiểm tra' }
        ]
      },
      // 01.9 HSE
      {
        id: 'op-hse',
        segment: 'hse',
        code: '01.9',
        name: 'HSE',
        nameVi: 'An toàn',
        icon: '⚠️',
        description: 'Safety, Incidents, Observations',
        descriptionVi: 'An toàn, Sự cố, Quan sát',
        children: [
          { id: 'op-hse-stats', segment: 'stats', code: '01.9.1', name: 'HSE Statistics', nameVi: 'Thống kê HSE', icon: '📊', tool: 'openproject_get_hse_statistics', isPopular: true, descriptionVi: 'Xem thống kê an toàn' },
          { id: 'op-hse-incident', segment: 'incident', code: '01.9.2', name: 'Incident', nameVi: 'Sự cố', icon: '🚨', tool: 'openproject_create_hse_incident', descriptionVi: 'Báo cáo sự cố' },
          { id: 'op-hse-obs', segment: 'observation', code: '01.9.3', name: 'Observation', nameVi: 'Quan sát', icon: '👁️', tool: 'openproject_create_safety_observation', descriptionVi: 'Ghi nhận quan sát' }
        ]
      },
      // 01.10 Documents
      {
        id: 'op-documents',
        segment: 'documents',
        code: '01.10',
        name: 'Documents',
        nameVi: 'Tài liệu',
        icon: '📄',
        description: 'RFI, Submittals, Transmittals',
        descriptionVi: 'RFI, Trình duyệt, Chuyển giao',
        children: [
          { id: 'op-doc-rfi', segment: 'rfi', code: '01.10.1', name: 'RFI', nameVi: 'Yêu cầu thông tin', icon: '❓', tool: 'openproject_create_rfi', isPopular: true, descriptionVi: 'Tạo RFI' },
          { id: 'op-doc-submit', segment: 'submittal', code: '01.10.2', name: 'Submittal', nameVi: 'Hồ sơ trình duyệt', icon: '📋', tool: 'openproject_create_submittal', descriptionVi: 'Tạo submittal' },
          { id: 'op-doc-trans', segment: 'transmittal', code: '01.10.3', name: 'Transmittal', nameVi: 'Phiếu chuyển giao', icon: '📨', tool: 'openproject_create_transmittal', descriptionVi: 'Tạo transmittal' },
          { id: 'op-doc-reg', segment: 'register', code: '01.10.4', name: 'Doc Register', nameVi: 'Danh mục tài liệu', icon: '📚', tool: 'openproject_get_document_register', descriptionVi: 'Xem danh mục' },
          { id: 'op-doc-bcf', segment: 'bcf', code: '01.10.5', name: 'BCF Issues', nameVi: 'Phát sinh BCF', icon: '🏗️', tool: 'openproject_create_bcf_issue', descriptionVi: 'Tạo BCF issue' },
          { id: 'op-doc-wiki', segment: 'wiki', code: '01.10.6', name: 'Wiki', nameVi: 'Wiki', icon: '📖', tool: 'openproject_get_wiki_page', descriptionVi: 'Xem wiki' },
          { id: 'op-doc-attach', segment: 'attach', code: '01.10.7', name: 'Attachments', nameVi: 'Tệp đính kèm', icon: '📎', tool: 'openproject_upload_attachment', descriptionVi: 'Upload tệp' }
        ]
      },
      // 01.11 Contracts
      {
        id: 'op-contracts',
        segment: 'contracts',
        code: '01.11',
        name: 'Contracts',
        nameVi: 'Hợp đồng',
        icon: '📋',
        description: 'Change orders, Claims, Payments',
        descriptionVi: 'Phát sinh, Khiếu nại, Thanh toán',
        children: [
          { id: 'op-contract-create', segment: 'create', code: '01.11.1', name: 'Create Contract', nameVi: 'Tạo hợp đồng', icon: '➕', tool: 'openproject_create_contract', descriptionVi: 'Tạo hợp đồng' },
          { id: 'op-contract-change', segment: 'change', code: '01.11.2', name: 'Change Order', nameVi: 'Phát sinh', icon: '📝', tool: 'openproject_create_change_order', isPopular: true, descriptionVi: 'Tạo lệnh thay đổi' },
          { id: 'op-contract-pay', segment: 'payment', code: '01.11.3', name: 'Payment', nameVi: 'Thanh toán', icon: '💰', tool: 'openproject_create_payment_milestone', descriptionVi: 'Tạo mốc thanh toán' },
          { id: 'op-contract-claim', segment: 'claim', code: '01.11.4', name: 'Claim', nameVi: 'Khiếu nại', icon: '⚖️', tool: 'openproject_create_claim', descriptionVi: 'Tạo khiếu nại' },
          { id: 'op-contract-summary', segment: 'summary', code: '01.11.5', name: 'Summary', nameVi: 'Tổng hợp', icon: '📊', tool: 'openproject_get_contract_summary', descriptionVi: 'Xem tổng hợp' }
        ]
      },
      // 01.12 Time & Users
      {
        id: 'op-admin',
        segment: 'admin',
        code: '01.12',
        name: 'Time & Users',
        nameVi: 'Thời gian & Người dùng',
        icon: '⏱️',
        description: 'Time tracking, Users, Teams',
        descriptionVi: 'Theo dõi thời gian, Người dùng, Nhóm',
        children: [
          { id: 'op-time-list', segment: 'time', code: '01.12.1', name: 'Time Entries', nameVi: 'Mục thời gian', icon: '📋', tool: 'openproject_list_time_entries', descriptionVi: 'Xem danh sách' },
          { id: 'op-time-log', segment: 'time-log', code: '01.12.2', name: 'Log Time', nameVi: 'Ghi thời gian', icon: '➕', tool: 'openproject_create_time_entry', descriptionVi: 'Ghi nhận thời gian' },
          { id: 'op-user-list', segment: 'users', code: '01.12.3', name: 'List Users', nameVi: 'Người dùng', icon: '👤', tool: 'openproject_list_users', descriptionVi: 'Xem danh sách người dùng' },
          { id: 'op-user-groups', segment: 'groups', code: '01.12.4', name: 'Groups', nameVi: 'Nhóm', icon: '👥', tool: 'openproject_list_groups', descriptionVi: 'Xem nhóm' },
          { id: 'op-relations', segment: 'relations', code: '01.12.5', name: 'Relations', nameVi: 'Liên kết', icon: '🔗', tool: 'openproject_list_relations', descriptionVi: 'Xem liên kết' },
          { id: 'op-query', segment: 'query', code: '01.12.6', name: 'Execute Query', nameVi: 'Thực thi truy vấn', icon: '▶️', tool: 'openproject_execute_query', descriptionVi: 'Thực thi truy vấn' }
        ]
      },
      // 01.13 Reference Data
      {
        id: 'op-ref',
        segment: 'ref',
        code: '01.13',
        name: 'Reference Data',
        nameVi: 'Dữ liệu tham chiếu',
        icon: '📚',
        description: 'Statuses, Types, Priorities',
        descriptionVi: 'Trạng thái, Loại, Ưu tiên',
        children: [
          { id: 'op-ref-status', segment: 'status', code: '01.13.1', name: 'Statuses', nameVi: 'Trạng thái', icon: '🏷️', tool: 'openproject_list_statuses', descriptionVi: 'Xem trạng thái' },
          { id: 'op-ref-types', segment: 'types', code: '01.13.2', name: 'Types', nameVi: 'Loại', icon: '📑', tool: 'openproject_list_types', descriptionVi: 'Xem loại' },
          { id: 'op-ref-priorities', segment: 'priorities', code: '01.13.3', name: 'Priorities', nameVi: 'Ưu tiên', icon: '⚡', tool: 'openproject_list_priorities', descriptionVi: 'Xem ưu tiên' },
          { id: 'op-ref-activities', segment: 'activities', code: '01.13.4', name: 'Activities', nameVi: 'Hoạt động', icon: '📋', tool: 'openproject_list_activities', descriptionVi: 'Xem hoạt động' },
          { id: 'op-ref-roles', segment: 'roles', code: '01.13.5', name: 'Roles', nameVi: 'Vai trò', icon: '🎭', tool: 'openproject_list_roles', descriptionVi: 'Xem vai trò' },
          { id: 'op-ref-fields', segment: 'fields', code: '01.13.6', name: 'Custom Fields', nameVi: 'Trường tùy chỉnh', icon: '📝', tool: 'openproject_list_custom_fields', descriptionVi: 'Xem trường' }
        ]
      }
    ]
  },

  // ========== 02. VANNAAI ==========
  {
    id: 'vannaai',
    segment: 'vannaai',
    code: '02',
    name: 'VannaAI',
    nameVi: 'VannaAI',
    icon: '🗄️',
    description: 'SQL generation with AI',
    descriptionVi: 'Tạo SQL với AI',
    children: [
      { id: 'vanna-smart', segment: 'smart', code: '02.1', name: 'Smart SQL', nameVi: 'SQL thông minh', icon: '🧠', tool: 'smart_sql_generate', isPopular: true, descriptionVi: 'Tạo SQL từ mẫu hoặc VannaAI' },
      { id: 'vanna-generate', segment: 'generate', code: '02.2', name: 'Generate SQL', nameVi: 'Tạo SQL', icon: '🤖', tool: 'vanna_generate_sql', isPopular: true, descriptionVi: 'Tạo SQL với VannaAI RAG' },
      { id: 'vanna-finetuned', segment: 'finetuned', code: '02.3', name: 'Finetuned Model', nameVi: 'Model tinh chỉnh', icon: '🎯', tool: 'finetuned_generate_sql', descriptionVi: 'Tạo SQL với model tinh chỉnh' },
      { id: 'vanna-validate', segment: 'validate', code: '02.4', name: 'Validate SQL', nameVi: 'Kiểm tra SQL', icon: '✅', tool: 'validate_sql', descriptionVi: 'Kiểm tra cú pháp SQL' },
      { id: 'vanna-execute', segment: 'execute', code: '02.5', name: 'Execute Oracle', nameVi: 'Thực thi Oracle', icon: '▶️', tool: 'execute_oracle_query', descriptionVi: 'Thực thi truy vấn Oracle' }
    ]
  },

  // ========== 03. RAGFLOW ==========
  {
    id: 'ragflow',
    segment: 'ragflow',
    code: '03',
    name: 'RAGFlow',
    nameVi: 'RAGFlow',
    icon: '🔍',
    description: 'Document search with RAG',
    descriptionVi: 'Tìm kiếm tài liệu với RAG',
    children: [
      { id: 'rag-search', segment: 'search', code: '03.1', name: 'Search', nameVi: 'Tìm kiếm', icon: '🔍', tool: 'ragflow_search', isPopular: true, descriptionVi: 'Tìm kiếm ngữ nghĩa trong tài liệu' },
      { id: 'rag-multi', segment: 'multi', code: '03.2', name: 'Multi-Source', nameVi: 'Đa nguồn', icon: '📚', tool: 'ragflow_multi_source_search', descriptionVi: 'Tìm kiếm nhiều dataset cùng lúc' },
      { id: 'rag-dataset', segment: 'dataset', code: '03.3', name: 'Dataset Info', nameVi: 'Thông tin dataset', icon: 'ℹ️', tool: 'ragflow_get_dataset_info', descriptionVi: 'Xem thông tin dataset' }
    ]
  },

  // ========== 04. N8N ==========
  {
    id: 'n8n',
    segment: 'n8n',
    code: '04',
    name: 'n8n',
    nameVi: 'n8n',
    icon: '⚡',
    description: 'Workflow automation',
    descriptionVi: 'Tự động hóa quy trình',
    children: [
      // Workflow Management
      {
        id: 'n8n-workflows',
        segment: 'workflows',
        code: '04.1',
        name: 'Workflows',
        nameVi: 'Quy trình',
        icon: '🔄',
        description: 'Workflow management',
        descriptionVi: 'Quản lý quy trình',
        children: [
          { id: 'n8n-wf-list', segment: 'list', code: '04.1.1', name: 'List', nameVi: 'Danh sách', icon: '📋', tool: 'n8n_list_workflows', isPopular: true, descriptionVi: 'Xem danh sách quy trình' },
          { id: 'n8n-wf-get', segment: 'get', code: '04.1.2', name: 'Get', nameVi: 'Chi tiết', icon: '🔍', tool: 'n8n_get_workflow', descriptionVi: 'Xem chi tiết quy trình' },
          { id: 'n8n-wf-create', segment: 'create', code: '04.1.3', name: 'Create', nameVi: 'Tạo mới', icon: '➕', tool: 'n8n_create_workflow', descriptionVi: 'Tạo quy trình mới' },
          { id: 'n8n-wf-update', segment: 'update', code: '04.1.4', name: 'Update', nameVi: 'Cập nhật', icon: '✏️', tool: 'n8n_update_workflow', descriptionVi: 'Cập nhật quy trình' },
          { id: 'n8n-wf-activate', segment: 'activate', code: '04.1.5', name: 'Activate', nameVi: 'Kích hoạt', icon: '▶️', tool: 'n8n_activate_workflow', descriptionVi: 'Kích hoạt quy trình' },
          { id: 'n8n-wf-deactivate', segment: 'deactivate', code: '04.1.6', name: 'Deactivate', nameVi: 'Vô hiệu hóa', icon: '⏸️', tool: 'n8n_deactivate_workflow', descriptionVi: 'Vô hiệu hóa quy trình' }
        ]
      },
      { id: 'n8n-trigger', segment: 'trigger', code: '04.2', name: 'Trigger Webhook', nameVi: 'Kích hoạt webhook', icon: '🎯', tool: 'n8n_trigger_webhook_workflow', descriptionVi: 'Kích hoạt qua webhook' },
      { id: 'n8n-validate', segment: 'validate', code: '04.3', name: 'Validate', nameVi: 'Kiểm tra', icon: '✅', tool: 'n8n_validate_workflow', descriptionVi: 'Kiểm tra tính hợp lệ' },
      { id: 'n8n-nodes', segment: 'nodes', code: '04.4', name: 'Search Nodes', nameVi: 'Tìm node', icon: '🔎', tool: 'n8n_search_nodes', descriptionVi: 'Tìm kiếm n8n nodes' },
      { id: 'n8n-node-info', segment: 'node-info', code: '04.5', name: 'Node Info', nameVi: 'Thông tin node', icon: 'ℹ️', tool: 'n8n_get_node_essentials', descriptionVi: 'Xem thông tin node' }
    ]
  },

  // ========== 05. ANALYSIS ==========
  {
    id: 'analysis',
    segment: 'analysis',
    code: '05',
    name: 'Analysis',
    nameVi: 'Phân tích',
    icon: '📊',
    description: 'Data analysis & code execution',
    descriptionVi: 'Phân tích dữ liệu & thực thi code',
    children: [
      // Code Execution
      {
        id: 'analysis-code',
        segment: 'code',
        code: '05.1',
        name: 'Code Execution',
        nameVi: 'Thực thi code',
        icon: '💻',
        description: 'Python and Pandas',
        descriptionVi: 'Python và Pandas',
        children: [
          { id: 'code-python', segment: 'python', code: '05.1.1', name: 'Python', nameVi: 'Python', icon: '🐍', tool: 'execute_python_code', descriptionVi: 'Thực thi code Python' },
          { id: 'code-pandas', segment: 'pandas', code: '05.1.2', name: 'Pandas', nameVi: 'Pandas', icon: '🐼', tool: 'execute_pandas_query', descriptionVi: 'Thực thi truy vấn Pandas' },
          { id: 'code-stats', segment: 'stats', code: '05.1.3', name: 'Statistics', nameVi: 'Thống kê', icon: '📊', tool: 'calculate_statistics', descriptionVi: 'Tính toán thống kê' }
        ]
      },
      // File Parsing
      {
        id: 'analysis-file',
        segment: 'file',
        code: '05.2',
        name: 'File Parsing',
        nameVi: 'Phân tích file',
        icon: '📁',
        description: 'Parse CSV, JSON, Excel',
        descriptionVi: 'Phân tích CSV, JSON, Excel',
        children: [
          { id: 'file-csv', segment: 'csv', code: '05.2.1', name: 'Parse CSV', nameVi: 'CSV', icon: '📊', tool: 'parse_csv', descriptionVi: 'Phân tích file CSV' },
          { id: 'file-json', segment: 'json', code: '05.2.2', name: 'Parse JSON', nameVi: 'JSON', icon: '📋', tool: 'parse_json', descriptionVi: 'Phân tích file JSON' },
          { id: 'file-excel', segment: 'excel', code: '05.2.3', name: 'Parse Excel', nameVi: 'Excel', icon: '📗', tool: 'parse_excel', descriptionVi: 'Phân tích file Excel' },
          { id: 'file-detect', segment: 'detect', code: '05.2.4', name: 'Detect Format', nameVi: 'Nhận dạng', icon: '🔍', tool: 'detect_file_format', descriptionVi: 'Nhận dạng định dạng file' },
          { id: 'file-summarize', segment: 'summarize', code: '05.2.5', name: 'Summarize', nameVi: 'Tóm tắt', icon: '📝', tool: 'summarize_data', descriptionVi: 'Tóm tắt dữ liệu' }
        ]
      },
      // Other analysis tools
      { id: 'analysis-web', segment: 'web', code: '05.3', name: 'Web Search', nameVi: 'Tìm kiếm web', icon: '🌐', tool: 'web_search', descriptionVi: 'Tìm kiếm trên web' },
      { id: 'analysis-forecast', segment: 'forecast', code: '05.4', name: 'Forecast', nameVi: 'Dự báo', icon: '🔮', tool: 'forecast_completion', descriptionVi: 'Dự báo hoàn thành' },
      { id: 'analysis-pert', segment: 'pert', code: '05.5', name: 'PERT Estimate', nameVi: 'Ước lượng PERT', icon: '🎲', tool: 'estimate_pert', descriptionVi: 'Ước lượng 3 điểm PERT' },
      { id: 'analysis-evm', segment: 'evm', code: '05.6', name: 'Calculate EVM', nameVi: 'Tính EVM', icon: '🧮', tool: 'calculate_evm', descriptionVi: 'Tính toán chỉ số EVM' },
      { id: 'analysis-risk', segment: 'risk', code: '05.7', name: 'Risk Score', nameVi: 'Điểm rủi ro', icon: '⚡', tool: 'calculate_risk_score', descriptionVi: 'Tính điểm rủi ro' },
      { id: 'analysis-defects', segment: 'defects', code: '05.8', name: 'Defect Analysis', nameVi: 'Phân tích lỗi', icon: '📈', tool: 'analyze_defects', descriptionVi: 'Phân tích Pareto lỗi' },
      { id: 'analysis-quote', segment: 'quote', code: '05.9', name: 'Analyze Quote', nameVi: 'Phân tích báo giá', icon: '🔍', tool: 'analyze_vendor_quote', descriptionVi: 'Phân tích báo giá' },
      { id: 'analysis-match', segment: 'match', code: '05.10', name: 'Match Material', nameVi: 'Đối chiếu vật tư', icon: '🔍', tool: 'match_material_name', descriptionVi: 'Đối chiếu tên vật tư' },
      { id: 'analysis-checklist', segment: 'checklist', code: '05.11', name: 'QC Checklist', nameVi: 'Checklist QC', icon: '☑️', tool: 'get_quality_checklist', descriptionVi: 'Xem checklist kiểm tra' }
    ]
  },

  // ========== 06. SYSTEM ==========
  {
    id: 'system',
    segment: 'system',
    code: '06',
    name: 'System',
    nameVi: 'Hệ thống',
    icon: '⚙️',
    description: 'Settings, Help, About',
    descriptionVi: 'Cài đặt, Trợ giúp, Giới thiệu',
    children: [
      { id: 'sys-help', segment: 'help', code: '06.1', name: 'Help', nameVi: 'Trợ giúp', icon: '❓', tool: 'local_help', descriptionVi: 'Hiển thị trợ giúp' },
      { id: 'sys-settings', segment: 'settings', code: '06.2', name: 'Settings', nameVi: 'Cài đặt', icon: '⚙️', tool: 'local_settings', descriptionVi: 'Mở cài đặt' },
      { id: 'sys-clear', segment: 'clear', code: '06.3', name: 'Clear Chat', nameVi: 'Xóa chat', icon: '🗑️', tool: 'local_clear', descriptionVi: 'Xóa lịch sử chat' },
      { id: 'sys-export', segment: 'export', code: '06.4', name: 'Export Chat', nameVi: 'Xuất chat', icon: '📤', tool: 'local_export', descriptionVi: 'Xuất lịch sử chat' },
      { id: 'sys-about', segment: 'about', code: '06.5', name: 'About', nameVi: 'Giới thiệu', icon: 'ℹ️', tool: 'local_about', descriptionVi: 'Giới thiệu HbcAI' },
      { id: 'sys-publish', segment: 'publish', code: '06.6', name: 'Publish to Ghost', nameVi: 'Đăng lên Ghost', icon: '👻', tool: 'publish_to_ghost', descriptionVi: 'Đăng bài lên Ghost CMS' }
    ]
  },
  // NOTE: TEMPLATE_TREE is now in a separate tab, not nested here
];

/**
 * TOOLS_TREE - Only tools (no templates)
 * For Tab 1: Tools
 */
export const TOOLS_TREE: CommandTreeNode[] = COMMAND_TREE;

/**
 * TEMPLATES_TREE - Only templates
 * For Tab 2: Templates (use cases)
 * Re-export children of TEMPLATE_TREE (without the root node) so levels match
 */
export const TEMPLATES_TREE: CommandTreeNode[] = TEMPLATE_TREE.children || [];

// N9-CUSTOM START: S7-F1/F2 (2026-07-22) — aiaccess overlay for tree-browse.
// The tree (COMMAND_TREE) and the flat list (HBCAI_COMMANDS) use DIFFERENT id
// namespaces (tree 'op-boq-summary' vs flat 'boq-summary'). The flat path joins
// DB by id (1:1). The tree path has no id join, so it joins by tool-function —
// but ONLY where tool_function is unique in the catalog (see applyCatalogOverlay,
// S7-F2): a collided tool_function can't pick one DB row, so those leaves stay
// static. This store therefore holds ONLY unique-tool_function rows.
export interface CatalogOverlayRow {
  name?: string | null;
  name_vi?: string | null;
  description?: string | null;
  description_vi?: string | null;
  icon?: string | null;
  keywords?: string[] | null;
  status?: string | null;
}
export const catalogOverlayByTool = writable<Map<string, CatalogOverlayRow>>(new Map());

/** Filter (drop non-active) + relabel leaf nodes at ONE tree level by the overlay.
 * Folders pass through untouched; a leaf with no overlay row passes through. */
function overlayTreeNodes(
  nodes: CommandTreeNode[],
  overlay: Map<string, CatalogOverlayRow>
): CommandTreeNode[] {
  if (!overlay.size) return nodes;
  return nodes
    .filter((n) => {
      if (!n.tool) return true; // folder
      const row = overlay.get(n.tool);
      return !row || row.status === 'active' || row.status == null;
    })
    .map((n) => {
      if (!n.tool) return n;
      const row = overlay.get(n.tool);
      if (!row) return n;
      return {
        ...n,
        name: row.name || n.name,
        nameVi: row.name_vi || n.nameVi,
        description: row.description || n.description,
        descriptionVi: row.description_vi || n.descriptionVi,
        icon: row.icon || n.icon,
        keywords: row.keywords?.length ? row.keywords : n.keywords
      };
    });
}

/**
 * Get children at current navigation path (uses current tab).
 * Overlaid with the AiCenter-managed aiaccess catalog (tree-browse parity, S7-F1).
 */
export const currentNodes = derived(
  [navState, currentTab, catalogOverlayByTool],
  ([$navState, $currentTab, $overlay]) => {
    return overlayTreeNodes(getChildrenAtPath($navState.currentPath, $currentTab), $overlay);
  }
);
// N9-CUSTOM END

/**
 * Get children at given path for specified tab
 */
export function getChildrenAtPath(path: string[], tab: TabType = 'tools'): CommandTreeNode[] {
  const tree = getTreeForTab(tab);
  if (path.length === 0) return tree;

  let current: CommandTreeNode[] = tree;
  for (const segment of path) {
    const node = current.find(n => n.segment === segment);
    if (!node || !node.children) return [];
    current = node.children;
  }
  return current;
}

/**
 * Get full path string
 */
export function getFullPath(pathSegments: string[]): string {
  return '/' + pathSegments.join('/');
}

/**
 * Check if node is a folder (has children)
 */
export function isFolder(node: CommandTreeNode): boolean {
  return !!(node.children && node.children.length > 0);
}

/**
 * Check if node is a command (has tool) or template (has queryTemplate)
 */
export function isCommand(node: CommandTreeNode): boolean {
  return (!!node.tool || !!node.queryTemplate) && !node.children;
}

/**
 * Check if node is a template (has queryTemplate but no tool)
 */
export function isTemplate(node: CommandTreeNode): boolean {
  return !!node.queryTemplate && !node.tool && !node.children;
}

/**
 * Navigate to a path (uses current tab)
 */
export function navigateTo(path: string[], tab?: TabType) {
  const activeTab = tab ?? get(currentTab);
  const tree = getTreeForTab(activeTab);
  const breadcrumbs: { segment: string; name: string; nameVi: string }[] = [];
  let current: CommandTreeNode[] = tree;

  for (const segment of path) {
    const node = current.find(n => n.segment === segment);
    if (node) {
      breadcrumbs.push({ segment: node.segment, name: node.name, nameVi: node.nameVi });
      current = node.children || [];
    }
  }

  navState.set({ currentPath: path, breadcrumbs });
}

/**
 * Switch tab and reset navigation
 */
export function switchTab(tab: TabType) {
  currentTab.set(tab);
  navState.set({ currentPath: [], breadcrumbs: [] });
}

/**
 * Navigate up one level
 */
export function navigateUp() {
  const state = get(navState);
  if (state.currentPath.length > 0) {
    navigateTo(state.currentPath.slice(0, -1));
  }
}

/**
 * Navigate to root
 */
export function navigateToRoot() {
  navState.set({ currentPath: [], breadcrumbs: [] });
}

/**
 * Parse query to extract path segments
 * "/budget/boq" → ["budget", "boq"]
 */
export function parseQueryPath(query: string): string[] {
  return query
    .replace(/^\/+/, '')
    .split('/')
    .filter(s => s.length > 0);
}

// ============================================================
// DATA CONTEXT (For ContextSelector)
// ============================================================

export type DataSourceType = 'oracle' | 'postgres' | 'ragflow' | 'openproject';

export const dataContext = writable<{
  source: DataSourceType;
  schema?: string;
  collection?: string;
}>({
  source: 'oracle'
});

// Context metadata (for Chat.svelte)
export const contextMetadata = writable<Record<string, any>>({});

// ============================================================
// N9-CUSTOM START: S7 (2026-07-22) — aiaccess DB catalog overlay
// AiCenter manages aiaccess_tool (platform-api aiaccess_admin is the writer);
// the palette overlays those rows onto the static base above BY ID:
//   - row status != 'active'  -> command hidden from the palette
//   - name/name_vi/description/description_vi/icon/keywords -> DB wins
//   - slash/params/queryTemplate stay from the static tree (schema doesn't
//     model them yet — extending that is a follow-up slice, not this one)
// Fail-open: endpoint unreachable/empty -> static base unchanged.
// ============================================================

const CATALOG_CACHE_KEY = 'hbcai-catalog-overlay-v4'; // v4: + dup-flat-id defensive skip (S7-F3)
const CATALOG_CACHE_TTL_MS = 10 * 60 * 1000;

interface CatalogToolRow extends CatalogOverlayRow {
	id: string;
	tool_function?: string | null;
}

function applyCatalogOverlay(rows: CatalogToolRow[]): number {
	if (!rows?.length) return 0;
	// tool_function is NOT 1:1 with commands (knowcheck S7-F2): a few DB rows share
	// one tool_function (e.g. calculate_statistics has 2), and several distinct
	// palette commands share one tool_function. So the two paths use different keys:
	//   - FLAT commands: DB id === HBCAI_COMMANDS id (1:1, exact) → key by id.
	//   - TREE leaves: ids are a DIFFERENT namespace ('op-boq-summary'), so the only
	//     join is tool_function — but restricted to UNIQUE tool_functions. A leaf on
	//     a collided tool_function can't be disambiguated to one DB row, so it stays
	//     static (never relabel/hide the wrong sibling). ~105/107 tools are unique.
	const byId = new Map<string, CatalogOverlayRow>();
	const toolCounts = new Map<string, number>();
	for (const r of rows) {
		byId.set(r.id, r);
		if (r.tool_function) toolCounts.set(r.tool_function, (toolCounts.get(r.tool_function) ?? 0) + 1);
	}
	// Defensive against a duplicate flat id in the seed (knowcheck S7-F3): the
	// id-join is only 1:1 if HBCAI_COMMANDS ids are unique. If a dup ever reappears,
	// skip overlaying those commands (leave static) so two distinct commands can't
	// silently collapse to one DB row's name/status. DB ids are PK-unique already.
	const flatIdCounts = new Map<string, number>();
	for (const c of HBCAI_COMMANDS) flatIdCounts.set(c.id, (flatIdCounts.get(c.id) ?? 0) + 1);
	const dupFlatIds = new Set([...flatIdCounts].filter(([, n]) => n > 1).map(([id]) => id));
	const byToolUnique = new Map<string, CatalogOverlayRow>();
	for (const r of rows) {
		if (r.tool_function && toolCounts.get(r.tool_function) === 1) {
			byToolUnique.set(r.tool_function, r);
		}
	}
	// tree-browse path (S7-F1): currentNodes recomputes from this store (unique-tool only)
	catalogOverlayByTool.set(byToolUnique);
	// flat-search path: filter (drop non-active) + relabel HBCAI_COMMANDS by id (1:1)
	let touched = 0;
	const merged = HBCAI_COMMANDS.filter((cmd) => {
		if (dupFlatIds.has(cmd.id)) return true; // ambiguous id → keep, don't hide
		const row = byId.get(cmd.id);
		return !row || row.status === 'active' || row.status == null;
	}).map((cmd) => {
		if (dupFlatIds.has(cmd.id)) return cmd; // ambiguous id → static, no relabel
		const row = byId.get(cmd.id);
		if (!row) return cmd;
		touched += 1;
		return {
			...cmd,
			name: row.name || cmd.name,
			nameVi: row.name_vi || cmd.nameVi,
			description: row.description || cmd.description,
			descriptionVi: row.description_vi || cmd.descriptionVi,
			icon: row.icon || cmd.icon,
			keywords: row.keywords?.length ? row.keywords : cmd.keywords
		};
	});
	hbcaiCommands.set(merged);
	return touched;
}

/** Fetch the aiaccess catalog once per session (10-min cache) and overlay it. */
export async function loadCatalogOverlay(token: string): Promise<void> {
	try {
		const cached = sessionStorage.getItem(CATALOG_CACHE_KEY);
		if (cached) {
			const { ts, rows } = JSON.parse(cached);
			if (Date.now() - ts < CATALOG_CACHE_TTL_MS && Array.isArray(rows)) {
				applyCatalogOverlay(rows);
				return;
			}
		}
		const res = await fetch(`/api/hbcai/catalog`, {
			headers: token ? { Authorization: `Bearer ${token}` } : {}
		});
		if (!res.ok) return; // fail-open: keep static base
		const data = await res.json();
		const rows: CatalogToolRow[] = data?.tools ?? [];
		applyCatalogOverlay(rows);
		sessionStorage.setItem(CATALOG_CACHE_KEY, JSON.stringify({ ts: Date.now(), rows }));
	} catch {
		// fail-open: palette keeps the static tree
	}
}
// N9-CUSTOM END
