"""Extend user model with category, matricule, suspended_at and add network tables.

Revision ID: 0003_identity_extension
Revises: 0002_routers
Create Date: 2026-12-07
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0003_identity_extension"
down_revision = "0002_routers"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Note: L'extension btree_gist doit être préinstallée manuellement par l'administrateur PostgreSQL
    # Commande: CREATE EXTENSION IF NOT EXISTS btree_gist;
    # La contrainte d'exclusion nécessite cette extension.

    # Step 1: Add new columns to users table
    op.add_column("users", sa.Column("category", sa.String(32), nullable=False, server_default="none"))
    op.add_column("users", sa.Column("matricule", sa.String(64), nullable=True))
    op.add_column("users", sa.Column("suspended_at", sa.DateTime(timezone=True), nullable=True))

    # Step 2: Add constraints to users table
    op.execute("ALTER TABLE users ADD CONSTRAINT chk_users_category CHECK (category IN ('student', 'teacher', 'staff', 'administrator', 'none'))")
    op.execute("CREATE UNIQUE INDEX uq_users_matricule ON users (matricule) WHERE matricule IS NOT NULL")

    # Step 3: Categorize existing accounts
    op.execute("UPDATE users SET category = 'administrator' WHERE username = 'admin.mikrotik'")
    # Other existing accounts remain as 'none' (to be defined manually)

    # Step 4: Create network_access_profiles table
    op.create_table(
        "network_access_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False, server_default=""),
        sa.Column("download_rate_kbps", sa.Integer(), nullable=True),
        sa.Column("upload_rate_kbps", sa.Integer(), nullable=True),
        sa.Column("session_timeout_minutes", sa.Integer(), nullable=True),
        sa.Column("daily_quota_mb", sa.Integer(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id", name="pk_network_access_profiles"),
        sa.UniqueConstraint("name", name="uq_network_access_profiles_name"),
    )
    op.create_index("ix_network_access_profiles_is_active", "network_access_profiles", ["is_active"])

    # Step 5: Create user_network_assignments table
    op.create_table(
        "user_network_assignments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("network_profile_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["network_profile_id"], ["network_access_profiles.id"], name="fk_user_network_assignments_network_profile_id_network_access_profiles", ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_user_network_assignments_user_id_users", ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name="pk_user_network_assignments"),
    )
    op.create_index("ix_user_network_assignments_user_id", "user_network_assignments", ["user_id"])
    op.create_index("ix_user_network_assignments_is_active", "user_network_assignments", ["is_active"])
    op.execute("ALTER TABLE user_network_assignments ADD CONSTRAINT chk_user_network_assignments_ends_at CHECK (ends_at IS NULL OR ends_at > starts_at)")
    # Note: Exclusion constraint requires btree_gist extension (must be preinstalled)
    # Uses tstzrange for timezone-aware timestamps, semi-open interval [starts_at, ends_at)
    op.execute("ALTER TABLE user_network_assignments ADD CONSTRAINT ex_user_network_assignments_no_overlap EXCLUDE USING gist (user_id WITH =, tstzrange(starts_at, ends_at) WITH &&)")

    # Step 6: Create radius_accounting table
    op.create_table(
        "radius_accounting",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("radius_session_id", sa.String(length=64), nullable=False),
        sa.Column("nas_identifier", sa.String(length=128), nullable=False),  # NAS IP or identifier (immutable)
        sa.Column("username", sa.String(length=64), nullable=True),  # Username for lookup
        sa.Column("router_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("framed_ip_address", sa.String(length=45), nullable=True),
        sa.Column("calling_station_id", sa.String(length=64), nullable=True),
        sa.Column("event_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("session_start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("session_stop_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("acct_session_time", sa.Integer(), nullable=True),
        sa.Column("input_octets", sa.BigInteger(), nullable=True),  # Use BIGINT for RADIUS volumes
        sa.Column("output_octets", sa.BigInteger(), nullable=True),
        sa.Column("input_gigawords", sa.Integer(), nullable=True),
        sa.Column("output_gigawords", sa.Integer(), nullable=True),
        sa.Column("terminate_cause", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["router_id"], ["routers.id"], name="fk_radius_accounting_router_id_routers", ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_radius_accounting_user_id_users", ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name="pk_radius_accounting"),
    )
    op.create_index("ix_radius_accounting_user_id", "radius_accounting", ["user_id"])
    op.create_index("ix_radius_accounting_router_id", "radius_accounting", ["router_id"])
    op.create_index("ix_radius_accounting_session_start_time", "radius_accounting", ["session_start_time"])
    op.execute("ALTER TABLE radius_accounting ADD CONSTRAINT uq_radius_accounting_session UNIQUE (radius_session_id, nas_identifier)")


def downgrade() -> None:
    # Step 1: Drop radius_accounting table
    op.execute("ALTER TABLE radius_accounting DROP CONSTRAINT IF EXISTS uq_radius_accounting_session")
    op.drop_index("ix_radius_accounting_session_start_time", table_name="radius_accounting")
    op.drop_index("ix_radius_accounting_router_id", table_name="radius_accounting")
    op.drop_index("ix_radius_accounting_user_id", table_name="radius_accounting")
    op.drop_table("radius_accounting")

    # Step 2: Drop user_network_assignments table
    op.execute("ALTER TABLE user_network_assignments DROP CONSTRAINT IF EXISTS ex_user_network_assignments_no_overlap")
    op.execute("ALTER TABLE user_network_assignments DROP CONSTRAINT IF EXISTS chk_user_network_assignments_ends_at")
    op.drop_index("ix_user_network_assignments_is_active", table_name="user_network_assignments")
    op.drop_index("ix_user_network_assignments_user_id", table_name="user_network_assignments")
    op.drop_table("user_network_assignments")

    # Step 3: Drop network_access_profiles table
    op.drop_index("ix_network_access_profiles_is_active", table_name="network_access_profiles")
    op.drop_table("network_access_profiles")

    # Step 4: Remove constraints from users table
    op.execute("DROP INDEX IF EXISTS uq_users_matricule")
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS chk_users_category")

    # Step 5: Remove columns from users table
    op.drop_column("users", "suspended_at")
    op.drop_column("users", "matricule")
    op.drop_column("users", "category")

    # Step 6: Drop btree_gist extension (optional, keeping it doesn't hurt)
    # op.execute("DROP EXTENSION IF EXISTS btree_gist")
