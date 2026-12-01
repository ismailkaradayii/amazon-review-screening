from hashlib import sha256
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import Request, urlopen

import pandas as pd
from sklearn.model_selection import train_test_split

from reviewlab.model import content_tokens


PROJECT = Path(__file__).resolve().parents[1]
RAW_DATA = PROJECT / "data" / "reviews.csv"
BUNDLE = PROJECT / "artifacts" / "screening.zip"
SOURCE = "https://osf.io/download/3vds7/"
SHA256 = "ea03422988824bc917b5f7217e3867e27b597c647d5261adfae73cd7a85e1e1a"
SEED = 42


def verified_source(path: Path) -> Path:
    """Fetch the cited version once. Never replace an existing, different dataset."""
    if path.exists():
        if sha256(path.read_bytes()).hexdigest() != SHA256:
            raise ValueError(f"Dataset checksum differs from the OSF record: {path}")
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    request = Request(SOURCE, headers={"User-Agent": "AmazonReviewScreening/1.0"})
    with urlopen(request, timeout=90) as response:
        raw = response.read()
    if sha256(raw).hexdigest() != SHA256:
        raise ValueError("OSF download did not match the published SHA-256 checksum.")
    with NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        handle.write(raw)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
    return path


def prepare(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    frame = raw.rename(columns={"text_": "text"}).copy()
    frame["review_id"] = range(1, len(frame) + 1)
    if not frame["label"].isin(["CG", "OR"]).all():
        raise ValueError("Unexpected source label.")
    if not frame["rating"].isin([1, 2, 3, 4, 5]).all() or frame["category"].isna().any():
        raise ValueError("Missing product category or invalid star rating.")
    frame["rating"] = frame["rating"].astype(int)
    frame["category"] = frame["category"].str.removesuffix("_5").str.replace("_", " ")
    frame["text"] = frame["text"].fillna("").str.strip()
    frame["text_key"] = frame["text"].map(lambda text: " ".join(content_tokens(text)))
    empty = frame["text_key"].eq("")
    usable = frame.loc[~empty]
    conflicting = usable.groupby("text_key")["label"].transform("nunique").gt(1)
    consistent = usable.loc[~conflicting]
    clean = consistent.drop_duplicates("text_key", keep="first").copy()
    clean["target"] = clean["label"].eq("CG").astype(int)
    audit = {
        "source_rows": len(raw),
        "source_labels": raw["label"].value_counts().to_dict(),
        "empty_after_cleaning": int(empty.sum()),
        "conflicting_label_rows": int(conflicting.sum()),
        "duplicate_rows": len(consistent) - len(clean),
        "usable_rows": len(clean),
    }
    return clean, audit


def split_reviews(clean: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    train, test = train_test_split(
        clean, test_size=0.20, random_state=SEED, stratify=clean[["category", "label"]],
    )
    if not set(train["text_key"]).isdisjoint(test["text_key"]):
        raise ValueError("A normalized review occurs in both partitions.")
    return train, test.sort_values("review_id").copy()
