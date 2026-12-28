"""Add ai_doc_chunks table with PostgreSQL tsvector GIN index for Hybrid Audit RAG."""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0017_ai_rag_chunks"
down_revision = "0016_master_control_cause_fk"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_doc_chunks",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source_type", sa.String(32), nullable=False),
        sa.Column("source_ref", sa.String(120), nullable=False),
        sa.Column("audit_id", sa.BigInteger(), nullable=True),
        sa.Column("title", sa.String(240), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("search_vec", postgresql.TSVECTOR(), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )
    op.create_index("ix_ai_chunks_source_type", "ai_doc_chunks", ["source_type"])
    op.create_index("ix_ai_chunks_source_ref", "ai_doc_chunks", ["source_ref"])
    op.create_index("ix_ai_chunks_audit_id", "ai_doc_chunks", ["audit_id"])
    op.execute("CREATE INDEX IF NOT EXISTS ix_ai_chunks_fts ON ai_doc_chunks USING gin (search_vec);")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_ai_chunks_fts;")
    op.drop_table("ai_doc_chunks")
