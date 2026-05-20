#!/usr/bin/env python3
"""
Sync Use Cases from TypeScript TEMPLATE_TREE to PostgreSQL aiaccess_usecase table.

Usage:
    # This script should be called via the API endpoint, not directly.
    # The router will call main() function in the FastAPI context.
"""

import os
import re
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path

from sqlalchemy import text

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

# Source file path
TEMPLATES_TS_PATH = Path(__file__).parent.parent.parent.parent.parent / "src/lib/stores/hbcai-templates.ts"


def get_db_session():
    """Get database session from Open WebUI's internal db module."""
    from open_webui.internal.db import Session
    return Session()


def extract_usecases_from_ts(content: str) -> Tuple[List[Dict], List[Dict]]:
    """
    Extract use cases from TEMPLATE_TREE TypeScript.
    Returns (usecases, categories)
    """
    usecases = []
    categories = []

    # Pattern for group definitions (parent nodes with children)
    # Groups have id: 'tpl-N', code: 'XX', and description with 'use cases'
    # Use line-by-line matching to avoid cross-line issues
    group_pattern = re.compile(
        r"\{\s*\n\s*"
        r"id:\s*['\"]([^'\"]+)['\"],\s*\n\s*"
        r"segment:\s*['\"]([^'\"]+)['\"],\s*\n\s*"
        r"code:\s*['\"]([^'\"]+)['\"],\s*\n\s*"
        r"name:\s*['\"]([^'\"]+)['\"],\s*\n\s*"
        r"nameVi:\s*['\"]([^'\"]+)['\"],\s*\n\s*"
        r"icon:\s*['\"]([^'\"]+)['\"],\s*\n\s*"
        r"description:\s*['\"]([^'\"]+)['\"]"
    )

    # Pattern for child use cases (with queryTemplate) - single line format
    usecase_pattern = re.compile(
        r"\{\s*"
        r"id:\s*['\"]([^'\"]+)['\"],\s*"
        r"segment:\s*['\"]([^'\"]+)['\"],\s*"
        r"code:\s*['\"]([^'\"]+)['\"],\s*"
        r"name:\s*['\"]([^'\"]+)['\"],\s*"
        r"nameVi:\s*['\"]([^'\"]+)['\"],\s*"
        r"icon:\s*['\"]([^'\"]+)['\"],\s*"
        r"queryTemplate:\s*['\"]([^'\"]+)['\"]"
    )

    # Extract categories (groups like A1, B1, C1...)
    for match in group_pattern.finditer(content):
        id_, segment, code, name, name_vi, icon, description = match.groups()

        # Only add groups that have a simple code (e.g., A1, B1) not children (e.g., A1.1)
        # Also ensure id starts with 'tpl-' (not 'templates')
        if id_.startswith('tpl-') and '.' not in code and re.match(r'^[A-Z]\d+$', code):
            categories.append({
                'id': id_,
                'code': code,
                'name': name,
                'name_vi': name_vi,
                'icon': icon,
                'description': description,
            })

    # Extract use cases (items with queryTemplate)
    for match in usecase_pattern.finditer(content):
        id_, segment, code, name, name_vi, icon, query_template = match.groups()

        # Extract category (parent code) from code
        # e.g., A1.1 -> A1, B1.23 -> B1
        code_parts = code.split('.')
        category_code = code_parts[0] if len(code_parts) > 1 else 'general'

        # Find category id from categories list
        category_id = None
        for cat in categories:
            if cat['code'] == category_code:
                category_id = cat['id']
                break

        # Determine domain from category code
        domain = get_domain_from_code(category_code)

        usecases.append({
            'id': id_,
            'code': code,
            'name': name,
            'name_vi': name_vi,
            'icon': icon,
            'query_template': query_template,
            'category_id': category_id,
            'category_code': category_code,
            'domain': domain,
        })

    return usecases, categories


def get_domain_from_code(category_code: str) -> str:
    """Map category code to domain based on group ranges."""
    # Domain mapping for 120 groups (A1-Z5)
    # A1-K1 (1-11): Original domains
    # L1-Z1 (12-26): Extended construction domains
    # A2-Z2 (27-52): ERP & Finance domains
    # A3-Z3 (53-78): Project Management domains
    # A4-Z4 (79-104): Tendering & Procurement domains
    # A5-P5 (105-120): Integration & Reporting domains

    domain_map = {
        # Group 1-11: Core construction AI
        'A1': 'bim',
        'B1': 'pm',
        'C1': 'forecasting',
        'D1': 'reports',
        'E1': 'documents',
        'F1': 'cv',
        'G1': 'workflow',
        'H1': 'erp',
        'I1': 'finance',
        'J1': 'project',
        'K1': 'tendering',
        # Group 12-26: Extended domains
        'L1': 'chatbot',
        'M1': 'procurement',
        'N1': 'risk',
        'O1': 'communication',
        'P1': 'evm',
        'Q1': 'integration',
        'R1': 'rag',
        'S1': 'agent',
        'T1': 'analytics',
        'U1': 'digital_twin',
        'V1': 'blockchain',
        'W1': 'generative',
        'X1': 'robotics',
        'Y1': 'quantity',
        'Z1': 'controls',
        # Group 27-52: Safety, Environment, Collaboration
        'A2': 'safety',
        'B2': 'environment',
        'C2': 'collaboration',
        'D2': 'prefab',
        'E2': 'vr_ar',
        'F2': 'predictive',
        'G2': 'nlp',
        'H2': 'resource',
        'I2': 'iot',
        'J2': 'claims',
        'K2': 'mobile',
        'L2': 'financial',
        'M2': 'knowledge',
        'N2': 'client',
        # Group 41-60: Inventory & Materials
        'O2': 'material_req',
        'P2': 'purchase_req',
        'Q2': 'goods_receipt',
        'R2': 'material_issue',
        'S2': 'confirmation',
        'T2': 'returns',
        'U2': 'master_data',
        'V2': 'cycle_count',
        'W2': 'period_close',
        'X2': 'inventory_val',
        'Y2': 'inventory_inq',
        'Z2': 'inventory_rpt',
        # Group 53-78: Accounting & Finance
        'A3': 'serial_lot',
        'B3': 'contract',
        'C3': 'supply_plan',
        'D3': 'supplier',
        'E3': 'invoice_payment',
        'F3': 'advance',
        'G3': 'inventory_fin',
        'H3': 'erp_integration',
        'I3': 'cash_bank',
        'J3': 'employee_adv',
        'K3': 'accounts_pay',
        'L3': 'payment_appr',
        'M3': 'credit_facility',
        'N3': 'accounts_recv',
        'O3': 'fixed_assets',
        'P3': 'cip_repairs',
        'Q3': 'inv_accounting',
        'R3': 'project_cost',
        'S3': 'general_ledger',
        'T3': 'multi_currency',
        'U3': 'financial_rpt',
        'V3': 'tax',
        'W3': 'period_close_acc',
        'X3': 'allocation',
        'Y3': 'reconciliation',
        'Z3': 'acc_books',
        # Group 79-104: Project Execution
        'A4': 'budgeting',
        'B4': 'mgmt_analytics',
        'C4': 'project_init',
        'D4': 'resource_std',
        'E4': 'formula_est',
        'F4': 'schedule_plan',
        'G4': 'diary_issues',
        'H4': 'customer_budget',
        'I4': 'subcontractor',
        'J4': 'subcontract',
        'K4': 'schedule_planning',
        'L4': 'resource_planning',
        'M4': 'actual_progress',
        'N4': 'acceptance',
        'O4': 'schedule_mgmt',
        'P4': 'payment_plan',
        'Q4': 'credit_fac',
        'R4': 'subcon_payment',
        'S4': 'qty_reports',
        'T4': 'project_cost_mgmt',
        'U4': 'indirect_cost',
        'V4': 'project_reports',
        # Group 101-120: Tendering
        'W4': 'auto_tender',
        'X4': 'bid_eval',
        'Y4': 'supplier_asl',
        'Z4': 'rate_pricing',
        'A5': 'crew_mgmt',
        'B5': 'tender_cost',
        'C5': 'tender_docs',
        'D5': 'bid_compliance',
        'E5': 'contract_nego',
        'F5': 'tender_report',
        'G5': 'tender_forms',
        'H5': 'work_division',
        'I5': 'supplier_registry',
        'J5': 'rfq',
        'K5': 'risk_assess',
        'L5': 'bid_approval',
        'M5': 'submission_track',
        'N5': 'bid_summary',
        'O5': 'progress_rpt',
        'P5': 'vip_integration',
    }
    return domain_map.get(category_code, 'construction')


def sync_to_database(usecases: List[Dict], categories: List[Dict]) -> Dict:
    """Sync extracted data to PostgreSQL database using SQLAlchemy."""
    session = get_db_session()

    stats = {
        'categories_created': 0,
        'categories_updated': 0,
        'usecases_created': 0,
        'usecases_updated': 0,
        'errors': [],
    }

    try:
        # Sync categories first
        for cat in categories:
            try:
                # Check if category exists
                result = session.execute(
                    text("SELECT id FROM aiaccess_usecase_category WHERE id = :id"),
                    {'id': cat['id']}
                ).fetchone()

                if result:
                    # Update
                    session.execute(
                        text("""
                            UPDATE aiaccess_usecase_category
                            SET code = :code, name = :name, name_vi = :name_vi, icon = :icon,
                                description = :description, updated_at = NOW()
                            WHERE id = :id
                        """),
                        {
                            'id': cat['id'],
                            'code': cat['code'],
                            'name': cat['name'],
                            'name_vi': cat.get('name_vi'),
                            'icon': cat.get('icon'),
                            'description': cat.get('description'),
                        }
                    )
                    stats['categories_updated'] += 1
                else:
                    # Insert
                    session.execute(
                        text("""
                            INSERT INTO aiaccess_usecase_category (id, code, name, name_vi, icon, description, sort_order)
                            VALUES (:id, :code, :name, :name_vi, :icon, :description, :sort_order)
                        """),
                        {
                            'id': cat['id'],
                            'code': cat['code'],
                            'name': cat['name'],
                            'name_vi': cat.get('name_vi'),
                            'icon': cat.get('icon'),
                            'description': cat.get('description'),
                            'sort_order': int(cat['code'][1:]) if cat['code'][1:].isdigit() else 0,
                        }
                    )
                    stats['categories_created'] += 1
            except Exception as e:
                stats['errors'].append(f"Category {cat['id']}: {str(e)}")
                logger.warning(f"Error syncing category {cat['id']}: {e}")

        # Sync use cases
        for uc in usecases:
            try:
                # Check if usecase exists
                result = session.execute(
                    text("SELECT id FROM aiaccess_usecase WHERE id = :id"),
                    {'id': uc['id']}
                ).fetchone()

                if result:
                    # Update
                    session.execute(
                        text("""
                            UPDATE aiaccess_usecase
                            SET code = :code, name = :name, name_vi = :name_vi, icon = :icon,
                                query_template = :query_template, category_id = :category_id,
                                domain = :domain, updated_at = NOW()
                            WHERE id = :id
                        """),
                        {
                            'id': uc['id'],
                            'code': uc['code'],
                            'name': uc['name'],
                            'name_vi': uc.get('name_vi'),
                            'icon': uc.get('icon'),
                            'query_template': uc.get('query_template'),
                            'category_id': uc.get('category_id'),
                            'domain': uc.get('domain'),
                        }
                    )
                    stats['usecases_updated'] += 1
                else:
                    # Insert
                    session.execute(
                        text("""
                            INSERT INTO aiaccess_usecase
                            (id, code, name, name_vi, icon, query_template, category_id, domain, status, is_public, is_popular, usage_count)
                            VALUES (:id, :code, :name, :name_vi, :icon, :query_template, :category_id, :domain, 'active', false, false, 0)
                        """),
                        {
                            'id': uc['id'],
                            'code': uc['code'],
                            'name': uc['name'],
                            'name_vi': uc.get('name_vi'),
                            'icon': uc.get('icon'),
                            'query_template': uc.get('query_template'),
                            'category_id': uc.get('category_id'),
                            'domain': uc.get('domain'),
                        }
                    )
                    stats['usecases_created'] += 1
            except Exception as e:
                stats['errors'].append(f"UseCase {uc['id']}: {str(e)}")
                logger.warning(f"Error syncing usecase {uc['id']}: {e}")

        session.commit()
        logger.info(f"Sync completed successfully!")
        logger.info(f"  Categories: {stats['categories_created']} created, {stats['categories_updated']} updated")
        logger.info(f"  Use Cases: {stats['usecases_created']} created, {stats['usecases_updated']} updated")

    except Exception as e:
        session.rollback()
        logger.error(f"Database error: {e}")
        stats['errors'].append(f"Database error: {str(e)}")
        raise
    finally:
        session.close()

    return stats


def main() -> Dict:
    """Main entry point. Returns result dict for API."""
    logger.info("=" * 60)
    logger.info("Use Case Database Sync - TEMPLATE_TREE → PostgreSQL")
    logger.info("=" * 60)

    # Check if file exists
    templates_path = TEMPLATES_TS_PATH
    if not templates_path.exists():
        # Try alternative path (from Docker container)
        alt_path = Path("/app/src/lib/stores/hbcai-templates.ts")
        if alt_path.exists():
            templates_path = alt_path
        else:
            logger.error(f"Source file not found: {TEMPLATES_TS_PATH}")
            return {'created': 0, 'updated': 0, 'total': 0, 'errors': ['Source file not found']}

    logger.info(f"Reading from: {templates_path}")

    # Read TypeScript file
    content = templates_path.read_text(encoding='utf-8')
    logger.info(f"Loaded {len(content)} chars")

    # Extract usecases and categories
    usecases, categories = extract_usecases_from_ts(content)
    logger.info(f"Extracted {len(categories)} categories, {len(usecases)} use cases")

    if not usecases and not categories:
        logger.warning("No usecases or categories found. Check file format.")
        return {'created': 0, 'updated': 0, 'total': 0, 'errors': ['No data extracted']}

    # Sync to database
    stats = sync_to_database(usecases, categories)

    logger.info("=" * 60)
    logger.info("✅ Sync completed!")
    logger.info("=" * 60)

    return {
        'created': stats['usecases_created'] + stats['categories_created'],
        'updated': stats['usecases_updated'] + stats['categories_updated'],
        'total': len(usecases) + len(categories),
        'errors': stats['errors'],
    }
