"""initial slice tables

Revision ID: 001
Revises:
Create Date: 2026-11-29
"""

from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "template",
        sa.Column("id", sa.String(128), primary_key=True),
        sa.Column("name", sa.String(256)),
        sa.Column("category", sa.String(64)),
    )
    op.create_table(
        "template_version",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("template_id", sa.String(128), sa.ForeignKey("template.id")),
        sa.Column("template_version", sa.String(32)),
        sa.Column("content_json", sa.Text()),
    )
    op.create_table(
        "render_artifact",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("checksum", sa.String(64)),
        sa.Column("width_dots", sa.Integer()),
        sa.Column("height_dots", sa.Integer()),
        sa.Column("preview_path", sa.String(512)),
        sa.Column("print_path", sa.String(512)),
        sa.Column("svg_path", sa.String(512), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
    )
    op.create_table(
        "print_job",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("idempotency_key", sa.String(128), nullable=True, unique=True),
        sa.Column("template_id", sa.String(128)),
        sa.Column("template_version", sa.String(32)),
        sa.Column("input_json", sa.Text()),
        sa.Column("artifact_id", sa.String(64), sa.ForeignKey("render_artifact.id")),
        sa.Column("state", sa.String(32)),
        sa.Column("printer_id", sa.String(128)),
        sa.Column("copy_count", sa.Integer()),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True)),
    )


def downgrade() -> None:
    op.drop_table("print_job")
    op.drop_table("render_artifact")
    op.drop_table("template_version")
    op.drop_table("template")