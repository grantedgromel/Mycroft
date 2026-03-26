# Mycroft — Podcast Intelligence Dashboard

Podcast monitoring and synthesis tool for investment professionals. Ingests, transcribes, summarizes, clusters, and surfaces patterns across a curated podcast feed.

## Quick Start

```bash
# 1. Copy environment config
cp backend/.env.example backend/.env
# Edit backend/.env with your API keys

# 2. Start all services
docker-compose up -d

# 3. Run database migrations
docker-compose exec backend alembic upgrade head

# 4. Open dashboard
open http://localhost:5173
```

## Architecture

- **Frontend**: React + Vite + Tailwind CSS (port 5173)
- **Backend**: Python FastAPI (port 8000)
- **Database**: PostgreSQL + pgvector
- **Task Queue**: Celery + Redis
- **Transcription**: OpenAI Whisper
- **LLM**: Claude claude-sonnet-4-20250514 for summarization, extraction, and synthesis

## Development

### Backend
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

### Celery Worker
```bash
cd backend
celery -A app.tasks.celery_app worker --loglevel=info
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | /api/podcasts | List subscribed podcasts |
| POST | /api/podcasts | Subscribe to podcast |
| GET | /api/episodes | List episodes (filterable) |
| GET | /api/episodes/:id | Episode detail + summary |
| POST | /api/search | Semantic search |
| GET | /api/themes | List themes |
| GET | /api/synthesis/weekly | Latest weekly briefing |
| POST | /api/query | Natural language query |
| GET | /api/pipeline/status | Pipeline status |
