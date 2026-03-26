import os
import httpx
import tempfile
from pathlib import Path

from app.core.config import settings


async def download_audio(audio_url: str, episode_id: str) -> str:
    """Download audio file and return local path."""
    storage_dir = Path(settings.AUDIO_STORAGE_PATH)
    storage_dir.mkdir(parents=True, exist_ok=True)
    file_path = storage_dir / f"{episode_id}.mp3"

    if file_path.exists():
        return str(file_path)

    async with httpx.AsyncClient(follow_redirects=True) as client:
        async with client.stream("GET", audio_url, timeout=600) as resp:
            resp.raise_for_status()
            with open(file_path, "wb") as f:
                async for chunk in resp.aiter_bytes(chunk_size=8192):
                    f.write(chunk)

    return str(file_path)


async def transcribe_audio(audio_path: str) -> dict:
    """Transcribe audio using Whisper (API or local).
    Returns: {"text": str, "language": str}
    """
    if settings.WHISPER_MODE == "api":
        return await _transcribe_api(audio_path)
    else:
        return await _transcribe_local(audio_path)


async def _transcribe_api(audio_path: str) -> dict:
    """Use OpenAI Whisper API for transcription."""
    import openai

    client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    with open(audio_path, "rb") as audio_file:
        response = await client.audio.transcriptions.create(
            model="whisper-1",
            file=audio_file,
            response_format="verbose_json",
        )
    return {
        "text": response.text,
        "language": getattr(response, "language", "en"),
    }


async def _transcribe_local(audio_path: str) -> dict:
    """Use local Whisper model for transcription."""
    import whisper
    import asyncio

    loop = asyncio.get_event_loop()

    def _run():
        model = whisper.load_model("base")
        result = model.transcribe(audio_path)
        return {"text": result["text"], "language": result.get("language", "en")}

    return await loop.run_in_executor(None, _run)


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping chunks by approximate token count (words as proxy)."""
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk = " ".join(words[start:end])
        chunks.append(chunk)
        start = end - overlap
    return chunks
