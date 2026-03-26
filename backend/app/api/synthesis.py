from datetime import datetime, timedelta, timezone
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.models import WeeklySynthesis, Episode, Summary, Podcast
from app.models.schemas import SynthesisResponse, CustomSynthesisRequest
from app.services.analysis import generate_weekly_synthesis, generate_custom_synthesis

router = APIRouter(prefix="/api/synthesis", tags=["synthesis"])


@router.get("/weekly", response_model=SynthesisResponse)
async def get_latest_weekly(db: AsyncSession = Depends(get_db)):
    result = (await db.execute(
        select(WeeklySynthesis).order_by(WeeklySynthesis.week_start.desc()).limit(1)
    )).scalar_one_or_none()
    if not result:
        raise HTTPException(404, "No weekly synthesis available")
    return result


@router.get("/weekly/{date}", response_model=SynthesisResponse)
async def get_weekly_by_date(date: str, db: AsyncSession = Depends(get_db)):
    try:
        target_date = datetime.strptime(date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        raise HTTPException(400, "Invalid date format. Use YYYY-MM-DD")

    result = (await db.execute(
        select(WeeklySynthesis).where(
            WeeklySynthesis.week_start >= target_date,
            WeeklySynthesis.week_start < target_date + timedelta(days=7),
        )
    )).scalar_one_or_none()
    if not result:
        raise HTTPException(404, "No weekly synthesis for that date")
    return result


@router.get("/weekly/all", response_model=list[SynthesisResponse])
async def list_weekly_syntheses(db: AsyncSession = Depends(get_db)):
    results = (await db.execute(
        select(WeeklySynthesis).order_by(WeeklySynthesis.week_start.desc()).limit(52)
    )).scalars().all()
    return results


@router.post("/weekly/generate", response_model=SynthesisResponse)
async def generate_weekly(db: AsyncSession = Depends(get_db)):
    """Manually trigger weekly synthesis generation."""
    now = datetime.now(timezone.utc)
    week_start = now - timedelta(days=7)

    summaries = await _get_summaries_in_range(db, week_start, now)
    if not summaries:
        raise HTTPException(404, "No analyzed episodes in the past 7 days")

    briefing_text = await generate_weekly_synthesis(summaries)

    synthesis = WeeklySynthesis(
        week_start=week_start,
        briefing_text=briefing_text,
        episode_count=len(summaries),
    )
    db.add(synthesis)
    await db.flush()
    return synthesis


@router.post("/custom", response_model=dict)
async def create_custom_synthesis(req: CustomSynthesisRequest, db: AsyncSession = Depends(get_db)):
    summaries = []
    for eid in req.episode_ids:
        stmt = (
            select(Episode, Summary, Podcast.title.label("podcast_title"))
            .join(Podcast, Episode.podcast_id == Podcast.id)
            .join(Summary, Episode.id == Summary.episode_id)
            .where(Episode.id == eid)
        )
        result = (await db.execute(stmt)).one_or_none()
        if result:
            episode, summary, podcast_title = result
            summaries.append({
                "title": f"{podcast_title} — {episode.title}",
                "published_at": str(episode.published_at),
                "summary_text": summary.summary_text,
            })

    if not summaries:
        raise HTTPException(404, "No valid episodes found")

    briefing = await generate_custom_synthesis(summaries)
    return {"briefing_text": briefing, "episode_count": len(summaries)}


async def _get_summaries_in_range(db: AsyncSession, start: datetime, end: datetime) -> list[dict]:
    stmt = (
        select(Episode, Summary, Podcast.title.label("podcast_title"))
        .join(Podcast, Episode.podcast_id == Podcast.id)
        .join(Summary, Episode.id == Summary.episode_id)
        .where(Episode.published_at >= start)
        .where(Episode.published_at <= end)
        .where(Episode.status == "complete")
        .order_by(Episode.published_at.desc())
    )
    result = await db.execute(stmt)
    return [
        {
            "title": f"{podcast_title} — {episode.title}",
            "published_at": str(episode.published_at),
            "summary_text": summary.summary_text,
        }
        for episode, summary, podcast_title in result.all()
    ]
