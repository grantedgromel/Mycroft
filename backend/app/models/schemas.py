from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from uuid import UUID


# --- Podcast Schemas ---

class PodcastCreate(BaseModel):
    title: str
    publisher: Optional[str] = None
    rss_url: Optional[str] = None
    listennotes_id: Optional[str] = None
    description: Optional[str] = None
    image_url: Optional[str] = None
    category: list[str] = []


class PodcastUpdate(BaseModel):
    title: Optional[str] = None
    category: Optional[list[str]] = None
    active: Optional[bool] = None


class PodcastResponse(BaseModel):
    id: UUID
    title: str
    publisher: Optional[str]
    rss_url: Optional[str]
    listennotes_id: Optional[str]
    description: Optional[str]
    image_url: Optional[str]
    category: list[str]
    active: bool
    created_at: datetime
    episode_count: int = 0

    model_config = {"from_attributes": True}


# --- Episode Schemas ---

class EpisodeBrief(BaseModel):
    id: UUID
    podcast_id: UUID
    podcast_title: Optional[str] = None
    title: str
    published_at: Optional[datetime]
    duration_sec: Optional[int]
    status: str
    topics: list[str] = []
    excerpt: Optional[str] = None

    model_config = {"from_attributes": True}


class SpeakerInfo(BaseModel):
    name: str
    role: Optional[str] = None
    affiliation: Optional[str] = None


class ClaimInfo(BaseModel):
    claim: str
    confidence: float = 0.0
    entities: list[str] = []


class EpisodeDetail(BaseModel):
    id: UUID
    podcast_id: UUID
    podcast_title: Optional[str] = None
    title: str
    published_at: Optional[datetime]
    audio_url: Optional[str]
    duration_sec: Optional[int]
    status: str
    error_message: Optional[str] = None
    summary_text: Optional[str] = None
    key_claims: list[ClaimInfo] = []
    topics: list[str] = []
    speakers: list[SpeakerInfo] = []
    transcript_text: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Theme Schemas ---

class ThemeResponse(BaseModel):
    id: UUID
    label: str
    description: Optional[str]
    first_seen: Optional[datetime]
    last_seen: Optional[datetime]
    episode_count: int
    status: str
    velocity_4w: float
    velocity_12w: float
    velocity_label: str = "stable"  # accelerating, stable, dormant, emerging
    created_at: datetime

    model_config = {"from_attributes": True}


class ThemeDetail(ThemeResponse):
    episodes: list[EpisodeBrief] = []
    claims: list[ClaimInfo] = []
    narrative: Optional[str] = None


# --- Synthesis Schemas ---

class SynthesisResponse(BaseModel):
    id: UUID
    week_start: datetime
    briefing_text: str
    episode_count: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


class CustomSynthesisRequest(BaseModel):
    episode_ids: list[UUID]


# --- Search / Query Schemas ---

class SearchRequest(BaseModel):
    query: str
    podcast_ids: Optional[list[UUID]] = None
    category: Optional[list[str]] = None
    date_from: Optional[datetime] = None
    date_to: Optional[datetime] = None
    limit: int = Field(default=20, le=100)
    offset: int = 0


class SearchResult(BaseModel):
    episode_id: UUID
    episode_title: str
    podcast_title: str
    chunk_text: str
    relevance: float
    published_at: Optional[datetime]


class QueryRequest(BaseModel):
    query: str


class QueryResponse(BaseModel):
    id: UUID
    query_text: str
    response_text: str
    sources: list[dict]
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Pipeline Schemas ---

class PipelineStatus(BaseModel):
    episodes_discovered: int = 0
    episodes_downloading: int = 0
    episodes_transcribing: int = 0
    episodes_analyzing: int = 0
    episodes_complete: int = 0
    episodes_failed: int = 0
    last_successful_run: Optional[datetime] = None
    failures: list[dict] = []


# --- Pagination ---

class PaginatedResponse(BaseModel):
    items: list
    total: int
    limit: int
    offset: int
