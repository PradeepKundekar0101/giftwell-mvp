from app.services.ai.curator import GiftCurator
from app.services.ai.schema import validate_curations
from app.services.sources.base import Candidate, CandidateFilters


def _c(cid):
    return Candidate(candidate_id=cid, name=cid, description="", price_cents=2000,
                     currency="USD", category="", occasion_tags=[], recipient_tags=[],
                     vibe_tags=[], image_url=None, product_url=None, retailer=None,
                     source="catalog")


def _filters():
    return CandidateFilters(recipient_details="x", occasion="birthday",
                            relationship_type="friend", budget_min_cents=0,
                            budget_max_cents=9999, vibes=[])


def test_validate_drops_hallucinated_and_dupes():
    raw = {"recommendations": [
        {"candidate_id": "a", "reason": "r1"},
        {"candidate_id": "ghost", "reason": "nope"},
        {"candidate_id": "a", "reason": "dup"},
        {"candidate_id": "b", "reason": "r2"},
    ]}
    out = validate_curations(raw, {"a", "b"}, limit=5)
    assert [c.candidate_id for c in out] == ["a", "b"]
    assert [c.rank for c in out] == [1, 2]


async def test_curator_uses_injected_completion():
    async def fake_complete(system, user, schema):
        return {"recommendations": [{"candidate_id": "a", "reason": "great match"}]}

    curator = GiftCurator(complete_fn=fake_complete)
    out = await curator.curate(_filters(), [_c("a"), _c("b")], count=3)
    assert out[0].candidate_id == "a"
    assert out[0].reason == "great match"
    assert out[0].rank == 1


async def test_curate_stream_yields_items_in_order_and_validates():
    lines = [
        '{"candidate_id": "a", "reason": "r1"}',
        "garbage that is not json",
        '{"candidate_id": "ghost", "reason": "nope"}',  # not a candidate
        '{"candidate_id": "a", "reason": "dup"}',        # duplicate
        '{"candidate_id": "b", "reason": "r2"}',
    ]

    async def fake_stream(system, user):
        for ln in lines:
            yield ln

    curator = GiftCurator(stream_lines_fn=fake_stream)
    out = []
    async for cur in curator.curate_stream(_filters(), [_c("a"), _c("b")], count=5):
        out.append((cur.candidate_id, cur.rank, cur.reason))
    assert out == [("a", 1, "r1"), ("b", 2, "r2")]


async def test_curate_stream_respects_count():
    async def fake_stream(system, user):
        for cid in ["a", "b", "c"]:
            yield f'{{"candidate_id": "{cid}", "reason": "ok"}}'

    curator = GiftCurator(stream_lines_fn=fake_stream)
    got = [c.candidate_id async for c in
           curator.curate_stream(_filters(), [_c("a"), _c("b"), _c("c")], count=2)]
    assert got == ["a", "b"]
