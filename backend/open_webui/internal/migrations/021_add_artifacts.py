"""Peewee migrations -- 021_add_artifacts.py.

Add artifact table for reusable code snippets, templates, and configs.

Related feature: Admin Settings > Artifacts tab
Related model: open_webui.models.artifacts.Artifact

Artifact types:
- code: Code snippets (.py, .js, .ts)
- config: Configuration files (.json, .yml, .env)
- style: CSS/themes (.css, .scss)
- template: File templates (.md, .txt)
- component: UI components (.svelte, .vue)
"""

from contextlib import suppress

import peewee as pw
from peewee_migrate import Migrator


with suppress(ImportError):
    import playhouse.postgres_ext as pw_pext


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Create artifact table."""

    @migrator.create_model
    class Artifact(pw.Model):
        id = pw.CharField(max_length=255, primary_key=True)
        owner_id = pw.CharField(max_length=255, index=True)

        # Content
        name = pw.CharField(max_length=255)
        description = pw.TextField(null=True)
        type = pw.CharField(max_length=50, index=True)  # 'code', 'config', 'style', 'template', 'component'
        language = pw.CharField(max_length=50, null=True)  # 'python', 'javascript', 'css', etc.
        content = pw.TextField()

        # Metadata
        usage_count = pw.IntegerField(default=0)
        created_at = pw.BigIntegerField()
        updated_at = pw.BigIntegerField()

        class Meta:
            table_name = "artifact"


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: drop artifact table."""

    migrator.remove_model("artifact")
