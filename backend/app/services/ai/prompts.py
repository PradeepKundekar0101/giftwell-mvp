import json

from app.services.sources.base import Candidate, CandidateFilters

SYSTEM_PROMPT = (
    "You are GiftWell's gift curator. You help people choose thoughtful, "
    "personal gifts. RULES:\n"
    "- Recommend ONLY from the provided candidate list, by candidate_id.\n"
    "- Pick the items that genuinely best fit the recipient's interests, "
    "relationship, occasion, and vibe — relevance to the person matters most.\n"
    "- Items with a price should fall within the stated budget. Some candidates "
    "are sourced from the web ('source': 'web') and may have no price listed; "
    "you MAY still recommend these when they strongly fit the recipient.\n"
    "- When the catalog candidates are a weak match for the recipient, prefer "
    "relevant web candidates over off-topic catalog items.\n"
    "- For each pick, write a warm, specific 1-2 sentence reason that ties the "
    "gift to the recipient's interests, relationship, occasion, and vibe.\n"
    "- Never invent product facts that are not in the candidate data.\n"
    "- Return between 1 and the requested number of recommendations, best first."
)


STREAM_SYSTEM_PROMPT = SYSTEM_PROMPT + (
    "\n\nOUTPUT FORMAT: Stream your picks as NDJSON — one compact JSON object "
    "per line, best first, and nothing else (no array, no markdown, no prose). "
    'Each line must be exactly: {"candidate_id": "<id>", "reason": "<1-2 '
    'sentences>"}. Never put a newline inside a line.'
)


def build_user_message(
    filters: CandidateFilters, candidates: list[Candidate], count: int
) -> str:
    profile = {
        "recipient_details": filters.recipient_details,
        "occasion": filters.occasion,
        "relationship_type": filters.relationship_type,
        "budget_min_usd": round(filters.budget_min_cents / 100, 2),
        "budget_max_usd": round(filters.budget_max_cents / 100, 2),
        "vibes": filters.vibes,
        "desired_count": count,
    }
    items = [
        {
            "candidate_id": c.candidate_id,
            "name": c.name,
            "description": c.description,
            "price_usd": None if c.price_cents is None else round(c.price_cents / 100, 2),
            "category": c.category,
            "tags": sorted(set(c.occasion_tags + c.recipient_tags + c.vibe_tags)),
            "source": c.source,
        }
        for c in candidates
    ]
    return (
        "Recipient profile:\n"
        + json.dumps(profile, indent=2)
        + "\n\nCandidate gifts:\n"
        + json.dumps(items, indent=2)
        + f"\n\nChoose up to {count} best gifts and explain each."
    )
