"""Add encrypted RouterOS inventory.

Revision ID: 0002_routers
Revises: 0001_identity
Create Date: 2026-12-07
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_routers"
down_revision = "0001_identity"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add the Phase 2C permissions to existing catalogs and built-in roles.
    # This is additive: custom roles and their grants are preserved.
    op.execute("""
        INSERT INTO permissions (id, code, description)
        SELECT gen_random_uuid(), permission.code, permission.description
        FROM (VALUES
            ('routers.read', 'Consulter les routeurs'),
            ('routers.manage', 'Gérer les routeurs'),
            ('router.config.read', 'Consulter la configuration des routeurs'),
            ('router.config.write', 'Modifier la configuration des routeurs')
        ) AS permission(code, description)
        WHERE NOT EXISTS (
            SELECT 1 FROM permissions existing WHERE existing.code = permission.code
        )
    """)
    op.execute("""
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT roles.id, permissions.id
        FROM roles
        JOIN permissions ON permissions.code IN (
            'routers.read', 'routers.manage', 'router.config.read', 'router.config.write'
        )
        WHERE roles.name = 'admin'
        ON CONFLICT DO NOTHING
    """)
    op.execute("""
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT roles.id, permissions.id
        FROM roles
        JOIN permissions ON permissions.code IN (
            'routers.read', 'routers.manage', 'router.config.read', 'router.config.write'
        )
        WHERE roles.name = 'operator'
        ON CONFLICT DO NOTHING
    """)
    op.execute("""
        INSERT INTO role_permissions (role_id, permission_id)
        SELECT roles.id, permissions.id
        FROM roles
        JOIN permissions ON permissions.code IN ('routers.read', 'router.config.read')
        WHERE roles.name = 'reader'
        ON CONFLICT DO NOTHING
    """)

    op.create_table(
        "routers",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("host", sa.String(length=255), nullable=False),
        sa.Column("port", sa.Integer(), server_default="8728", nullable=False),
        sa.Column("username", sa.String(length=64), nullable=False),
        sa.Column("password_encrypted", sa.String(length=512), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("is_mock", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("last_connected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_routers"),
        sa.UniqueConstraint("name", name="uq_routers_name"),
    )
    op.create_index("ix_routers_is_active", "routers", ["is_active"], unique=False)
    op.create_index("ix_routers_host", "routers", ["host"], unique=False)


def downgrade() -> None:
    op.execute("""
        DELETE FROM role_permissions
        WHERE permission_id IN (
            SELECT id FROM permissions WHERE code IN (
                'routers.read', 'routers.manage', 'router.config.read', 'router.config.write'
            )
        )
    """)
    op.execute("""
        DELETE FROM permissions
        WHERE code IN ('routers.read', 'routers.manage', 'router.config.read', 'router.config.write')
    """)
    op.drop_index("ix_routers_host", table_name="routers")
    op.drop_index("ix_routers_is_active", table_name="routers")
    op.drop_table("routers")
