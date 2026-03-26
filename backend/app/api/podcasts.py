from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.models import Podcast, Episode
from app.models.schemas import PodcastCreate, PodcastUpdate, PodcastResponse

router = APIRouter(prefix="/api/podcasts", tags=["podcasts"])


@router.get("", response_model=list[PodcastResponse])
async def list_podcasts(db: AsyncSession = Depends(get_db)):
    stmt = (
        select(Podcast, func.count(Episode.id).label("episode_count"))
        .outerjoin(Episode, Podcast.id == Episode.podcast_id)
        .group_by(Podcast.id)
        .order_by(Podcast.title)
    )
    result = await db.execute(stmt)
    podcasts = []
    for podcast, count in result.all():
        resp = PodcastResponse.model_validate(podcast)
        resp.episode_count = count
        podcasts.append(resp)
    return podcasts


@router.post("", response_model=PodcastResponse, status_code=201)
async def create_podcast(data: PodcastCreate, db: AsyncSession = Depends(get_db)):
    if data.listennotes_id:
        existing = await db.execute(
            select(Podcast).where(Podcast.listennotes_id == data.listennotes_id)
        )
        if existing.scalar_one_or_none():
            raise HTTPException(400, "Podcast already subscribed")

    podcast = Podcast(**data.model_dump())
    db.add(podcast)
    await db.flush()
    resp = PodcastResponse.model_validate(podcast)
    resp.episode_count = 0
    return resp


@router.patch("/{podcast_id}", response_model=PodcastResponse)
async def update_podcast(podcast_id: UUID, data: PodcastUpdate, db: AsyncSession = Depends(get_db)):
    podcast = (await db.execute(
        select(Podcast).where(Podcast.id == podcast_id)
    )).scalar_one_or_none()
    if not podcast:
        raise HTTPException(404, "Podcast not found")

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(podcast, field, value)

    count = (await db.execute(
        select(func.count()).select_from(Episode).where(Episode.podcast_id == podcast_id)
    )).scalar()

    resp = PodcastResponse.model_validate(podcast)
    resp.episode_count = count or 0
    return resp


@router.delete("/{podcast_id}", status_code=204)
async def delete_podcast(podcast_id: UUID, db: AsyncSession = Depends(get_db)):
    podcast = (await db.execute(
        select(Podcast).where(Podcast.id == podcast_id)
    )).scalar_one_or_none()
    if not podcast:
        raise HTTPException(404, "Podcast not found")
    await db.delete(podcast)
