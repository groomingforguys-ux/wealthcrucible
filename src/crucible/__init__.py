"""SEBI RIA suitability, personalization, and client overlay services."""

from src.crucible.suitability import (
    SuitabilityAnswers,
    SuitabilityResult,
    score_suitability,
)

__all__ = [
    "SuitabilityAnswers",
    "SuitabilityResult",
    "score_suitability",
]
