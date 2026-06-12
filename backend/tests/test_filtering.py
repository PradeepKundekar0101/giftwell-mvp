from app.services.sources.base import Candidate, CandidateFilters
from app.services.sources.filtering import in_budget, score_candidate, select_candidates


def _c(**kw) -> Candidate:
    base = dict(
        candidate_id="x", name="n", description="", price_cents=2000, currency="USD",
        category="", occasion_tags=[], recipient_tags=[], vibe_tags=[],
        image_url=None, product_url=None, retailer=None, source="catalog",
    )
    base.update(kw)
    return Candidate(**base)


def _filters(**kw) -> CandidateFilters:
    base = dict(
        recipient_details="loves hiking", occasion="birthday",
        relationship_type="friend", budget_min_cents=1000, budget_max_cents=5000,
        vibes=["outdoorsy"], limit=10,
    )
    base.update(kw)
    return CandidateFilters(**base)


def test_in_budget():
    f = _filters()
    assert in_budget(_c(price_cents=3000), f) is True
    assert in_budget(_c(price_cents=9000), f) is False
    assert in_budget(_c(price_cents=None), f) is True  # unknown price not excluded


def test_score_rewards_tag_overlap():
    f = _filters()
    strong = _c(occasion_tags=["birthday"], vibe_tags=["outdoorsy"])
    weak = _c(occasion_tags=["wedding"], vibe_tags=["formal"])
    assert score_candidate(strong, f) > score_candidate(weak, f)


def test_select_filters_budget_and_sorts_by_score():
    f = _filters(limit=2)
    items = [
        _c(candidate_id="a", price_cents=2000, occasion_tags=["birthday"]),
        _c(candidate_id="b", price_cents=9000, occasion_tags=["birthday"]),  # over budget
        _c(candidate_id="c", price_cents=2500, vibe_tags=["outdoorsy"]),
        _c(candidate_id="d", price_cents=2500),  # no overlap
    ]
    chosen = select_candidates(items, f)
    ids = [c.candidate_id for c in chosen]
    assert "b" not in ids          # over budget removed
    assert ids[:2] == ["a", "c"]   # highest scores first, limit respected


def test_select_relaxes_when_too_few():
    f = _filters(budget_min_cents=1000, budget_max_cents=2000, limit=5)
    items = [_c(candidate_id=str(i), price_cents=2400) for i in range(4)]  # all slightly over
    chosen = select_candidates(items, f, min_results=3)
    assert len(chosen) >= 3  # budget widened to include the ~2400 items
