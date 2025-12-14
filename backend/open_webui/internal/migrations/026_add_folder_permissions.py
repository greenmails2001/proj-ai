"""Peewee migrations -- 026_add_folder_permissions.py.

Add folder_chat and folder_user_permission tables.

Tables:
- folder_chat: Many-to-many between folders and chats
- folder_user_permission: Per-user permissions for folder sharing

Key Difference from other permissions:
- Folders are shared with USERS (not groups)
- Owner has implicit full permissions

Related feature: Admin Settings > Folders tab (User sharing)
Related model: open_webui.models.folders (extended)
"""

from contextlib import suppress

import peewee as pw
from peewee_migrate import Migrator


with suppress(ImportError):
    import playhouse.postgres_ext as pw_pext


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Create folder association and permission tables."""

    # 1. Folder <-> Chat (many-to-many)
    @migrator.create_model
    class FolderChat(pw.Model):
        folder_id = pw.CharField(max_length=255, index=True)
        chat_id = pw.CharField(max_length=255, index=True)
        added_at = pw.BigIntegerField()

        class Meta:
            table_name = "folder_chat"
            primary_key = pw.CompositeKey("folder_id", "chat_id")
            indexes = (
                (("folder_id",), False),
                (("chat_id",), False),
            )

    # 2. Folder <-> User Permissions (RBAC)
    # NOTE: Unlike other resources, folders are shared with USERS, not GROUPS
    @migrator.create_model
    class FolderUserPermission(pw.Model):
        folder_id = pw.CharField(max_length=255, index=True)
        user_id = pw.CharField(max_length=255, index=True)

        # Permission flags (no "can_use" for folders)
        can_view = pw.BooleanField(default=True)
        can_edit = pw.BooleanField(default=False)
        can_delete = pw.BooleanField(default=False)

        granted_at = pw.BigIntegerField()

        class Meta:
            table_name = "folder_user_permission"
            primary_key = pw.CompositeKey("folder_id", "user_id")
            indexes = (
                (("folder_id",), False),
                (("user_id",), False),
            )


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: drop folder association tables."""

    migrator.remove_model("folder_user_permission")
    migrator.remove_model("folder_chat")
