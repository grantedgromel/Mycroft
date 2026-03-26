from fastapi import APIRouter, Depends
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.models.models import QueryHistory
from app.models.schemas import QueryRequest, QueryResponse
from app.services.analysis import generate_embeddings, answer_query

router = APIRouter(prefix="/api/query", tags=["query"])


@router.post("", response_model=QueryResponse)
async def corpus_query(req: QueryRequest, db: AsyncSession = Depends(get_db)):
    # Generate query embedding
    embeddings = await generate_embeddings([req.query])
    query_embedding = embeddings[0]
    embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"

    # Retrieve relevant chunks
    sql = text("""
        SELECT c.text, e.title AS episode_title, e.published_at,
               p.title AS podcast_title, e.id AS episode_id,
               c.embedding <=> :embedding::vector AS distance
        FROM chunks c
        JOIN transcripts t ON c.transcript_id = t.id
        JOIN episodes e ON t.episode_id = e.id
        JOIN podcasts p ON e.podcast_id = p.id
        WHERE e.status = 'complete'
        ORDER BY c.embedding <=> :embedding::vector
        LIMIT 20
    """)

    result = await db.execute(sql, {"embedding": embedding_str})
    rows = result.all()

    context_chunks = [
        {
            "text": row.text,
            "episode_title": f"{row.podcast_title} — {row.episode_title}",
            "published_at": str(row.published_at) if row.published_at else "Unknown",
            "episode_id": str(row.episode_id),
        }
        for row in rows
    ]

    # Generate answer
    response_text = await answer_query(req.query, context_chunks)

    sources = [
        {"episode_id": c["episode_id"], "episode_title": c["episode_title"], "published_at": c["published_at"]}
        for c in context_chunks[:5]
    ]

    # Save to history
    history = QueryHistory(
        query_text=req.query,
        response_text=response_text,
        sources=sources,
    )
    db.add(history)
    await db.flush()

    return QueryResponse.model_validate(history)


@router.get("/history", response_model=list[QueryResponse])
async def query_history(limit: int = 20, db: AsyncSession = Depends(get_db)):
    result = (await db.execute(
        select(QueryHistory).order_by(QueryHistory.created_at.desc()).limit(limit)
    )).scalars().all()
    return result
