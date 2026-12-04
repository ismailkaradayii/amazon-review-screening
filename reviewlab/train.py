import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.linear_model import LogisticRegression

from reviewlab.benchmark import compare, save_bundle
from reviewlab.data import BUNDLE, RAW_DATA, SEED, SHA256, SOURCE, prepare, split_reviews, verified_source
from reviewlab.model import MODEL_THRESHOLD, RULE_THRESHOLD, ScreeningModel, rule_votes, vectorizer
from reviewlab.weighted_rules import WEIGHTED_THRESHOLD, weighted_evidence


def train(data_path: Path, output: Path) -> dict:
    raw = pd.read_csv(verified_source(data_path), keep_default_na=False)
    clean, audit = prepare(raw)
    train_rows, test = split_reviews(clean)
    tfidf = vectorizer()
    train_matrix = tfidf.fit_transform(train_rows["text"])
    classifier = LogisticRegression(C=4.0, solver="liblinear", max_iter=1000, random_state=SEED)
    classifier.fit(train_matrix, train_rows["target"])
    fitted = ScreeningModel(tfidf, tfidf.get_feature_names_out(), classifier.coef_[0],
                            float(classifier.intercept_[0]))
    test_matrix = tfidf.transform(test["text"])
    test["model_score"] = classifier.predict_proba(test_matrix)[:, 1]
    test["rule_votes"] = [
        rule_votes(text, rating) for text, rating in zip(test["text"], test["rating"])
    ]
    test["weighted_score"] = [
        weighted_evidence(text, rating).score for text, rating in zip(test["text"], test["rating"])
    ]
    report = {
        "dataset": "Salminen et al., Fake Reviews Dataset (OSF tyue9)",
        "download": SOURCE, "source_sha256": SHA256, "license": "CC BY 4.0",
        "seed": SEED, "split": "80/20 stratified by source label and product category",
        "audit": audit, "train_rows": len(train_rows), "test_rows": len(test),
        "train_labels": train_rows["label"].value_counts().to_dict(),
        "test_labels": test["label"].value_counts().to_dict(),
        "zero_feature_test_rows": int(np.count_nonzero(test_matrix.getnnz(axis=1) == 0)),
        "features": len(fitted.terms), "sklearn": sklearn.__version__,
        "primary_metric": "F1 for CG on the common held-out set at the fixed thresholds",
        "positive_label": "CG", "matrix_order": ["OR", "CG"],
        "model_threshold": MODEL_THRESHOLD, "rule_vote_threshold": RULE_THRESHOLD,
        "weighted_rule_threshold": WEIGHTED_THRESHOLD,
        "overall": compare(test),
        "categories": {
            name: {"rows": len(group), **compare(group)} for name, group in test.groupby("category")
        },
    }
    columns = ["review_id", "category", "rating", "label", "text", "target",
               "model_score", "rule_votes", "weighted_score"]
    save_bundle(output, fitted, test[columns], report)
    return report


def main():
    parser = argparse.ArgumentParser(description="Reproduce the offline Amazon review benchmark.")
    parser.add_argument("--data", type=Path, default=RAW_DATA, help="Local cache path for the verified OSF CSV")
    parser.add_argument("--output", type=Path, default=BUNDLE, help="Output model and benchmark ZIP")
    parser.add_argument("--report", type=Path, help="Also export the benchmark JSON for reading without the app")
    args = parser.parse_args()
    report = train(args.data, args.output)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({key: report[key] for key in ("audit", "train_rows", "test_rows", "overall")},
                     indent=2))
    print(f"Saved {args.output}")


if __name__ == "__main__":
    main()
