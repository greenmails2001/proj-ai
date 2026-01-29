#!/usr/bin/env python3
"""
Generate meaningful descriptions for AI Use Cases.

This script generates descriptions that explain:
1. What AI capability this provides
2. How it helps HBC in construction management
3. Business value and benefits

Usage:
    Called via API endpoint or directly for batch updates.
"""

import re
import logging
from typing import Dict, Optional
from sqlalchemy import text

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)


def get_db_session():
    """Get database session from Open WebUI's internal db module."""
    from open_webui.internal.db import Session
    return Session()


# Domain-specific benefit templates
DOMAIN_BENEFITS = {
    'bim': 'tối ưu hóa quy trình thiết kế và quản lý mô hình BIM',
    'pm': 'nâng cao hiệu quả quản lý dự án xây dựng',
    'forecasting': 'dự báo chính xác và phân tích xu hướng',
    'reports': 'tự động hóa báo cáo và dashboard theo thời gian thực',
    'documents': 'số hóa và quản lý tài liệu thông minh',
    'cv': 'phân tích CV và hồ sơ ứng viên tự động',
    'workflow': 'tự động hóa quy trình làm việc và phê duyệt',
    'erp': 'tích hợp và đồng bộ dữ liệu ERP',
    'finance': 'quản lý tài chính và kế toán hiệu quả',
    'project': 'theo dõi và kiểm soát tiến độ dự án',
    'tendering': 'tối ưu quy trình đấu thầu và mời thầu',
    'chatbot': 'hỗ trợ trả lời tự động và tra cứu thông tin',
    'procurement': 'quản lý mua sắm và chuỗi cung ứng',
    'risk': 'phân tích và quản lý rủi ro dự án',
    'communication': 'cải thiện giao tiếp và cộng tác',
    'evm': 'quản lý giá trị thu được (EVM) và hiệu suất',
    'integration': 'tích hợp hệ thống và dữ liệu đa nguồn',
    'rag': 'tìm kiếm và truy xuất thông tin thông minh',
    'agent': 'tự động hóa tác vụ với AI agent',
    'analytics': 'phân tích dữ liệu và business intelligence',
    'safety': 'giám sát an toàn lao động và HSE',
    'environment': 'quản lý môi trường và phát triển bền vững',
    'collaboration': 'cộng tác và phối hợp đa bên',
    'prefab': 'tối ưu sản xuất tiền chế và modular',
    'vr_ar': 'trải nghiệm thực tế ảo/tăng cường',
    'predictive': 'bảo trì dự đoán và phòng ngừa',
    'nlp': 'xử lý ngôn ngữ tự nhiên tiếng Việt',
    'resource': 'tối ưu nguồn lực và nhân sự',
    'iot': 'giám sát IoT và cảm biến công trường',
    'claims': 'quản lý khiếu nại và tranh chấp',
    'mobile': 'ứng dụng di động cho công trường',
    'financial': 'phân tích tài chính nâng cao',
    'knowledge': 'quản lý tri thức doanh nghiệp',
    'client': 'portal khách hàng và chủ đầu tư',
    'construction': 'quản lý thi công xây dựng hiệu quả',
    'inventory_val': 'quản lý tồn kho và vật tư',
    'contract': 'quản lý hợp đồng và điều khoản',
    'tender_cost': 'phân tích chi phí đấu thầu',
}

# Action verb patterns for description generation
ACTION_PATTERNS = {
    'ocr': ('Tự động nhận dạng và số hóa', 'giảm 90% thời gian nhập liệu thủ công'),
    'trích xuất': ('Trích xuất tự động', 'tiết kiệm hàng giờ làm việc thủ công'),
    'phân tích': ('Phân tích thông minh', 'đưa ra insights và đề xuất hành động'),
    'nhận dạng': ('Nhận dạng tự động bằng AI', 'độ chính xác cao trên 95%'),
    'chuyển đổi': ('Chuyển đổi tự động', 'đảm bảo tương thích đa định dạng'),
    'tính toán': ('Tính toán tự động', 'giảm sai sót và tăng độ chính xác'),
    'dự báo': ('Dự báo thông minh bằng ML', 'hỗ trợ ra quyết định kịp thời'),
    'tạo': ('Tự động tạo', 'tiết kiệm thời gian và công sức'),
    'kiểm tra': ('Kiểm tra tự động', 'phát hiện sớm vấn đề tiềm ẩn'),
    'so sánh': ('So sánh thông minh', 'phát hiện khác biệt và bất thường'),
    'đánh giá': ('Đánh giá tự động', 'cung cấp điểm số và khuyến nghị'),
    'tối ưu': ('Tối ưu hóa bằng AI', 'tăng hiệu quả và giảm chi phí'),
    'theo dõi': ('Theo dõi realtime', 'cảnh báo sớm và can thiệp kịp thời'),
    'quản lý': ('Quản lý thông minh', 'tự động hóa quy trình và giám sát'),
    'hỗ trợ': ('Hỗ trợ AI 24/7', 'trả lời tức thì mọi lúc mọi nơi'),
    'tra cứu': ('Tra cứu thông minh', 'tìm kiếm nhanh trong kho dữ liệu lớn'),
    'cảnh báo': ('Cảnh báo tự động', 'phát hiện sớm rủi ro và vấn đề'),
    'báo cáo': ('Tự động hóa báo cáo', 'tiết kiệm thời gian và đảm bảo chính xác'),
    'xác định': ('Xác định tự động', 'nhanh chóng và chính xác'),
    'detect': ('Phát hiện tự động bằng AI', 'độ chính xác cao với deep learning'),
    'extract': ('Trích xuất thông minh', 'xử lý hàng loạt tài liệu'),
    'generate': ('Tự động sinh', 'tiết kiệm thời gian thiết kế'),
    'validate': ('Xác thực tự động', 'đảm bảo tuân thủ quy định'),
    'classify': ('Phân loại thông minh', 'tổ chức dữ liệu có hệ thống'),
    'predict': ('Dự đoán bằng ML/AI', 'hỗ trợ lập kế hoạch chiến lược'),
    'integrate': ('Tích hợp tự động', 'đồng bộ dữ liệu đa hệ thống'),
    'automate': ('Tự động hóa hoàn toàn', 'giảm thiểu can thiệp thủ công'),
}


def generate_description(name: str, domain: str, category_name: str = '') -> str:
    """
    Generate a meaningful description for a use case.

    Args:
        name: Use case name (Vietnamese or English)
        domain: Domain code (bim, pm, finance, etc.)
        category_name: Parent category name for context

    Returns:
        Generated description explaining AI benefit for HBC
    """
    name_lower = name.lower()

    # Find matching action pattern
    action_desc = None
    benefit = None
    for keyword, (action, result) in ACTION_PATTERNS.items():
        if keyword in name_lower:
            action_desc = action
            benefit = result
            break

    # Default action if no pattern matched
    if not action_desc:
        action_desc = "AI hỗ trợ"
        benefit = "tăng hiệu quả và giảm thời gian xử lý"

    # Get domain benefit
    domain_benefit = DOMAIN_BENEFITS.get(domain, 'nâng cao hiệu quả hoạt động')

    # Build description
    # Format: [Action] [name context] - giúp HBC [domain benefit], [specific benefit]

    # Clean name for inclusion in description
    name_context = name
    # Remove common prefixes that are redundant
    for prefix in ['AI cho ', 'AI hỗ trợ ', 'Tự động ', 'Auto ']:
        if name_context.startswith(prefix):
            name_context = name_context[len(prefix):]
            break

    description = f"{action_desc} {name_context.lower()} - giúp HBC {domain_benefit}. {benefit.capitalize()}."

    # Add category context if available
    if category_name and category_name not in description:
        description = f"[{category_name}] {description}"

    return description


def generate_all_descriptions() -> Dict:
    """Generate descriptions for all use cases without one."""
    session = get_db_session()

    stats = {
        'updated': 0,
        'skipped': 0,
        'errors': []
    }

    try:
        # Get all use cases that need descriptions
        result = session.execute(
            text("""
                SELECT u.id, u.code, u.name, u.domain, u.description,
                       c.name as category_name
                FROM aiaccess_usecase u
                LEFT JOIN aiaccess_usecase p ON u.code LIKE p.code || '.%'
                    AND p.code NOT LIKE '%.%'
                LEFT JOIN aiaccess_usecase_category c ON c.code = p.code
                WHERE u.code LIKE '%.%'
                ORDER BY u.code
            """)
        ).fetchall()

        logger.info(f"Found {len(result)} use cases to process")

        for row in result:
            try:
                usecase_id = row[0]
                code = row[1]
                name = row[2]
                domain = row[3] or 'construction'
                current_desc = row[4]
                category_name = row[5] or ''

                # Skip if already has a meaningful description (more than 50 chars)
                if current_desc and len(current_desc) > 50:
                    stats['skipped'] += 1
                    continue

                # Generate new description
                new_desc = generate_description(name, domain, category_name)

                # Update database
                session.execute(
                    text("UPDATE aiaccess_usecase SET description = :desc WHERE id = :id"),
                    {'desc': new_desc, 'id': usecase_id}
                )
                stats['updated'] += 1

                if stats['updated'] % 500 == 0:
                    logger.info(f"Updated {stats['updated']} descriptions...")
                    session.commit()

            except Exception as e:
                stats['errors'].append(f"{code}: {str(e)}")
                logger.warning(f"Error processing {code}: {e}")

        session.commit()
        logger.info(f"Description generation complete: {stats['updated']} updated, {stats['skipped']} skipped")

    except Exception as e:
        session.rollback()
        logger.error(f"Database error: {e}")
        stats['errors'].append(f"Database error: {str(e)}")
        raise
    finally:
        session.close()

    return stats


def main() -> Dict:
    """Main entry point."""
    logger.info("=" * 60)
    logger.info("Generating Use Case Descriptions")
    logger.info("=" * 60)

    stats = generate_all_descriptions()

    logger.info("=" * 60)
    logger.info(f"Complete: {stats['updated']} updated, {stats['skipped']} skipped")
    logger.info("=" * 60)

    return stats


if __name__ == '__main__':
    main()
