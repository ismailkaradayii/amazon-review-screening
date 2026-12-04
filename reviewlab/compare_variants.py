"""Reproduce the two prototype configurations on identical training and test records."""

import argparse
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from reviewlab.benchmark import evaluate, load_bundle
from reviewlab.data import BUNDLE, RAW_DATA, SEED, prepare, split_reviews, verified_source


def earlier_cleaner(text: str) -> str:
    text = re.sub(r"https?://\S+|www\.\S+", " ", text.lower())
    text = re.sub(r"[^a-z0-9\s']", " ", text)
    return " ".join(text.split())


def comparison() -> dict:
    clean, _ = prepare(pd.read_csv(verified_source(RAW_DATA), keep_default_na=False))
    training, test = split_reviews(clean)
    _, saved, report = load_bundle(BUNDLE)
    if not np.array_equal(saved.review_id, test.review_id):
        raise ValueError("Test IDs differ. Rebuild the main experiment first.")

    features = TfidfVectorizer(ngram_range=(1, 2), max_features=20_000,
                               min_df=3, sublinear_tf=True, stop_words="english")
    matrix = features.fit_transform(training.text.map(earlier_cleaner))
    earlier = LogisticRegression(C=2.0, solver="lbfgs", max_iter=1000, random_state=SEED)
    earlier.fit(matrix, training.target)
    scores = earlier.predict_proba(features.transform(test.text.map(earlier_cleaner)))[:, 1]
    return {
        "split_seed": SEED, "source_sha256": report["source_sha256"],
        "train_rows": len(training), "test_rows": len(test), "positive_class": "CG",
        "matrix_order": ["OR", "CG"],
        "repository_ml": report["overall"]["model"],
        "earlier_gemini_ml": evaluate(test.target, scores, 0.50),
        "four_fixed_rules": report["overall"]["rules"],
        "six_weighted_rules": report["overall"]["weighted_rules"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Optional path for the comparison JSON")
    args = parser.parse_args()
    document = json.dumps(comparison(), indent=2, allow_nan=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(document + "\n", encoding="utf-8", newline="\n")
    print(document)
