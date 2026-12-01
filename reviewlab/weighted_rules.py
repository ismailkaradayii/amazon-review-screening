"""Six weighted heuristics from the earlier Gemini-assisted prototype, with its fixed threshold."""

from dataclasses import dataclass
import re


WEIGHTED_THRESHOLD = 0.45
PROMO_PHRASES = (
    "love this", "love it", "great product", "good product", "highly recommend",
    "must buy", "best ever", "works great", "very happy", "great quality", "good quality",
    "well made", "fits great", "very nice", "awesome", "five stars", "5 stars", "perfect",
)


@dataclass(frozen=True)
class WeightedEvidence:
    score: float
    points: dict[str, float]


def weighted_evidence(text: str, rating: int) -> WeightedEvidence:
    raw = text.strip()
    lower = raw.lower()
    words = re.findall(r"[a-z0-9']+", lower)
    n = len(words)
    phrases = sum(phrase in lower for phrase in PROMO_PHRASES)
    pairs = list(zip(words, words[1:]))
    sentences = [part.strip() for part in re.split(r"[.!?]+", lower) if len(part.strip()) > 3]
    starts = [tuple(part.split()[:2]) for part in sentences if len(part.split()) >= 2]

    phrase_weight = 0.0
    if phrases >= 2:
        phrase_weight = 0.35
    elif phrases == 1 and n < 30:
        phrase_weight = 0.20
    points = {
        "Extreme rating and fewer than 20 words": 0.30 * (n < 20 and rating in (1, 5)),
        "Common promotional phrases": phrase_weight,
        "Low vocabulary diversity": 0.30 * (n >= 25 and len(set(words)) / n < 0.58),
        "Repeated word pairs": 0.25 * (n >= 12 and len(pairs) - len(set(pairs)) >= 3),
        "Capitalization or exclamation marks":
            0.20 * (raw.count("!") >= 3 or len(re.findall(r"\b[A-Z]{3,}\b", raw)) >= 2),
        "Repeated sentence opening": 0.20 * (len(sentences) >= 3 and len(set(starts)) < len(starts)),
    }
    return WeightedEvidence(min(1.0, sum(points.values())), points)
