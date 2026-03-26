import asyncio
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.core.config import settings
from app.tasks.celery_app import celery_app
from app.models.models import Podcast, Episode, Transcript, Summary, Chunk
from app.services.transcription import download_audio, transcribe_audio, chunk_text
from app.services.analysis import summarize_episode, generate_embeddings
from app.services.themes import detect_themes, update_theme_velocities
from app.services.listennotes import listennotes_client


def get_async_session():
    engine = create_async_engine(settings.DATABASE_URL)
    return async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


def run_async(coro):
    """Run an async coroutine from a sync celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(name="app.tasks.pipeline.discover_new_episodes")
def discover_new_episodes():
    """Poll all active podcasts for new episodes."""
    run_async(_discover_new_episodes())


async def _discover_new_episodes():
    session_factory = get_async_session()
    async with session_factory() as db:
        podcasts = (await db.execute(
            select(Podcast).where(Podcast.active == True)  # noqa: E712
        )).scalars().all()

        for podcast in podcasts:
            try:
                if podcast.listennotes_id:
                    data = await listennotes_client.get_episodes(podcast.listennotes_id)
                    episodes = data.get("episodes", [])
                    for ep in episodes:
                        existing = await db.execute(
                            select(Episode).where(Episode.listennotes_id == ep.get("id"))
                        )
                        if existing.scalar_one_or_none():
                            continue

                        pub_date = None
                        if ep.get("pub_date_ms"):
                            pub_date = datetime.fromtimestamp(ep["pub_date_ms"] / 1000, tz=timezone.utc)

                        db.add(Episode(
                            podcast_id=podcast.id,
                            title=ep.get("title", "Untitled"),
                            published_at=pub_date,
                            audio_url=ep.get("audio", ""),
                            duration_sec=ep.get("audio_length_sec"),
                            listennotes_id=ep.get("id"),
                            status="discovered",
                        ))
                await db.commit()
            except Exception as e:
                await db.rollback()
                print(f"Error discovering episodes for {podcast.title}: {e}")

        # Kick off processing for discovered episodes
        discovered = (await db.execute(
            select(Episode).where(Episode.status == "discovered").limit(10)
        )).scalars().all()

        for episode in discovered:
            process_episode.delay(str(episode.id))


@celery_app.task(name="app.tasks.pipeline.process_episode", bind=True, max_retries=3)
def process_episode(self, episode_id: str):
    """Full pipeline for a single episode: download → transcribe → analyze."""
    try:
        run_async(_process_episode(episode_id))
    except Exception as exc:
        run_async(_mark_failed(episode_id, str(exc)))
        raise self.retry(exc=exc, countdown=60)


async def _process_episode(episode_id: str):
    session_factory = get_async_session()
    async with session_factory() as db:
        episode = (await db.execute(
            select(Episode).where(Episode.id == uuid.UUID(episode_id))
        )).scalar_one_or_none()

        if not episode or episode.status in ("complete", "analyzing", "transcribing", "downloading"):
            return

        # Step 1: Download audio
        episode.status = "downloading"
        await db.commit()

        audio_path = await download_audio(episode.audio_url, str(episode.id))

        # Step 2: Transcribe
        episode.status = "transcribing"
        await db.commit()

        result = await transcribe_audio(audio_path)
        transcript_text = result["text"]

        transcript = Transcript(
            episode_id=episode.id,
            raw_text=transcript_text,
            word_count=len(transcript_text.split()),
            language=result.get("language", "en"),
        )
        db.add(transcript)
        await db.flush()

        # Step 3: Chunk and embed
        chunks = chunk_text(transcript_text)
        if chunks:
            embeddings = await generate_embeddings(chunks)
            for idx, (chunk_text_item, embedding) in enumerate(zip(chunks, embeddings)):
                db.add(Chunk(
                    transcript_id=transcript.id,
                    chunk_index=idx,
                    text=chunk_text_item,
                    embedding=embedding,
                ))

        episode.status = "transcribed"
        await db.commit()

        # Step 4: Analyze with Claude
        episode.status = "analyzing"
        await db.commit()

        analysis = await summarize_episode(transcript_text, episode.title)

        summary = Summary(
            episode_id=episode.id,
            summary_text=analysis["summary_text"],
            key_claims=analysis["key_claims"],
            topics=analysis["topics"],
            speakers=analysis["speakers"],
        )
        db.add(summary)

        episode.status = "complete"
        await db.commit()

        # Step 5: Run theme detection
        await detect_themes(db, settings.THEME_LOOKBACK_EPISODES)


async def _mark_failed(episode_id: str, error: str):
    session_factory = get_async_session()
    async with session_factory() as db:
        episode = (await db.execute(
            select(Episode).where(Episode.id == uuid.UUID(episode_id))
        )).scalar_one_or_none()
        if episode:
            episode.status = "failed"
            episode.error_message = error[:1000]
            await db.commit()


@celery_app.task(name="app.tasks.pipeline.update_velocities_task")
def update_velocities_task():
    """Periodic task to update theme velocity metrics."""
    run_async(_update_velocities())


async def _update_velocities():
    session_factory = get_async_session()
    async with session_factory() as db:
        await update_theme_velocities(db)
