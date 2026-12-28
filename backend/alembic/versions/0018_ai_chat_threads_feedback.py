"""Add persistent AI chat threads, messages, and feedback columns."""
from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0018_ai_chat_threads_feedback"
down_revision = "0017_ai_rag_chunks"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "ai_chat_threads",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("user_email", sa.String(length=320), nullable=False),
        sa.Column("title", sa.String(length=240), nullable=False, server_default="New Conversation"),
        sa.Column("compressed_context", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.Column("updated_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
    )
    op.create_index("ix_ai_chat_threads_user_email", "ai_chat_threads", ["user_email"])

    op.create_table(
        "ai_chat_messages",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("thread_id", sa.BigInteger(), sa.ForeignKey("ai_chat_threads.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("provider", sa.String(length=120), nullable=True),
        sa.Column("grounding", sa.String(length=24), nullable=True),
        sa.Column("sources_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("follow_ups_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'[]'::jsonb")),
        sa.Column("context_usage_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("feedback", sa.String(length=8), nullable=True),
        sa.Column("created_at_utc", sa.DateTime(timezone=True), nullable=False, server_default=sa.text("NOW()")),
        sa.CheckConstraint("role IN ('user','assistant')", name="ck_ai_msg_role"),
        sa.CheckConstraint("feedback IS NULL OR feedback IN ('UP','DOWN')", name="ck_ai_msg_feedback"),
    )
    op.create_index("ix_ai_chat_messages_thread_id", "ai_chat_messages", ["thread_id"])


def downgrade() -> None:
    op.drop_index("ix_ai_chat_messages_thread_id", table_name="ai_chat_messages")
    op.drop_table("ai_chat_messages")
    op.drop_index("ix_ai_chat_threads_user_email", table_name="ai_chat_threads")
    op.drop_table("ai_chat_threads")
