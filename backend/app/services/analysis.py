import json
import re
import anthropic

from app.core.config import settings

SUMMARIZATION_PROMPT = """You are a senior analyst distilling a podcast episode into an internal briefing note. The reader is an institutional investor who did not listen to the episode.

Rules:
- State facts directly. No attribution ("the host said", "the guest mentioned"). Write as if the information is objective reality.
- Preserve all numbers, names, dates, fund sizes, company names, and specific claims exactly.
- Organize by topic, not chronology. 3–7 sections with inline bold headers.
- No filler, no hedging, no editorializing. Every sentence carries informational load.
- Abbreviations without definition: AUM, IRR, MOIC, DPI, EBITDA, EV, GP, LP, etc.
- Active voice. Short declarative sentences.
- Output length: 300–800 words depending on episode substance. A thin episode gets a short summary.

Additionally, extract and return as structured JSON:
- key_claims: array of {claim: string, confidence: float 0-1, entities: string[]}
- topics: array of topic tag strings (e.g., "AI infrastructure", "Fed policy", "venture fundraising")
- speakers: array of {name: string, role: string, affiliation: string}

Return format:
<summary>
[summary text here]
</summary>
<structured>
{JSON object with key_claims, topics, speakers}
</structured>"""

WEEKLY_SYNTHESIS_PROMPT = """You are the chief analyst at an investment office producing a weekly intelligence briefing from podcast monitoring. Below are summaries of {n} episodes from the past 7 days.

Produce a single briefing document:
- Organize by the 3–5 most significant themes, not by podcast or episode
- Cross-reference claims across episodes — note where sources agree, disagree, or add complementary detail
- Flag any emerging consensus, consensus shifts, or contrarian positions
- Conclude with a "Watch List" section: 3–5 topics or claims that warrant further monitoring or research

Rules: No attribution to podcast names unless the source identity is itself the point. No filler. Institutional tone. 800–1500 words."""

QUERY_PROMPT = """You are a research analyst answering questions from an institutional investor based on podcast transcript data.

Use only the provided context to answer. Cite specific episodes where relevant. If the context does not contain enough information, say so explicitly.

Be direct, factual, and institutional in tone. No filler."""


async def summarize_episode(transcript_text: str, episode_title: str) -> dict:
    """Send transcript to Claude for summarization and structured extraction.
    Returns: {"summary_text": str, "key_claims": list, "topics": list, "speakers": list}
    """
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    message = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": f"{SUMMARIZATION_PROMPT}\n\n--- EPISODE: {episode_title} ---\n\n{transcript_text[:100000]}"
            }
        ],
    )

    response_text = message.content[0].text
    return _parse_summary_response(response_text)


def _parse_summary_response(text: str) -> dict:
    """Parse Claude's structured response into components."""
    summary_match = re.search(r"<summary>(.*?)</summary>", text, re.DOTALL)
    structured_match = re.search(r"<structured>(.*?)</structured>", text, re.DOTALL)

    summary_text = summary_match.group(1).strip() if summary_match else text
    structured_data = {}

    if structured_match:
        try:
            structured_data = json.loads(structured_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    return {
        "summary_text": summary_text,
        "key_claims": structured_data.get("key_claims", []),
        "topics": structured_data.get("topics", []),
        "speakers": structured_data.get("speakers", []),
    }


async def generate_weekly_synthesis(summaries: list[dict]) -> str:
    """Generate a weekly synthesis briefing from episode summaries."""
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    summaries_text = "\n\n---\n\n".join(
        f"**{s['title']}** ({s['published_at']})\n{s['summary_text']}"
        for s in summaries
    )

    message = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[
            {
                "role": "user",
                "content": f"{WEEKLY_SYNTHESIS_PROMPT.format(n=len(summaries))}\n\n{summaries_text}"
            }
        ],
    )

    return message.content[0].text


async def generate_custom_synthesis(summaries: list[dict]) -> str:
    """Generate a custom synthesis from selected episode summaries."""
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    summaries_text = "\n\n---\n\n".join(
        f"**{s['title']}** ({s['published_at']})\n{s['summary_text']}"
        for s in summaries
    )

    prompt = f"""Synthesize the following {len(summaries)} episode summaries into a cohesive intelligence briefing.
Organize by theme, cross-reference claims, and highlight agreements and disagreements.
Institutional tone. 500–1500 words depending on substance.

{summaries_text}"""

    message = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=4096,
        messages=[{"role": "user", "content": prompt}],
    )

    return message.content[0].text


async def answer_query(query: str, context_chunks: list[dict]) -> str:
    """Answer a natural language query using retrieved transcript chunks."""
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    context_text = "\n\n---\n\n".join(
        f"[Episode: {c['episode_title']}, Published: {c['published_at']}]\n{c['text']}"
        for c in context_chunks
    )

    message = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=2048,
        messages=[
            {
                "role": "user",
                "content": f"{QUERY_PROMPT}\n\nContext:\n{context_text}\n\nQuestion: {query}"
            }
        ],
    )

    return message.content[0].text


async def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Generate embeddings using OpenAI's embedding model."""
    import openai

    client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    response = await client.embeddings.create(
        model=settings.EMBEDDING_MODEL,
        input=texts,
    )
    return [item.embedding for item in response.data]


async def generate_theme_label(claims: list[str]) -> dict:
    """Use Claude to generate a theme label and description from constituent claims."""
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    claims_text = "\n".join(f"- {c}" for c in claims)
    message = await client.messages.create(
        model="claude-sonnet-4-20250514",
        max_tokens=256,
        messages=[
            {
                "role": "user",
                "content": f"""These claims appeared across multiple podcast episodes and cluster together thematically.

{claims_text}

Generate:
1. A short theme label (3-7 words, e.g., "Fed pivot expectations", "AI infrastructure capex")
2. A one-sentence description

Return as JSON: {{"label": "...", "description": "..."}}"""
            }
        ],
    )

    try:
        return json.loads(message.content[0].text)
    except json.JSONDecodeError:
        match = re.search(r'\{.*\}', message.content[0].text, re.DOTALL)
        if match:
            return json.loads(match.group())
        return {"label": "Unnamed theme", "description": ""}
