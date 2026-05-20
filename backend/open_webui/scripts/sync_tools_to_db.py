#!/usr/bin/env python3
"""
Sync Tools from TypeScript COMMAND_TREE to PostgreSQL aiaccess_tool table.

Usage:
    # This script should be called via the API endpoint, not directly.
    # The router will call main() function in the FastAPI context.
"""

import os
import re
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path

from sqlalchemy import text

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

# Source file path
COMMANDS_TS_PATH = Path(__file__).parent.parent.parent.parent.parent / "src/lib/stores/hbcai-commands.ts"


def get_db_session():
    """Get database session from Open WebUI's internal db module."""
    from open_webui.internal.db import Session
    return Session()


def extract_tools_simple(content: str) -> Tuple[List[Dict], List[Dict]]:
    """
    Extract tools from HBCAI_COMMANDS array format.
    Format: { id, command, name, nameVi, description, category, icon, keywords, tool }
    """
    tools = []
    categories = set()

    # Pattern to match HBCAI_COMMANDS tool definitions
    # Match blocks starting with { and containing id: '...'
    tool_pattern = re.compile(
        r"\{\s*"
        r"id:\s*['\"]([^'\"]+)['\"].*?"
        r"command:\s*['\"]([^'\"]+)['\"].*?"
        r"name:\s*['\"]([^'\"]+)['\"]",
        re.DOTALL
    )

    for match in tool_pattern.finditer(content):
        tool_id, command, name = match.groups()

        # Extract the full block for this tool
        block_start = match.start()
        # Find the closing brace
        brace_count = 0
        block_end = block_start
        for i, char in enumerate(content[block_start:], block_start):
            if char == '{':
                brace_count += 1
            elif char == '}':
                brace_count -= 1
                if brace_count == 0:
                    block_end = i + 1
                    break

        block = content[block_start:block_end]

        # Extract optional fields
        name_vi_match = re.search(r"nameVi:\s*['\"]([^'\"]*)['\"]", block)
        icon_match = re.search(r"icon:\s*['\"]([^'\"]*)['\"]", block)
        desc_match = re.search(r"description:\s*['\"]([^'\"]*)['\"]", block)
        desc_vi_match = re.search(r"descriptionVi:\s*['\"]([^'\"]*)['\"]", block)
        tool_match = re.search(r"tool:\s*['\"]([^'\"]*)['\"]", block)
        category_match = re.search(r"category:\s*['\"]([^'\"]*)['\"]", block)

        category = category_match.group(1) if category_match else 'general'
        categories.add(category)

        # Generate a code from category and command
        code = f"{category}.{tool_id}"

        tool_data = {
            'id': tool_id,
            'code': code,
            'name': name,
            'name_vi': name_vi_match.group(1) if name_vi_match else None,
            'icon': icon_match.group(1) if icon_match else None,
            'description': desc_match.group(1) if desc_match else None,
            'description_vi': desc_vi_match.group(1) if desc_vi_match else None,
            'tool_function': tool_match.group(1) if tool_match else None,
            'category': category,
            'command': command,
        }

        tools.append(tool_data)

    # Create category list from unique categories found
    category_list = []
    for idx, cat in enumerate(sorted(categories)):
        category_list.append({
            'id': cat,
            'code': f"{idx+1:02d}",
            'name': cat.replace('_', ' ').title(),
            'name_vi': None,
            'icon': '📁',
        })

    return tools, category_list


def get_source_from_tool(tool_function: str) -> str:
    """Map tool function name to source type."""
    if not tool_function:
        return 'custom'

    tool_lower = tool_function.lower()
    if 'openproject' in tool_lower:
        return 'openproject'
    elif 'vanna' in tool_lower or 'sql' in tool_lower:
        return 'vannaai'
    elif 'ragflow' in tool_lower or 'rag' in tool_lower:
        return 'ragflow'
    elif 'n8n' in tool_lower or 'workflow' in tool_lower:
        return 'n8n'
    elif 'oracle' in tool_lower:
        return 'oracle'
    else:
        return 'mcp'


def sync_to_database(tools: List[Dict], categories: List[Dict]) -> Dict:
    """Sync extracted data to PostgreSQL database using SQLAlchemy."""
    session = get_db_session()

    stats = {
        'categories_created': 0,
        'categories_updated': 0,
        'tools_created': 0,
        'tools_updated': 0,
        'errors': [],
    }

    try:
        # Sync categories first
        for cat in categories:
            try:
                code_parts = cat['code'].split('.')

                # Check if category exists
                result = session.execute(
                    text("SELECT id FROM aiaccess_tool_category WHERE id = :id"),
                    {'id': cat['id']}
                ).fetchone()

                if result:
                    # Update
                    session.execute(
                        text("""
                            UPDATE aiaccess_tool_category
                            SET code = :code, name = :name, name_vi = :name_vi, icon = :icon, updated_at = NOW()
                            WHERE id = :id
                        """),
                        {
                            'id': cat['id'],
                            'code': cat['code'],
                            'name': cat['name'],
                            'name_vi': cat.get('name_vi'),
                            'icon': cat.get('icon'),
                        }
                    )
                    stats['categories_updated'] += 1
                else:
                    # Insert
                    session.execute(
                        text("""
                            INSERT INTO aiaccess_tool_category (id, code, name, name_vi, icon, level, sort_order)
                            VALUES (:id, :code, :name, :name_vi, :icon, :level, :sort_order)
                        """),
                        {
                            'id': cat['id'],
                            'code': cat['code'],
                            'name': cat['name'],
                            'name_vi': cat.get('name_vi'),
                            'icon': cat.get('icon'),
                            'level': len(code_parts),
                            'sort_order': int(code_parts[-1]) if code_parts[-1].isdigit() else 0,
                        }
                    )
                    stats['categories_created'] += 1
            except Exception as e:
                stats['errors'].append(f"Category {cat['id']}: {str(e)}")
                logger.warning(f"Error syncing category {cat['id']}: {e}")

        # Sync tools
        for tool in tools:
            try:
                category_id = tool.get('category')
                source = get_source_from_tool(tool.get('tool_function'))

                # Check if tool exists
                result = session.execute(
                    text("SELECT id FROM aiaccess_tool WHERE id = :id"),
                    {'id': tool['id']}
                ).fetchone()

                if result:
                    # Update
                    session.execute(
                        text("""
                            UPDATE aiaccess_tool
                            SET code = :code, name = :name, name_vi = :name_vi, description = :description, description_vi = :description_vi,
                                icon = :icon, category_id = :category_id, source = :source, tool_function = :tool_function, updated_at = NOW()
                            WHERE id = :id
                        """),
                        {
                            'id': tool['id'],
                            'code': tool['code'],
                            'name': tool['name'],
                            'name_vi': tool.get('name_vi'),
                            'description': tool.get('description'),
                            'description_vi': tool.get('description_vi'),
                            'icon': tool.get('icon'),
                            'category_id': category_id,
                            'source': source,
                            'tool_function': tool.get('tool_function'),
                        }
                    )
                    stats['tools_updated'] += 1
                else:
                    # Insert
                    session.execute(
                        text("""
                            INSERT INTO aiaccess_tool (id, code, name, name_vi, description, description_vi, icon, category_id, source, tool_function, status, is_public)
                            VALUES (:id, :code, :name, :name_vi, :description, :description_vi, :icon, :category_id, :source, :tool_function, 'active', false)
                        """),
                        {
                            'id': tool['id'],
                            'code': tool['code'],
                            'name': tool['name'],
                            'name_vi': tool.get('name_vi'),
                            'description': tool.get('description'),
                            'description_vi': tool.get('description_vi'),
                            'icon': tool.get('icon'),
                            'category_id': category_id,
                            'source': source,
                            'tool_function': tool.get('tool_function'),
                        }
                    )
                    stats['tools_created'] += 1
            except Exception as e:
                stats['errors'].append(f"Tool {tool['id']}: {str(e)}")
                logger.warning(f"Error syncing tool {tool['id']}: {e}")

        session.commit()
        logger.info(f"Sync completed successfully!")
        logger.info(f"  Categories: {stats['categories_created']} created, {stats['categories_updated']} updated")
        logger.info(f"  Tools: {stats['tools_created']} created, {stats['tools_updated']} updated")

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
    logger.info("Tool Database Sync - COMMAND_TREE → PostgreSQL")
    logger.info("=" * 60)

    # Check if file exists
    commands_path = COMMANDS_TS_PATH
    if not commands_path.exists():
        # Try alternative path (from Docker container)
        alt_path = Path("/app/src/lib/stores/hbcai-commands.ts")
        if alt_path.exists():
            commands_path = alt_path
        else:
            logger.error(f"Source file not found: {COMMANDS_TS_PATH}")
            return {'created': 0, 'updated': 0, 'total': 0, 'errors': ['Source file not found']}

    logger.info(f"Reading from: {commands_path}")

    # Read TypeScript file
    content = commands_path.read_text(encoding='utf-8')
    logger.info(f"Loaded {len(content)} chars")

    # Extract tools and categories
    tools, categories = extract_tools_simple(content)
    logger.info(f"Extracted {len(categories)} categories, {len(tools)} tools")

    if not tools and not categories:
        logger.warning("No tools or categories found. Check file format.")
        return {'created': 0, 'updated': 0, 'total': 0, 'errors': ['No data extracted']}

    # Sync to database
    stats = sync_to_database(tools, categories)

    logger.info("=" * 60)
    logger.info("✅ Sync completed!")
    logger.info("=" * 60)

    return {
        'created': stats['tools_created'] + stats['categories_created'],
        'updated': stats['tools_updated'] + stats['categories_updated'],
        'total': len(tools) + len(categories),
        'errors': stats['errors'],
    }
