from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import podcasts, episodes, themes, synthesis, search, query, pipeline, listennotes_proxy

app = FastAPI(
    title="Mycroft",
    description="Podcast Intelligence Dashboard for Investment Professionals",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(podcasts.router)
app.include_router(episodes.router)
app.include_router(themes.router)
app.include_router(synthesis.router)
app.include_router(search.router)
app.include_router(query.router)
app.include_router(pipeline.router)
app.include_router(listennotes_proxy.router)


@app.get("/api/health")
async def health_check():
    return {"status": "ok", "service": "mycroft"}
