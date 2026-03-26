from fastapi import APIRouter, Depends
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.models import Chunk, Transcript, Episode, Podcast
from app.models.schemas import SearchRequest, SearchResult
from app.services.analysis import generate_embeddings

router = APIRouter(prefix="/api/search", tags=["search"])


@router.post("", response_model=list[SearchResult])
async def semantic_search(req: SearchRequest, db: AsyncSession = Depends(get_db)):
    # Generate query embedding
    embeddings = await generate_embeddings([req.query])
    query_embedding = embeddings[0]

    embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"

    # Build query with cosine distance
    sql = text("""
        SELECT c.text, c.embedding <=> :embedding::vector AS distance,
               e.id AS episode_id, e.title AS episode_title, e.published_at,
               p.title AS podcast_title
        FROM chunks c
        JOIN transcripts t ON c.transcript_id = t.id
        JOIN episodes e ON t.episode_id = e.id
        JOIN podcasts p ON e.podcast_id = p.id
        WHERE e.status = 'complete'
        ORDER BY c.embedding <=> :embedding::vector
        LIMIT :limit OFFSET :offset
    """)

    result = await db.execute(sql, {
        "embedding": embedding_str,
        "limit": req.limit,
        "offset": req.offset,
    })

    return [
        SearchResult(
            episode_id=row.episode_id,
            episode_title=row.episode_title,
            podcast_title=row.podcast_title,
            chunk_text=row.text,
            relevance=max(0, 1 - row.distance),
            published_at=row.published_at,
        )
        for row in result.all()
    ]
