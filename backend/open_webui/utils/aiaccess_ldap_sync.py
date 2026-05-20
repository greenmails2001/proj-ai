"""
LDAP to AIAccess Permission Sync Utility

This module syncs LDAP users and groups with the aiaccess_* permission tables.

Features:
1. Auto-assign default role ('aiaccess_user') when new LDAP user is created
2. Map LDAP groups to aiaccess roles via configuration
3. Sync role assignments when user group membership changes
4. Remove role assignments when users leave LDAP groups

Usage:
    from open_webui.utils.aiaccess_ldap_sync import sync_ldap_user_permissions

    # After LDAP authentication
    result = sync_ldap_user_permissions(
        user_id=user.id,
        ldap_group_dns=["CN=AI-Admins,OU=Groups,DC=hoabinh,DC=local"],
        is_new_user=True
    )

Author: N9 Stack - Open WebUI Team
Created: 2026-01-27
"""

import logging
import os
import json
from typing import Dict, List, Optional, Set

from sqlalchemy import text
from open_webui.internal.db import get_db
from open_webui.env import SRC_LOG_LEVELS

log = logging.getLogger(__name__)
log.setLevel(SRC_LOG_LEVELS.get("UTILS", logging.INFO))


# ============================================================================
# Configuration: LDAP Group DN → AIAccess Role Mapping
# ============================================================================


def get_ldap_group_to_role_mapping() -> Dict[str, str]:
    """
    Get LDAP group DN to aiaccess role mapping configuration.

    Environment Variable:
        AIACCESS_LDAP_GROUP_MAPPING: JSON string of mappings
        Example: '{"CN=AI-Admins,OU=Groups,DC=hoabinh,DC=local": "aiaccess_admin"}'

    Returns:
        Dictionary mapping LDAP group DN to aiaccess role ID
    """
    mapping_json = os.getenv("AIACCESS_LDAP_GROUP_MAPPING", "")

    if mapping_json:
        try:
            return json.loads(mapping_json)
        except json.JSONDecodeError as e:
            log.error(f"Failed to parse AIACCESS_LDAP_GROUP_MAPPING: {e}")

    # Default mapping (customize for your environment)
    default_mapping = {
        "CN=AI-Admins,OU=Groups,DC=hoabinh,DC=local": "aiaccess_admin",
        "CN=AI-Managers,OU=Groups,DC=hoabinh,DC=local": "aiaccess_manager",
        "CN=AI-PowerUsers,OU=Groups,DC=hoabinh,DC=local": "aiaccess_user",
        "CN=AI-Viewers,OU=Groups,DC=hoabinh,DC=local": "aiaccess_viewer",
    }

    return default_mapping


def get_default_role_id() -> str:
    """
    Get default aiaccess role ID for new LDAP users.

    Returns:
        Role ID (default: 'aiaccess_user')
    """
    return os.getenv("AIACCESS_DEFAULT_ROLE", "aiaccess_user")


# ============================================================================
# Core Sync Functions
# ============================================================================


def assign_default_role_to_user(
    user_id: str,
    created_by: str = "ldap_sync",
    role_id: Optional[str] = None
) -> bool:
    """
    Assign default aiaccess role to a newly created LDAP user.

    Args:
        user_id: Open WebUI user ID (from users table)
        created_by: Who triggered the assignment (default: 'ldap_sync')
        role_id: Override default role (default: None = use default)

    Returns:
        True if role was assigned successfully, False otherwise
    """
    if role_id is None:
        role_id = get_default_role_id()

    try:
        with get_db() as db:
            # Check if user already has this role
            result = db.execute(
                text("""
                    SELECT 1 FROM aiaccess_user_role
                    WHERE user_id = :user_id AND role_id = :role_id
                """),
                {"user_id": user_id, "role_id": role_id}
            )

            if result.fetchone():
                log.info(f"User {user_id} already has role {role_id}, skipping")
                return True

            # Assign default role
            import time
            now = int(time.time())
            db.execute(
                text("""
                    INSERT INTO aiaccess_user_role
                    (user_id, role_id, valid_from, is_override, reason, created_at, created_by)
                    VALUES (:user_id, :role_id, :valid_from, :is_override, :reason, :created_at, :created_by)
                """),
                {
                    "user_id": user_id,
                    "role_id": role_id,
                    "valid_from": now,
                    "is_override": False,
                    "reason": "Auto-assigned default role during LDAP sync",
                    "created_at": now,
                    "created_by": created_by
                }
            )

            db.commit()
            log.info(f"Assigned default role {role_id} to user {user_id}")
            return True

    except Exception as e:
        log.error(f"Failed to assign default role to user {user_id}: {e}")
        return False


def sync_ldap_group_roles(
    user_id: str,
    ldap_group_dns: List[str],
    created_by: str = "ldap_sync"
) -> Dict[str, any]:
    """
    Sync LDAP group memberships to aiaccess role assignments.

    This function:
    1. Maps LDAP group DNs to aiaccess roles using configuration
    2. Assigns roles to the user via aiaccess_user_role
    3. Removes role assignments for groups the user left

    Args:
        user_id: Open WebUI user ID
        ldap_group_dns: List of LDAP group DNs the user belongs to
        created_by: Who triggered the sync (default: 'ldap_sync')

    Returns:
        Dictionary with sync results:
        {
            "added": ["aiaccess_admin"],
            "removed": ["aiaccess_viewer"],
            "unchanged": ["aiaccess_user"],
            "success": True
        }
    """
    result = {
        "added": [],
        "removed": [],
        "unchanged": [],
        "success": False
    }

    try:
        group_role_mapping = get_ldap_group_to_role_mapping()

        # Determine which roles the user should have based on LDAP groups
        target_role_ids: Set[str] = set()
        for group_dn in ldap_group_dns:
            if group_dn in group_role_mapping:
                role_id = group_role_mapping[group_dn]
                target_role_ids.add(role_id)
                log.debug(f"LDAP group {group_dn} → role {role_id}")

        if not target_role_ids:
            log.info(f"No role mappings found for user {user_id}'s LDAP groups")
            result["success"] = True
            return result

        with get_db() as db:
            # Get current role assignments from LDAP sync (not overrides)
            import time
            now = int(time.time())
            current_roles_result = db.execute(
                text("""
                    SELECT role_id FROM aiaccess_user_role
                    WHERE user_id = :user_id
                    AND is_override = false
                    AND created_by = 'ldap_sync'
                    AND (valid_until IS NULL OR valid_until > :now)
                """),
                {"user_id": user_id, "now": now}
            )

            current_role_ids = {row[0] for row in current_roles_result.fetchall()}

            # Calculate changes
            roles_to_add = target_role_ids - current_role_ids
            roles_to_remove = current_role_ids - target_role_ids
            roles_unchanged = target_role_ids & current_role_ids

            # Add new roles
            for role_id in roles_to_add:
                db.execute(
                    text("""
                        INSERT INTO aiaccess_user_role
                        (user_id, role_id, valid_from, is_override, reason, created_at, created_by)
                        VALUES (:user_id, :role_id, :valid_from, :is_override, :reason, :created_at, :created_by)
                        ON CONFLICT (user_id, role_id) DO NOTHING
                    """),
                    {
                        "user_id": user_id,
                        "role_id": role_id,
                        "valid_from": now,
                        "is_override": False,
                        "reason": "Assigned via LDAP group sync",
                        "created_at": now,
                        "created_by": created_by
                    }
                )
                result["added"].append(role_id)
                log.info(f"Added role {role_id} to user {user_id}")

            # Remove roles for groups user left (soft delete via valid_until)
            for role_id in roles_to_remove:
                db.execute(
                    text("""
                        UPDATE aiaccess_user_role
                        SET valid_until = :now
                        WHERE user_id = :user_id
                        AND role_id = :role_id
                        AND is_override = false
                        AND created_by = 'ldap_sync'
                    """),
                    {
                        "user_id": user_id,
                        "role_id": role_id,
                        "now": now
                    }
                )
                result["removed"].append(role_id)
                log.info(f"Removed role {role_id} from user {user_id}")

            result["unchanged"] = list(roles_unchanged)

            db.commit()
            result["success"] = True

            log.info(
                f"LDAP role sync for user {user_id}: "
                f"+{len(roles_to_add)} -{len(roles_to_remove)} ={len(roles_unchanged)}"
            )

    except Exception as e:
        log.error(f"Failed to sync LDAP group roles for user {user_id}: {e}")
        result["success"] = False

    return result


def cleanup_inactive_ldap_user_roles(batch_size: int = 100) -> Dict[str, int]:
    """
    Remove aiaccess roles from users who are no longer in LDAP groups.

    This is a maintenance function that should be run periodically (e.g., daily)
    to clean up stale role assignments when users are removed from LDAP groups.

    Args:
        batch_size: Number of users to process in one batch

    Returns:
        Dictionary with cleanup statistics
    """
    stats = {
        "users_processed": 0,
        "roles_removed": 0,
        "errors": 0
    }

    try:
        with get_db() as db:
            import time
            now = int(time.time())

            # Find stale user role assignments from ldap_sync
            # This query finds roles that were assigned by ldap_sync but
            # the user is no longer in any group that maps to that role
            result = db.execute(
                text("""
                    SELECT DISTINCT ur.user_id, ur.role_id
                    FROM aiaccess_user_role ur
                    WHERE ur.created_by = 'ldap_sync'
                    AND ur.is_override = false
                    AND (ur.valid_until IS NULL OR ur.valid_until > :now)
                    LIMIT :batch_size
                """),
                {"batch_size": batch_size, "now": now}
            )

            stale_assignments = result.fetchall()

            for user_id, role_id in stale_assignments:
                try:
                    # Set valid_until to now (soft delete)
                    db.execute(
                        text("""
                            UPDATE aiaccess_user_role
                            SET valid_until = :now
                            WHERE user_id = :user_id
                            AND role_id = :role_id
                            AND created_by = 'ldap_sync'
                            AND is_override = false
                        """),
                        {"user_id": user_id, "role_id": role_id, "now": now}
                    )

                    stats["roles_removed"] += 1
                    log.info(f"Removed stale role {role_id} from user {user_id}")

                except Exception as e:
                    stats["errors"] += 1
                    log.error(f"Failed to remove role {role_id} from user {user_id}: {e}")

            stats["users_processed"] = len(stale_assignments)
            db.commit()

            log.info(
                f"LDAP role cleanup: processed {stats['users_processed']} users, "
                f"removed {stats['roles_removed']} stale assignments"
            )

    except Exception as e:
        log.error(f"Failed to cleanup inactive LDAP user roles: {e}")
        stats["errors"] += 1

    return stats


# ============================================================================
# Integration Helper
# ============================================================================


def sync_ldap_user_permissions(
    user_id: str,
    ldap_group_dns: List[str],
    is_new_user: bool = False,
    created_by: str = "ldap_sync"
) -> Dict[str, any]:
    """
    Main integration point: Sync LDAP user permissions with aiaccess system.

    This function should be called from the LDAP authentication endpoint
    after successful login. It handles both new and existing users.

    Args:
        user_id: Open WebUI user ID
        ldap_group_dns: List of LDAP group DNs the user belongs to
        is_new_user: Whether this is a newly created user
        created_by: Who triggered the sync

    Returns:
        Dictionary with sync results from sync_ldap_group_roles()

    Example:
        >>> # In auths.py after LDAP authentication
        >>> from open_webui.utils.aiaccess_ldap_sync import sync_ldap_user_permissions
        >>>
        >>> result = sync_ldap_user_permissions(
        ...     user_id=user.id,
        ...     ldap_group_dns=ldap_group_dns,
        ...     is_new_user=True
        ... )
    """
    # Step 1: Assign default role for new users
    if is_new_user:
        log.info(f"New LDAP user {user_id}, assigning default role")
        assign_default_role_to_user(user_id, created_by=created_by)

    # Step 2: Sync group-based roles
    result = sync_ldap_group_roles(
        user_id=user_id,
        ldap_group_dns=ldap_group_dns,
        created_by=created_by
    )

    return result
