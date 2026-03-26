"""Initial schema

Revision ID: 001
Revises: None
Create Date: 2026-03-26
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')

    op.create_table(
        "podcasts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("publisher", sa.Text),
        sa.Column("rss_url", sa.Text),
        sa.Column("listennotes_id", sa.Text, unique=True),
        sa.Column("description", sa.Text),
        sa.Column("image_url", sa.Text),
        sa.Column("category", sa.ARRAY(sa.Text), server_default="{}"),
        sa.Column("active", sa.Boolean, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "episodes",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("podcast_id", UUID(as_uuid=True), sa.ForeignKey("podcasts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.Column("audio_url", sa.Text),
        sa.Column("duration_sec", sa.Integer),
        sa.Column("listennotes_id", sa.Text, unique=True),
        sa.Column("status", sa.String(50), server_default="discovered"),
        sa.Column("error_message", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.UniqueConstraint("podcast_id", "title", "published_at", name="uq_episode_dedup"),
        sa.Index("ix_episodes_status", "status"),
        sa.Index("ix_episodes_published_at", "published_at"),
    )

    op.create_table(
        "transcripts",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("episode_id", UUID(as_uuid=True), sa.ForeignKey("episodes.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("raw_text", sa.Text, nullable=False),
        sa.Column("word_count", sa.Integer),
        sa.Column("language", sa.String(10)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "summaries",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("episode_id", UUID(as_uuid=True), sa.ForeignKey("episodes.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("summary_text", sa.Text, nullable=False),
        sa.Column("key_claims", JSONB, server_default="[]"),
        sa.Column("topics", sa.ARRAY(sa.Text), server_default="{}"),
        sa.Column("speakers", JSONB, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.execute("CREATE TABLE chunks (id UUID PRIMARY KEY DEFAULT uuid_generate_v4(), transcript_id UUID NOT NULL REFERENCES transcripts(id) ON DELETE CASCADE, chunk_index INTEGER NOT NULL, text TEXT NOT NULL, embedding vector(1536), created_at TIMESTAMPTZ DEFAULT now())")

    op.create_table(
        "themes",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("label", sa.Text, nullable=False),
        sa.Column("description", sa.Text),
        sa.Column("first_seen", sa.DateTime(timezone=True)),
        sa.Column("last_seen", sa.DateTime(timezone=True)),
        sa.Column("episode_count", sa.Integer, server_default="0"),
        sa.Column("status", sa.String(20), server_default="active"),
        sa.Column("velocity_4w", sa.Float, server_default="0.0"),
        sa.Column("velocity_12w", sa.Float, server_default="0.0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "theme_episodes",
        sa.Column("theme_id", UUID(as_uuid=True), sa.ForeignKey("themes.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("episode_id", UUID(as_uuid=True), sa.ForeignKey("episodes.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("relevance", sa.Float, server_default="0.0"),
    )

    op.create_table(
        "weekly_syntheses",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("week_start", sa.DateTime(timezone=True), nullable=False, unique=True),
        sa.Column("briefing_text", sa.Text, nullable=False),
        sa.Column("episode_count", sa.Integer),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )

    op.create_table(
        "query_history",
        sa.Column("id", UUID(as_uuid=True), primary_key=True, server_default=sa.text("uuid_generate_v4()")),
        sa.Column("query_text", sa.Text, nullable=False),
        sa.Column("response_text", sa.Text, nullable=False),
        sa.Column("sources", JSONB, server_default="[]"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
    )


def downgrade() -> None:
    op.drop_table("query_history")
    op.drop_table("weekly_syntheses")
    op.drop_table("theme_episodes")
    op.drop_table("themes")
    op.drop_table("chunks")
    op.drop_table("summaries")
    op.drop_table("transcripts")
    op.drop_table("episodes")
    op.drop_table("podcasts")
