import json
import logging
from collections.abc import AsyncIterator

from app.config import get_settings
from app.services.ai.prompts import (
    STREAM_SYSTEM_PROMPT,
    SYSTEM_PROMPT,
    build_user_message,
)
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


async def _openai_stream_lines(system: str, user: str) -> AsyncIterator[str]:
    """Stream the model response and yield complete text lines as they arrive."""
    from openai import AsyncOpenAI

    settings = get_settings()
    client = AsyncOpenAI(api_key=settings.openai_api_key)
    stream = await client.chat.completions.create(
        model=settings.openai_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        stream=True,
    )
    buffer = ""
    async for event in stream:
        delta = event.choices[0].delta.content
        if not delta:
            continue
        buffer += delta
        while "\n" in buffer:
            line, buffer = buffer.split("\n", 1)
            line = line.strip()
            if line:
                yield line
    if buffer.strip():
        yield buffer.strip()


class GiftCurator:
    def __init__(self, complete_fn=_openai_complete, stream_lines_fn=_openai_stream_lines):
        self._complete = complete_fn
        self._stream_lines = stream_lines_fn

    async def curate(
        self, filters: CandidateFilters, candidates: list[Candidate], count: int
    ) -> list[Curation]:
        user = build_user_message(filters, candidates, count)
        raw = await self._complete(SYSTEM_PROMPT, user, CURATION_JSON_SCHEMA)
        valid_ids = {c.candidate_id for c in candidates}
        return validate_curations(raw, valid_ids, limit=count)

    async def curate_stream(
        self, filters: CandidateFilters, candidates: list[Candidate], count: int
    ) -> AsyncIterator[Curation]:
        """Yield curations one at a time as the model streams them (NDJSON)."""
        user = build_user_message(filters, candidates, count)
        valid_ids = {c.candidate_id for c in candidates}
        seen: set[str] = set()
        rank = 0
        async for line in self._stream_lines(STREAM_SYSTEM_PROMPT, user):
            line = line.strip().strip("`").strip()
            if not line.startswith("{"):
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue
            cid = obj.get("candidate_id")
            if cid in valid_ids and cid not in seen:
                seen.add(cid)
                rank += 1
                yield Curation(
                    candidate_id=cid, reason=obj.get("reason", ""), rank=rank
                )
                if rank >= count:
                    break
