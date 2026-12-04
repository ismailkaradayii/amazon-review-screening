from dataclasses import dataclass
from html import unescape
import re
from unicodedata import normalize

import numpy as np
from scipy.special import expit
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer


WORD = re.compile(r"[^\W_]+(?:'[^\W_]+)?", re.UNICODE)
TAG = re.compile(r"</?[a-z][^<>]*>", re.IGNORECASE)
STOP = ENGLISH_STOP_WORDS.difference({"no", "not", "never", "nor"})
SUPERLATIVES = frozenset({
    "amazing", "awesome", "best", "excellent", "fantastic", "flawless", "horrible",
    "incredible", "outstanding", "perfect", "terrible", "unbeatable", "worst",
})
MODEL_THRESHOLD = 0.5
RULE_THRESHOLD = 2


def words(text: str) -> list[str]:
    plain = normalize("NFKC", unescape(text)).casefold().replace("’", "'")
    return WORD.findall(TAG.sub(" ", plain))


def content_tokens(text: str) -> list[str]:
    return [word for word in words(text) if word not in STOP]


def vectorizer(vocabulary=None) -> TfidfVectorizer:
    return TfidfVectorizer(
        tokenizer=content_tokens, token_pattern=None, lowercase=False,
        ngram_range=(1, 2), min_df=2, max_features=50_000, sublinear_tf=True,
        norm="l2", vocabulary=vocabulary,
    )


@dataclass(frozen=True)
class Rule:
    name: str
    active: bool
    detail: str


def rule_signals(text: str, rating: int) -> list[Rule]:
    if rating not in (1, 2, 3, 4, 5):
        raise ValueError("Star rating must be an integer from 1 to 5.")
    tokens = words(text)
    count = len(tokens)
    hits = sum(word in SUPERLATIVES for word in tokens)
    ratio = hits / count if count else 0.0
    emphatic = re.search(r"[!?]{2,}", text)
    return [
        Rule("Short review", count < 12, f"{count} words · fewer than 12 triggers"),
        Rule("Extreme rating", rating in (1, 5), f"{rating}/5 stars · 1 or 5 triggers"),
        Rule("Strong evaluative words", ratio >= 0.08, f"{hits}/{count} words · 8% or more triggers"),
        Rule("Repeated punctuation", bool(emphatic), "Two or more consecutive ! or ? marks"),
    ]


def rule_votes(text: str, rating: int) -> int:
    return sum(rule.active for rule in rule_signals(text, rating))


@dataclass(frozen=True)
class TermEvidence:
    term: str
    tfidf: float
    coefficient: float

    @property
    def contribution(self) -> float:
        return self.tfidf * self.coefficient


@dataclass
class ScreeningModel:
    tfidf: TfidfVectorizer
    terms: np.ndarray
    weights: np.ndarray
    intercept: float

    def explain_terms(self, text: str) -> tuple[float, list[TermEvidence]]:
        row = self.tfidf.transform([text]).tocsr()
        evidence = [TermEvidence(str(self.terms[i]), float(value), float(self.weights[i]))
                    for i, value in zip(row.indices, row.data)]
        score = float(expit(self.intercept + sum(item.contribution for item in evidence)))
        return score, sorted(evidence, key=lambda item: (-item.contribution, item.term))

    def explain(self, text: str) -> tuple[float, list[tuple[str, float]]]:
        score, evidence = self.explain_terms(text)
        return score, [(item.term, item.contribution) for item in evidence]

    def serialize(self) -> dict:
        return {
            "format": 1, "terms": self.terms.tolist(), "idf": self.tfidf.idf_.tolist(),
            "weights": self.weights.tolist(), "intercept": self.intercept,
        }

    @classmethod
    def restore(cls, payload: dict):
        if payload.get("format") != 1:
            raise ValueError("Unsupported model format.")
        terms = np.array(payload["terms"], dtype=object)
        tfidf = vectorizer({term: i for i, term in enumerate(terms)})
        tfidf.idf_ = np.asarray(payload["idf"], dtype=float)
        return cls(tfidf, terms, np.asarray(payload["weights"]), float(payload["intercept"]))
