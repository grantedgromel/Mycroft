from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.models import Episode
from app.models.schemas import PipelineStatus
from app.tasks.pipeline import discover_new_episodes

router = APIRouter(prefix="/api/pipeline", tags=["pipeline"])


@router.get("/status", response_model=PipelineStatus)
async def get_pipeline_status(db: AsyncSession = Depends(get_db)):
    # Count by status
    status_counts = {}
    for s in ("discovered", "downloading", "transcribing", "transcribed", "analyzing", "complete", "failed"):
        count = (await db.execute(
            select(func.count()).select_from(Episode).where(Episode.status == s)
        )).scalar()
        status_counts[s] = count or 0

    # Last successful completion
    last_complete = (await db.execute(
        select(Episode.created_at)
        .where(Episode.status == "complete")
        .order_by(Episode.created_at.desc())
        .limit(1)
    )).scalar()

    # Recent failures
    failures_result = (await db.execute(
        select(Episode)
        .where(Episode.status == "failed")
        .order_by(Episode.created_at.desc())
        .limit(10)
    )).scalars().all()

    failures = [
        {"episode_id": str(e.id), "title": e.title, "error": e.error_message}
        for e in failures_result
    ]

    return PipelineStatus(
        episodes_discovered=status_counts["discovered"],
        episodes_downloading=status_counts["downloading"],
        episodes_transcribing=status_counts["transcribing"],
        episodes_analyzing=status_counts["analyzing"],
        episodes_complete=status_counts["complete"],
        episodes_failed=status_counts["failed"],
        last_successful_run=last_complete,
        failures=failures,
    )


@router.post("/run", status_code=202)
async def trigger_pipeline_run():
    discover_new_episodes.delay()
    return {"status": "Pipeline run triggered"}
