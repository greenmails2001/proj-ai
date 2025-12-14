"""Peewee migrations -- 022_add_artifact_permissions.py.

Add artifact_group_permission table for RBAC.

Related feature: Admin Settings > Artifacts tab (Group sharing)
Related model: open_webui.models.artifacts.ArtifactGroupPermission
"""

from contextlib import suppress

import peewee as pw
from peewee_migrate import Migrator


with suppress(ImportError):
    import playhouse.postgres_ext as pw_pext


def migrate(migrator: Migrator, database: pw.Database, *, fake=False):
    """Create artifact_group_permission table."""

    @migrator.create_model
    class ArtifactGroupPermission(pw.Model):
        artifact_id = pw.CharField(max_length=255, index=True)
        group_id = pw.CharField(max_length=255, index=True)

        # Permission flags
        can_view = pw.BooleanField(default=True)
        can_use = pw.BooleanField(default=True)
        can_edit = pw.BooleanField(default=False)
        can_delete = pw.BooleanField(default=False)

        granted_at = pw.BigIntegerField()

        class Meta:
            table_name = "artifact_group_permission"
            primary_key = pw.CompositeKey("artifact_id", "group_id")
            indexes = (
                (("artifact_id",), False),
                (("group_id",), False),
            )


def rollback(migrator: Migrator, database: pw.Database, *, fake=False):
    """Rollback: drop artifact_group_permission table."""

    migrator.remove_model("artifact_group_permission")
