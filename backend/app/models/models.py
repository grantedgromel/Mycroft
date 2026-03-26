import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Float, ForeignKey,
    DateTime, UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Podcast(Base):
    __tablename__ = "podcasts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(Text, nullable=False)
    publisher = Column(Text)
    rss_url = Column(Text)
    listennotes_id = Column(Text, unique=True)
    description = Column(Text)
    image_url = Column(Text)
    category = Column(ARRAY(Text), default=[])
    active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    episodes = relationship("Episode", back_populates="podcast", cascade="all, delete-orphan")


class Episode(Base):
    __tablename__ = "episodes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    podcast_id = Column(UUID(as_uuid=True), ForeignKey("podcasts.id", ondelete="CASCADE"), nullable=False)
    title = Column(Text, nullable=False)
    published_at = Column(DateTime(timezone=True))
    audio_url = Column(Text)
    duration_sec = Column(Integer)
    listennotes_id = Column(Text, unique=True)
    status = Column(String(50), default="discovered")
    error_message = Column(Text)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    podcast = relationship("Podcast", back_populates="episodes")
    transcript = relationship("Transcript", back_populates="episode", uselist=False, cascade="all, delete-orphan")
    summary = relationship("Summary", back_populates="episode", uselist=False, cascade="all, delete-orphan")
    theme_links = relationship("ThemeEpisode", back_populates="episode", cascade="all, delete-orphan")

    __table_args__ = (
        UniqueConstraint("podcast_id", "title", "published_at", name="uq_episode_dedup"),
        Index("ix_episodes_status", "status"),
        Index("ix_episodes_published_at", "published_at"),
    )


class Transcript(Base):
    __tablename__ = "transcripts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    episode_id = Column(UUID(as_uuid=True), ForeignKey("episodes.id", ondelete="CASCADE"), unique=True, nullable=False)
    raw_text = Column(Text, nullable=False)
    word_count = Column(Integer)
    language = Column(String(10))
    created_at = Column(DateTime(timezone=True), default=utcnow)

    episode = relationship("Episode", back_populates="transcript")
    chunks = relationship("Chunk", back_populates="transcript", cascade="all, delete-orphan")


class Summary(Base):
    __tablename__ = "summaries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    episode_id = Column(UUID(as_uuid=True), ForeignKey("episodes.id", ondelete="CASCADE"), unique=True, nullable=False)
    summary_text = Column(Text, nullable=False)
    key_claims = Column(JSONB, default=[])
    topics = Column(ARRAY(Text), default=[])
    speakers = Column(JSONB, default=[])
    created_at = Column(DateTime(timezone=True), default=utcnow)

    episode = relationship("Episode", back_populates="summary")


class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transcript_id = Column(UUID(as_uuid=True), ForeignKey("transcripts.id", ondelete="CASCADE"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    embedding = Column(Vector(1536))
    created_at = Column(DateTime(timezone=True), default=utcnow)

    transcript = relationship("Transcript", back_populates="chunks")

    __table_args__ = (
        Index("ix_chunks_embedding", "embedding", postgresql_using="ivfflat",
              postgresql_with={"lists": 100},
              postgresql_ops={"embedding": "vector_cosine_ops"}),
    )


class Theme(Base):
    __tablename__ = "themes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    label = Column(Text, nullable=False)
    description = Column(Text)
    first_seen = Column(DateTime(timezone=True))
    last_seen = Column(DateTime(timezone=True))
    episode_count = Column(Integer, default=0)
    status = Column(String(20), default="active")  # active, dormant
    velocity_4w = Column(Float, default=0.0)
    velocity_12w = Column(Float, default=0.0)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    episode_links = relationship("ThemeEpisode", back_populates="theme", cascade="all, delete-orphan")


class ThemeEpisode(Base):
    __tablename__ = "theme_episodes"

    theme_id = Column(UUID(as_uuid=True), ForeignKey("themes.id", ondelete="CASCADE"), primary_key=True)
    episode_id = Column(UUID(as_uuid=True), ForeignKey("episodes.id", ondelete="CASCADE"), primary_key=True)
    relevance = Column(Float, default=0.0)

    theme = relationship("Theme", back_populates="episode_links")
    episode = relationship("Episode", back_populates="theme_links")


class WeeklySynthesis(Base):
    __tablename__ = "weekly_syntheses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    week_start = Column(DateTime(timezone=True), nullable=False, unique=True)
    briefing_text = Column(Text, nullable=False)
    episode_count = Column(Integer)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class QueryHistory(Base):
    __tablename__ = "query_history"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    query_text = Column(Text, nullable=False)
    response_text = Column(Text, nullable=False)
    sources = Column(JSONB, default=[])
    created_at = Column(DateTime(timezone=True), default=utcnow)
