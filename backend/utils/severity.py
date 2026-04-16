from __future__ import annotations

from backend.models import Severity


def _bucket(score: int) -> Severity:
    if score >= 20:
        return "CRITICAL"
    if score >= 15:
        return "HIGH"
    if score >= 10:
        return "MEDIUM"
    if score >= 5:
        return "LOW"
    return "INFORMATIONAL"


def compute_score(
    *,
    reproducibility_rate: float,
    data_exposure: int,
    attacker_skill: int,
    prior_knowledge: int,
    business_impact: int,
) -> tuple[float, Severity]:
    if reproducibility_rate > 0.75:
        reproducibility = 5
    elif reproducibility_rate >= 0.25:
        reproducibility = 3
    else:
        reproducibility = 1
    score = reproducibility + data_exposure + attacker_skill + prior_knowledge + business_impact
    return float(score), _bucket(score)
