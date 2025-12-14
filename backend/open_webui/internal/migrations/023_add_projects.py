"""Peewee migrations -- 023_add_projects.py.

Add project table for organizing chats with custom prompts.

Related feature: Projects feature (like Claude Projects)
Related model: open_webui.models.projects.Project

Projects allow users to:
- Organize related chats
- Apply custom system prompts
- Set tone and expertise areas
- Create templates for team sharing
"""

from contextlib import suppress

import peewee as pw
from peewee_migrate import Migrator


with suppress(ImportError):
    import playhouse.postgres_ext as pw_pext


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Create project table."""

    @migrator.create_model
    class Project(pw.Model):
        id = pw.CharField(max_length=255, primary_key=True)
        user_id = pw.CharField(max_length=255, index=True)

        # Basic info
        name = pw.CharField(max_length=255)
        description = pw.TextField(null=True)
        icon = pw.CharField(max_length=255, null=True, default='📁')
        color = pw.CharField(max_length=20, null=True, default='#D97706')

        # Project prompts (custom instructions)
        system_prompt = pw.TextField(null=True)
        user_prompt_prefix = pw.TextField(null=True)
        assistant_tone = pw.CharField(max_length=50, null=True, default='professional')
        expertise_areas = pw.TextField(null=True)  # JSON array stored as text

        # Template features
        is_template = pw.BooleanField(default=False)
        usage_count = pw.IntegerField(default=0)

        # Settings
        enabled = pw.BooleanField(default=True)

        # Metadata
        created_at = pw.BigIntegerField()
        updated_at = pw.BigIntegerField()

        class Meta:
            table_name = "project"


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: drop project table."""

    migrator.remove_model("project")
