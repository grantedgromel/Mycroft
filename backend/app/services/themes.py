import numpy as np
from datetime import datetime, timedelta, timezone
from uuid import UUID
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.models import Theme, ThemeEpisode, Episode, Summary
from app.services.analysis import generate_embeddings, generate_theme_label


async def detect_themes(db: AsyncSession, lookback: int = 50):
    """Run theme detection on the most recent N analyzed episodes."""
    # Collect recent claims
    stmt = (
        select(Summary, Episode)
        .join(Episode, Summary.episode_id == Episode.id)
        .where(Episode.status == "complete")
        .order_by(Episode.published_at.desc())
        .limit(lookback)
    )
    result = await db.execute(stmt)
    rows = result.all()

    if not rows:
        return

    all_claims = []
    claim_episode_map = []

    for summary, episode in rows:
        if summary.key_claims:
            for claim_obj in summary.key_claims:
                claim_text = claim_obj.get("claim", "") if isinstance(claim_obj, dict) else str(claim_obj)
                if claim_text:
                    all_claims.append(claim_text)
                    claim_episode_map.append({
                        "episode_id": episode.id,
                        "published_at": episode.published_at,
                        "claim": claim_text,
                    })

    if len(all_claims) < 3:
        return

    # Generate embeddings for claims
    embeddings = await generate_embeddings(all_claims)
    embeddings_np = np.array(embeddings)

    # Compute cosine similarity matrix
    norms = np.linalg.norm(embeddings_np, axis=1, keepdims=True)
    norms = np.where(norms == 0, 1, norms)
    normalized = embeddings_np / norms
    sim_matrix = normalized @ normalized.T

    # Simple clustering: greedy connected components with threshold
    threshold = 0.82
    n = len(all_claims)
    visited = set()
    clusters = []

    for i in range(n):
        if i in visited:
            continue
        cluster = [i]
        visited.add(i)
        for j in range(i + 1, n):
            if j not in visited and sim_matrix[i][j] > threshold:
                cluster.append(j)
                visited.add(j)
        if len(cluster) >= 2:
            clusters.append(cluster)

    # Get existing themes for matching
    existing_themes = (await db.execute(select(Theme))).scalars().all()
    existing_theme_descriptions = [t.description or t.label for t in existing_themes]

    if existing_theme_descriptions:
        theme_embeddings = await generate_embeddings(existing_theme_descriptions)
        theme_embeddings_np = np.array(theme_embeddings)
    else:
        theme_embeddings_np = np.array([]).reshape(0, 1536)

    for cluster_indices in clusters:
        cluster_claims = [all_claims[i] for i in cluster_indices]
        cluster_episodes = [claim_episode_map[i] for i in cluster_indices]
        episode_ids = list(set(c["episode_id"] for c in cluster_episodes))

        # Compute cluster centroid
        cluster_embs = embeddings_np[cluster_indices]
        centroid = cluster_embs.mean(axis=0)

        # Check against existing themes
        matched_theme = None
        if len(existing_themes) > 0 and theme_embeddings_np.shape[0] > 0:
            centroid_norm = centroid / (np.linalg.norm(centroid) + 1e-10)
            theme_norms = theme_embeddings_np / (np.linalg.norm(theme_embeddings_np, axis=1, keepdims=True) + 1e-10)
            similarities = theme_norms @ centroid_norm
            best_idx = int(np.argmax(similarities))
            if similarities[best_idx] > 0.85:
                matched_theme = existing_themes[best_idx]

        if matched_theme:
            # Update existing theme
            dates = [c["published_at"] for c in cluster_episodes if c["published_at"]]
            if dates:
                latest = max(dates)
                if matched_theme.last_seen is None or latest > matched_theme.last_seen:
                    matched_theme.last_seen = latest

            for eid in episode_ids:
                existing_link = await db.execute(
                    select(ThemeEpisode).where(
                        ThemeEpisode.theme_id == matched_theme.id,
                        ThemeEpisode.episode_id == eid,
                    )
                )
                if not existing_link.scalar_one_or_none():
                    db.add(ThemeEpisode(
                        theme_id=matched_theme.id,
                        episode_id=eid,
                        relevance=float(np.mean([sim_matrix[i][cluster_indices[0]] for i in cluster_indices])),
                    ))
                    matched_theme.episode_count = (matched_theme.episode_count or 0) + 1

        else:
            # Create new theme
            label_data = await generate_theme_label(cluster_claims[:10])
            dates = [c["published_at"] for c in cluster_episodes if c["published_at"]]

            theme = Theme(
                label=label_data.get("label", "Unnamed theme"),
                description=label_data.get("description", ""),
                first_seen=min(dates) if dates else datetime.now(timezone.utc),
                last_seen=max(dates) if dates else datetime.now(timezone.utc),
                episode_count=len(episode_ids),
            )
            db.add(theme)
            await db.flush()

            for eid in episode_ids:
                db.add(ThemeEpisode(theme_id=theme.id, episode_id=eid, relevance=0.8))

    await db.commit()


async def update_theme_velocities(db: AsyncSession):
    """Update velocity metrics for all active themes."""
    now = datetime.now(timezone.utc)
    four_weeks_ago = now - timedelta(weeks=4)
    twelve_weeks_ago = now - timedelta(weeks=12)

    themes = (await db.execute(select(Theme).where(Theme.status == "active"))).scalars().all()

    for theme in themes:
        # 4-week count
        stmt_4w = (
            select(func.count())
            .select_from(ThemeEpisode)
            .join(Episode, ThemeEpisode.episode_id == Episode.id)
            .where(ThemeEpisode.theme_id == theme.id)
            .where(Episode.published_at >= four_weeks_ago)
        )
        count_4w = (await db.execute(stmt_4w)).scalar() or 0

        # 12-week count
        stmt_12w = (
            select(func.count())
            .select_from(ThemeEpisode)
            .join(Episode, ThemeEpisode.episode_id == Episode.id)
            .where(ThemeEpisode.theme_id == theme.id)
            .where(Episode.published_at >= twelve_weeks_ago)
        )
        count_12w = (await db.execute(stmt_12w)).scalar() or 0

        theme.velocity_4w = count_4w / 4.0
        theme.velocity_12w = count_12w / 12.0

        # Check dormancy
        if theme.last_seen and (now - theme.last_seen).days > 30:
            theme.status = "dormant"

    await db.commit()


def compute_velocity_label(theme) -> str:
    """Determine velocity label for a theme."""
    if theme.status == "dormant":
        return "dormant"
    if theme.first_seen:
        days_since_first = (datetime.now(timezone.utc) - theme.first_seen).days
        if days_since_first <= 14 and theme.episode_count >= 3:
            return "emerging"
    if theme.velocity_12w > 0 and theme.velocity_4w > 2 * theme.velocity_12w:
        return "accelerating"
    return "stable"
