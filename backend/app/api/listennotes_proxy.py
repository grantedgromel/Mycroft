from fastapi import APIRouter, Query

from app.services.listennotes import listennotes_client

router = APIRouter(prefix="/api/listennotes", tags=["listennotes"])


@router.get("/search")
async def search_podcasts(q: str = Query(...), offset: int = 0):
    data = await listennotes_client.search_podcasts(q, offset)
    results = data.get("results", [])
    return {
        "results": [
            {
                "id": r.get("id"),
                "title": r.get("title_original", r.get("title", "")),
                "publisher": r.get("publisher_original", r.get("publisher", "")),
                "description": r.get("description_original", ""),
                "image_url": r.get("image", ""),
                "rss_url": r.get("rss", ""),
                "total_episodes": r.get("total_episodes", 0),
            }
            for r in results
        ],
        "total": data.get("total", 0),
        "next_offset": data.get("next_offset", 0),
    }
