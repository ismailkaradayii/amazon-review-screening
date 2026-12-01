from io import BytesIO
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, roc_auc_score

from reviewlab.model import MODEL_THRESHOLD, RULE_THRESHOLD, ScreeningModel
from reviewlab.weighted_rules import WEIGHTED_THRESHOLD


def evaluate(actual, scores, threshold: float) -> dict:
    actual, scores = np.asarray(actual), np.asarray(scores)
    predicted = scores >= threshold
    precision, recall, f1, _ = precision_recall_fscore_support(
        actual, predicted, average="binary", pos_label=1, zero_division=0,
    )
    return {
        "precision": float(precision), "recall": float(recall), "f1": float(f1),
        "roc_auc": float(roc_auc_score(actual, scores)) if len(np.unique(actual)) == 2 else None,
        "matrix": confusion_matrix(actual, predicted, labels=[0, 1]).tolist(),
    }


def compare(frame: pd.DataFrame) -> dict:
    return {
        "model": evaluate(frame["target"], frame["model_score"], MODEL_THRESHOLD),
        "rules": evaluate(frame["target"], frame["rule_votes"], RULE_THRESHOLD),
        "weighted_rules": evaluate(frame["target"], frame["weighted_score"], WEIGHTED_THRESHOLD),
    }


def save_bundle(path: Path, model: ScreeningModel, test: pd.DataFrame, report: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as handle:
        temp = Path(handle.name)
    try:
        entries = {
            "model.json": json.dumps(model.serialize(), separators=(",", ":"), allow_nan=False),
            "benchmark.json": json.dumps(report, indent=2, allow_nan=False),
            "holdout.csv": test.to_csv(index=False, lineterminator="\n"),
        }
        with ZipFile(temp, "w") as archive:
            for name, content in entries.items():
                archive.writestr(ZipInfo(name), content.encode("utf-8"), compress_type=ZIP_DEFLATED)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def load_bundle(path: Path) -> tuple[ScreeningModel, pd.DataFrame, dict]:
    with ZipFile(path) as archive:
        model = ScreeningModel.restore(json.loads(archive.read("model.json")))
        test = pd.read_csv(BytesIO(archive.read("holdout.csv")), float_precision="round_trip",
                           keep_default_na=False)
        report = json.loads(archive.read("benchmark.json"))
    return model, test, report
