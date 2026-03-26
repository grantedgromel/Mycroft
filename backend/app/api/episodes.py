from uuid import UUID
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.models.models import Episode, Podcast, Summary, Transcript
from app.models.schemas import EpisodeBrief, EpisodeDetail, PaginatedResponse
from app.tasks.pipeline import process_episode

router = APIRouter(prefix="/api/episodes", tags=["episodes"])


@router.get("")
async def list_episodes(
    podcast_id: Optional[UUID] = None,
    category: Optional[str] = None,
    topic: Optional[str] = None,
    speaker: Optional[str] = None,
    status: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    q: Optional[str] = None,
    limit: int = Query(default=20, le=100),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    stmt = (
        select(Episode, Podcast.title.label("podcast_title"), Summary)
        .join(Podcast, Episode.podcast_id == Podcast.id)
        .outerjoin(Summary, Episode.id == Summary.episode_id)
    )

    if podcast_id:
        stmt = stmt.where(Episode.podcast_id == podcast_id)
    if status:
        stmt = stmt.where(Episode.status == status)
    if date_from:
        stmt = stmt.where(Episode.published_at >= date_from)
    if date_to:
        stmt = stmt.where(Episode.published_at <= date_to)
    if category:
        stmt = stmt.where(Podcast.category.any(category))
    if topic and topic.strip():
        stmt = stmt.where(Summary.topics.any(topic))
    if q:
        stmt = stmt.where(or_(
            Episode.title.ilike(f"%{q}%"),
            Summary.summary_text.ilike(f"%{q}%"),
        ))

    # Count
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = (await db.execute(count_stmt)).scalar() or 0

    stmt = stmt.order_by(Episode.published_at.desc().nullslast()).limit(limit).offset(offset)
    result = await db.execute(stmt)

    items = []
    for episode, podcast_title, summary in result.all():
        excerpt = None
        topics = []
        if summary:
            topics = summary.topics or []
            if summary.summary_text:
                sentences = summary.summary_text.split(". ")
                excerpt = ". ".join(sentences[:2]) + "." if sentences else None

        items.append(EpisodeBrief(
            id=episode.id,
            podcast_id=episode.podcast_id,
            podcast_title=podcast_title,
            title=episode.title,
            published_at=episode.published_at,
            duration_sec=episode.duration_sec,
            status=episode.status,
            topics=topics,
            excerpt=excerpt,
        ))

    return PaginatedResponse(items=items, total=total, limit=limit, offset=offset)


@router.get("/{episode_id}", response_model=EpisodeDetail)
async def get_episode(episode_id: UUID, db: AsyncSession = Depends(get_db)):
    stmt = (
        select(Episode, Podcast.title.label("podcast_title"))
        .join(Podcast, Episode.podcast_id == Podcast.id)
        .where(Episode.id == episode_id)
    )
    result = (await db.execute(stmt)).one_or_none()
    if not result:
        raise HTTPException(404, "Episode not found")

    episode, podcast_title = result

    summary = (await db.execute(
        select(Summary).where(Summary.episode_id == episode_id)
    )).scalar_one_or_none()

    transcript = (await db.execute(
        select(Transcript).where(Transcript.episode_id == episode_id)
    )).scalar_one_or_none()

    return EpisodeDetail(
        id=episode.id,
        podcast_id=episode.podcast_id,
        podcast_title=podcast_title,
        title=episode.title,
        published_at=episode.published_at,
        audio_url=episode.audio_url,
        duration_sec=episode.duration_sec,
        status=episode.status,
        error_message=episode.error_message,
        summary_text=summary.summary_text if summary else None,
        key_claims=summary.key_claims if summary else [],
        topics=summary.topics if summary else [],
        speakers=summary.speakers if summary else [],
        transcript_text=transcript.raw_text if transcript else None,
        created_at=episode.created_at,
    )


@router.post("/{episode_id}/reanalyze", status_code=202)
async def reanalyze_episode(episode_id: UUID, db: AsyncSession = Depends(get_db)):
    episode = (await db.execute(
        select(Episode).where(Episode.id == episode_id)
    )).scalar_one_or_none()
    if not episode:
        raise HTTPException(404, "Episode not found")

    episode.status = "discovered"
    episode.error_message = None
    await db.flush()
    process_episode.delay(str(episode_id))
    return {"status": "queued", "episode_id": str(episode_id)}
