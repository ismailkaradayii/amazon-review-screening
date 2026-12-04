"""Measure near duplicates across the exact-only 3 December split without changing the checkout."""

from io import BytesIO
import json
import subprocess
from zipfile import ZipFile

import pandas as pd

from reviewlab.data import PROJECT, SOURCE_ARCHIVE
from reviewlab.deduplicate import near_pairs
from reviewlab.model import content_tokens


def audit_progress_split():
    revision = "fb34160"
    archive = subprocess.check_output(["git", "show", f"{revision}:artifacts/screening.zip"], cwd=PROJECT)
    with ZipFile(BytesIO(archive)) as bundle:
        ids = set(pd.read_csv(BytesIO(bundle.read("holdout.csv")))["review_id"])
        previous = json.loads(bundle.read("benchmark.json"))
    raw = pd.read_csv(SOURCE_ARCHIVE, keep_default_na=False)
    raw["id"] = range(1, len(raw) + 1)
    raw["key"] = raw["text_"].map(lambda text: " ".join(content_tokens(text.strip())))
    rows = raw.loc[raw.key.ne("")]
    groups = rows.groupby("key")["label"].transform("nunique")
    rows = rows.loc[groups.eq(1)].drop_duplicates("key").reset_index(drop=True)
    if len(rows) != previous["audit"]["usable_rows"] or not ids.issubset(rows.id):
        raise ValueError("The reconstructed exact-only corpus does not match the archived split.")
    record = rows.id.to_numpy()
    cross = [(int(record[i]), int(record[j])) for i, j, _, _ in near_pairs(rows.key.to_numpy())
             if (record[i] in ids) != (record[j] in ids)]
    return {"revision": revision, "test_rows": len(ids), "direct_cross_pairs": len(cross),
            "distinct_affected_test_rows": len({i for pair in cross for i in pair if i in ids}),
            "source_id_examples": cross[:4]}


if __name__ == "__main__":
    print(json.dumps(audit_progress_split(), indent=2))
