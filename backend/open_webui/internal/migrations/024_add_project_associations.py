"""Peewee migrations -- 024_add_project_associations.py.

Add association tables and permissions for projects.

Tables:
- project_chat: Many-to-many between projects and chats
- project_prompt_template: Many-to-many between projects and prompt templates
- project_artifact: Many-to-many between projects and artifacts
- project_group_permission: RBAC for project templates

Related feature: Admin Settings > Projects tab
"""

from contextlib import suppress

import peewee as pw
from peewee_migrate import Migrator


with suppress(ImportError):
    import playhouse.postgres_ext as pw_pext


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Create project association tables."""

    # 1. Project <-> Chat (many-to-many)
    @migrator.create_model
    class ProjectChat(pw.Model):
        project_id = pw.CharField(max_length=255, index=True)
        chat_id = pw.CharField(max_length=255, index=True)
        added_at = pw.BigIntegerField()

        class Meta:
            table_name = "project_chat"
            primary_key = pw.CompositeKey("project_id", "chat_id")
            indexes = (
                (("project_id",), False),
                (("chat_id",), False),
            )

    # 2. Project <-> Prompt Template (many-to-many)
    @migrator.create_model
    class ProjectPromptTemplate(pw.Model):
        project_id = pw.CharField(max_length=255, index=True)
        prompt_template_id = pw.CharField(max_length=255, index=True)
        added_at = pw.BigIntegerField()

        class Meta:
            table_name = "project_prompt_template"
            primary_key = pw.CompositeKey("project_id", "prompt_template_id")
            indexes = (
                (("project_id",), False),
                (("prompt_template_id",), False),
            )

    # 3. Project <-> Artifact (many-to-many)
    @migrator.create_model
    class ProjectArtifact(pw.Model):
        project_id = pw.CharField(max_length=255, index=True)
        artifact_id = pw.CharField(max_length=255, index=True)
        added_at = pw.BigIntegerField()

        class Meta:
            table_name = "project_artifact"
            primary_key = pw.CompositeKey("project_id", "artifact_id")
            indexes = (
                (("project_id",), False),
                (("artifact_id",), False),
            )

    # 4. Project Template Permissions (RBAC)
    @migrator.create_model
    class ProjectGroupPermission(pw.Model):
        project_id = pw.CharField(max_length=255, index=True)
        group_id = pw.CharField(max_length=255, index=True)

        # Permission flags
        can_view = pw.BooleanField(default=True)
        can_use = pw.BooleanField(default=True)
        can_edit = pw.BooleanField(default=False)
        can_delete = pw.BooleanField(default=False)

        granted_at = pw.BigIntegerField()

        class Meta:
            table_name = "project_group_permission"
            primary_key = pw.CompositeKey("project_id", "group_id")
            indexes = (
                (("project_id",), False),
                (("group_id",), False),
            )


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: drop all project association tables."""

    migrator.remove_model("project_group_permission")
    migrator.remove_model("project_artifact")
    migrator.remove_model("project_prompt_template")
    migrator.remove_model("project_chat")
