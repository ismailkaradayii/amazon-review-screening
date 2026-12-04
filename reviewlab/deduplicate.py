"""Group exact and lexically near-identical reviews before assigning partitions."""

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from sklearn.feature_extraction.text import CountVectorizer


# Compare fractions as integers so a Jaccard score of exactly 0.80 is included.
NEAR_NUMERATOR, NEAR_DENOMINATOR = 4, 5


def word_shingles(key: str) -> list[str]:
    tokens = key.split()
    return [" ".join(pair) for pair in zip(tokens, tokens[1:])] or tokens


def near_pairs(keys) -> list[tuple[int, int, int, int]]:
    """Return all matching index pairs with their intersection and union sizes."""
    if len(keys) < 2:
        return []
    # Binary incidence is used only for deduplication. The classifier has a separate vocabulary.
    incidence = CountVectorizer(analyzer=word_shingles, binary=True, dtype=np.int32).fit_transform(keys)
    sizes = np.diff(incidence.indptr)
    inverted = incidence.T.tocsr()
    pairs = []
    for start in range(0, len(keys), 256):
        overlaps = (incidence[start:start + 256] @ inverted).tocoo()
        left, right = overlaps.row + start, overlaps.col
        union = sizes[left] + sizes[right] - overlaps.data
        match = (right < left) & (NEAR_DENOMINATOR * overlaps.data >= NEAR_NUMERATOR * union)
        pairs.extend(zip(right[match].tolist(), left[match].tolist(),
                         overlaps.data[match].tolist(), union[match].tolist()))
    return sorted(pairs)


def deduplicate(nonempty: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Represent each consistent component by its earliest source record, including across categories."""
    codes, keys = pd.factorize(nonempty["text_key"], sort=False)
    pairs = near_pairs(keys)
    left = [pair[0] for pair in pairs]
    right = [pair[1] for pair in pairs]
    graph = coo_matrix((np.ones(len(pairs), dtype=np.int8), (left, right)),
                       shape=(len(keys), len(keys)))
    _, components = connected_components(graph, directed=False)
    tagged = nonempty.assign(component=components[codes]).sort_values("review_id")
    mixed = tagged.groupby("component")["label"].transform("nunique").gt(1)
    consistent = tagged.loc[~mixed]
    unique = consistent.drop_duplicates("text_key")
    retained = unique.drop_duplicates("component").drop(columns="component").copy()
    first_id = tagged.groupby("text_key")["review_id"].min()
    audit = {
        "duplicate_rows": len(consistent) - len(unique),
        "near_duplicate_rows": len(unique) - len(retained),
        "conflicting_label_rows": int(mixed.sum()),
        "mixed_label_components": int(tagged.loc[mixed, "component"].nunique()),
        "near_pairs": len(pairs),
        "near_components": int(np.sum(np.bincount(components) > 1)),
        "near_threshold": NEAR_NUMERATOR / NEAR_DENOMINATOR,
        "near_measure": "Jaccard on sets of adjacent content-token pairs (the token itself for one-word texts)",
        "near_pair_examples": [
            {"review_ids": [int(first_id[keys[a]]), int(first_id[keys[b]])],
             "shared_shingles": shared, "union_shingles": total}
            for a, b, shared, total in pairs[:5]
        ],
    }
    return retained, audit
