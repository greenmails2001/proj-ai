"""Peewee migrations -- 020_add_prompt_template_permissions.py.

Add prompt_template_group_permission table for RBAC.

Related feature: Admin Settings > Prompts tab (Group sharing)
Related model: open_webui.models.prompt_templates.PromptTemplateGroupPermission
"""

from contextlib import suppress

import peewee as pw
from peewee_migrate import Migrator


with suppress(ImportError):
    import playhouse.postgres_ext as pw_pext


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Create prompt_template_group_permission table."""

    @migrator.create_model
    class PromptTemplateGroupPermission(pw.Model):
        prompt_template_id = pw.CharField(max_length=255, index=True)
        group_id = pw.CharField(max_length=255, index=True)

        # Permission flags
        can_view = pw.BooleanField(default=True)
        can_use = pw.BooleanField(default=True)
        can_edit = pw.BooleanField(default=False)
        can_delete = pw.BooleanField(default=False)

        granted_at = pw.BigIntegerField()

        class Meta:
            table_name = "prompt_template_group_permission"
            primary_key = pw.CompositeKey("prompt_template_id", "group_id")
            indexes = (
                (("prompt_template_id",), False),
                (("group_id",), False),
            )


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: drop prompt_template_group_permission table."""

    migrator.remove_model("prompt_template_group_permission")
