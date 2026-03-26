import httpx
from typing import Optional

from app.core.config import settings

LISTENNOTES_BASE_URL = "https://listen-api.listennotes.com/api/v2"


class ListenNotesClient:
    def __init__(self):
        self.api_key = settings.LISTENNOTES_API_KEY
        self.headers = {"X-ListenAPI-Key": self.api_key}

    async def search_podcasts(self, query: str, offset: int = 0) -> dict:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{LISTENNOTES_BASE_URL}/search",
                headers=self.headers,
                params={"q": query, "type": "podcast", "offset": offset},
                timeout=30,
            )
            resp.raise_for_status()
            return resp.json()

    async def get_podcast(self, podcast_id: str) -> dict:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{LISTENNOTES_BASE_URL}/podcasts/{podcast_id}",
                headers=self.headers,
                timeout=30,
            )
            resp.raise_for_status()
            return resp.json()

    async def get_episodes(self, podcast_id: str, next_episode_pub_date: Optional[int] = None) -> dict:
        params = {}
        if next_episode_pub_date:
            params["next_episode_pub_date"] = next_episode_pub_date
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{LISTENNOTES_BASE_URL}/podcasts/{podcast_id}",
                headers=self.headers,
                params=params,
                timeout=30,
            )
            resp.raise_for_status()
            return resp.json()


listennotes_client = ListenNotesClient()
