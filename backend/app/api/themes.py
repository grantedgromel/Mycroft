from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.models import Theme, ThemeEpisode, Episode, Summary, Podcast
from app.models.schemas import ThemeResponse, ThemeDetail, EpisodeBrief, ClaimInfo
from app.services.themes import compute_velocity_label

router = APIRouter(prefix="/api/themes", tags=["themes"])


@router.get("", response_model=list[ThemeResponse])
async def list_themes(db: AsyncSession = Depends(get_db)):
    themes = (await db.execute(
        select(Theme).order_by(Theme.last_seen.desc().nullslast())
    )).scalars().all()

    results = []
    for theme in themes:
        resp = ThemeResponse.model_validate(theme)
        resp.velocity_label = compute_velocity_label(theme)
        results.append(resp)
    return results


@router.get("/{theme_id}", response_model=ThemeDetail)
async def get_theme(theme_id: UUID, db: AsyncSession = Depends(get_db)):
    theme = (await db.execute(
        select(Theme).where(Theme.id == theme_id)
    )).scalar_one_or_none()
    if not theme:
        raise HTTPException(404, "Theme not found")

    # Get linked episodes
    stmt = (
        select(Episode, Podcast.title.label("podcast_title"), Summary, ThemeEpisode.relevance)
        .join(ThemeEpisode, Episode.id == ThemeEpisode.episode_id)
        .join(Podcast, Episode.podcast_id == Podcast.id)
        .outerjoin(Summary, Episode.id == Summary.episode_id)
        .where(ThemeEpisode.theme_id == theme_id)
        .order_by(Episode.published_at.desc())
    )
    result = await db.execute(stmt)

    episodes = []
    all_claims = []

    for episode, podcast_title, summary, relevance in result.all():
        topics = summary.topics if summary else []
        excerpt = None
        if summary and summary.summary_text:
            sentences = summary.summary_text.split(". ")
            excerpt = ". ".join(sentences[:2]) + "."

        episodes.append(EpisodeBrief(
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

        if summary and summary.key_claims:
            for claim in summary.key_claims:
                if isinstance(claim, dict):
                    all_claims.append(ClaimInfo(**claim))

    resp = ThemeDetail.model_validate(theme)
    resp.velocity_label = compute_velocity_label(theme)
    resp.episodes = episodes
    resp.claims = all_claims[:50]
    return resp
