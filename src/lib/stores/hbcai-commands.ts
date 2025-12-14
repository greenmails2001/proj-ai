/**
 * HbcAI Enterprise Command Center - Command Store
 *
 * Registry of 120+ commands across 13 categories
 * Integrates with 108+ LangGraph tools
 */

import { writable, derived } from 'svelte/store';
import type { HbcAICommand, CommandCategory, CategoryInfo, SelectedProject } from '$lib/types/hbcai-commands';
import { CATEGORY_INFO } from '$lib/types/hbcai-commands';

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
    id: 'schedule-report',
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
