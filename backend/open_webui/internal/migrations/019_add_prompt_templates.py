"""Peewee migrations -- 019_add_prompt_templates.py.

Add prompt_template table for reusable system prompts with icons.

Related feature: Admin Settings > Prompts tab
Related model: open_webui.models.prompt_templates.PromptTemplate
"""

from contextlib import suppress

import peewee as pw
from peewee_migrate import Migrator


with suppress(ImportError):
    import playhouse.postgres_ext as pw_pext


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Create prompt_template table."""

    @migrator.create_model
    class PromptTemplate(pw.Model):
        id = pw.CharField(max_length=255, primary_key=True)
        owner_id = pw.CharField(max_length=255, index=True)

        # Content
        name = pw.CharField(max_length=255)
        description = pw.TextField(null=True)
        icon = pw.CharField(max_length=255, null=True)
        system_prompt = pw.TextField()

        # Metadata
        usage_count = pw.IntegerField(default=0)
        created_at = pw.BigIntegerField()
        updated_at = pw.BigIntegerField()

        class Meta:
            table_name = "prompt_template"


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: drop prompt_template table."""

    migrator.remove_model("prompt_template")
