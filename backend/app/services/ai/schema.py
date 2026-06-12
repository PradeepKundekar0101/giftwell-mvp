from dataclasses import dataclass

CURATION_JSON_SCHEMA = {
    "name": "gift_curation",
    "schema": {
        "type": "object",
        "properties": {
            "recommendations": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "candidate_id": {"type": "string"},
                        "reason": {"type": "string"},
                    },
                    "required": ["candidate_id", "reason"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["recommendations"],
        "additionalProperties": False,
    },
    "strict": True,
}


@dataclass
class Curation:
    candidate_id: str
    reason: str
    rank: int


def validate_curations(raw: dict, valid_ids: set[str], limit: int) -> list[Curation]:
    """Keep only recommendations referencing real candidate ids, de-duped, ranked."""
    out: list[Curation] = []
    seen: set[str] = set()
    for item in raw.get("recommendations", []):
        cid = item.get("candidate_id")
        if cid in valid_ids and cid not in seen:
            seen.add(cid)
            out.append(Curation(candidate_id=cid, reason=item.get("reason", ""),
                                rank=len(out) + 1))
        if len(out) >= limit:
            break
    return out
