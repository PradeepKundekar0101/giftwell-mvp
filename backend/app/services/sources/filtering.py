from app.services.sources.base import Candidate, CandidateFilters


def in_budget(c: Candidate, f: CandidateFilters, slack: float = 0.0) -> bool:
    if c.price_cents is None:
        return True
    lo = int(f.budget_min_cents * (1 - slack))
    hi = int(f.budget_max_cents * (1 + slack))
    return lo <= c.price_cents <= hi


def score_candidate(c: Candidate, f: CandidateFilters) -> int:
    score = 0
    if f.occasion.lower() in [t.lower() for t in c.occasion_tags]:
        score += 3
    rel = f.relationship_type.lower()
    if rel in [t.lower() for t in c.recipient_tags]:
        score += 2
    vibes = {v.lower() for v in f.vibes}
    score += 2 * len(vibes & {t.lower() for t in c.vibe_tags})
    details = f.recipient_details.lower()
    for tag in c.recipient_tags + c.vibe_tags + c.occasion_tags:
        if tag.lower() in details:
            score += 1
    return score


def select_candidates(
    items: list[Candidate],
    f: CandidateFilters,
    min_results: int = 5,
) -> list[Candidate]:
    """Filter by budget then sort by score. Relax budget if too few survive."""
    for slack in (0.0, 0.25, 0.5):
        kept = [c for c in items if in_budget(c, f, slack)]
        if len(kept) >= min(min_results, len(items)) or slack == 0.5:
            kept.sort(key=lambda c: score_candidate(c, f), reverse=True)
            return kept[: f.limit]
    return []  # unreachable
