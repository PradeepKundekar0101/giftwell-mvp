import json
import logging

from app.config import get_settings
from app.services.ai.prompts import SYSTEM_PROMPT, build_user_message
from app.services.ai.schema import (
    CURATION_JSON_SCHEMA,
    Curation,
    validate_curations,
)
from app.services.sources.base import Candidate, CandidateFilters

logger = logging.getLogger("giftwell.curator")


async def _openai_complete(system: str, user: str, schema: dict) -> dict:
    from openai import AsyncOpenAI

    settings = get_settings()
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    resp = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_schema", "json_schema": schema},
    )
    return json.loads(resp.choices[0].message.content)


class GiftCurator:
    def __init__(self, complete_fn=_openai_complete):
        self._complete = complete_fn

    async def curate(
        self, filters: CandidateFilters, candidates: list[Candidate], count: int
    ) -> list[Curation]:
        user = build_user_message(filters, candidates, count)
        raw = await self._complete(SYSTEM_PROMPT, user, CURATION_JSON_SCHEMA)
        valid_ids = {c.candidate_id for c in candidates}
        return validate_curations(raw, valid_ids, limit=count)
