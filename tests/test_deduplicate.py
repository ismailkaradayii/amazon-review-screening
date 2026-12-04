from collections import defaultdict
from itertools import combinations
import unittest

import pandas as pd

from reviewlab.benchmark import load_bundle
from reviewlab.data import BUNDLE, SOURCE_ARCHIVE, prepare, split_reviews
from reviewlab.deduplicate import deduplicate, near_pairs


def token_pairs(key):
    """Independent representation for checking the production similarity calculation."""
    words = key.split()
    return set(zip(words, words[1:])) if len(words) > 1 else {tuple(words)}


class NearDuplicateTests(unittest.TestCase):
    def test_all_direct_edges_match_brute_force_including_the_boundary(self):
        short = "alpha bravo charlie delta echo"
        keys = [short, short + " foxtrot", short + " foxtrot golf", "alpha", "bravo",
                "bravo alpha charlie delta echo", "bravo alpha bravo alpha", "alpha bravo alpha"]
        expected = []
        for i, j in combinations(range(len(keys)), 2):
            a, b = token_pairs(keys[i]), token_pairs(keys[j])
            shared, total = len(a & b), len(a | b)
            if 5 * shared >= 4 * total:
                expected.append((i, j, shared, total))
        self.assertIn((0, 1, 4, 5), expected)
        self.assertNotIn((0, 2, 4, 6), expected)
        self.assertEqual(near_pairs(keys), expected)

    def test_transitive_groups_are_global_and_keep_the_lowest_source_id(self):
        base = "alpha bravo charlie delta echo"
        frame = pd.DataFrame({"review_id": [8, 6, 3, 7, 9], "category": list("ABCAB"),
                              "label": ["CG"] * 4 + ["OR"],
                              "text_key": [base, base + " foxtrot", base + " foxtrot golf", base, "pencil"]})
        kept, audit = deduplicate(frame)
        self.assertEqual(kept.review_id.tolist(), [3, 9])
        self.assertEqual((audit["duplicate_rows"], audit["near_duplicate_rows"], audit["near_pairs"]), (1, 2, 2))
        frame.loc[frame.review_id.eq(8), "label"] = "OR"
        kept, audit = deduplicate(frame)
        self.assertEqual(kept.review_id.tolist(), [9])
        self.assertEqual((audit["conflicting_label_rows"], audit["mixed_label_components"]), (4, 1))
        self.assertEqual((audit["duplicate_rows"], audit["near_duplicate_rows"]), (0, 0))

    def test_all_empty_and_one_usable_record(self):
        raw = pd.DataFrame({"text_": ["the and", ""], "label": ["CG", "OR"],
                            "rating": [3, 4], "category": ["Books_5"] * 2})
        self.assertTrue(prepare(raw)[0].empty)
        raw.loc[1, "text_"] = "pencil"
        cleaned, audit = prepare(raw)
        self.assertEqual(cleaned.review_id.tolist(), [2])
        self.assertEqual(audit["near_pairs"], 0)

    def test_no_cross_partition_match_on_the_entire_published_split(self):
        raw = pd.read_csv(SOURCE_ARCHIVE, keep_default_na=False)
        clean, _ = prepare(raw)
        train, test = split_reviews(clean)
        _, saved, _ = load_bundle(BUNDLE)
        self.assertEqual(test.review_id.tolist(), saved.review_id.tolist())
        self.assertTrue(set(train.text_key).isdisjoint(test.text_key))

        sets = [token_pairs(key) for key in train.text_key]
        postings = defaultdict(list)
        for i, shingles in enumerate(sets):
            for shingle in shingles:
                postings[shingle].append(i)
        for row in test.itertuples():
            q = token_pairs(row.text_key)
            # At J >= 4/5 a match must share at least ceil(4 * len(q) / 5) query shingles.
            # Every such match therefore hits at least one of the following rarest query shingles.
            prefix_length = len(q) - (4 * len(q) + 4) // 5 + 1
            rarest = sorted(q, key=lambda x: (len(postings.get(x, ())), x))[:prefix_length]
            candidates = {i for shingle in rarest for i in postings.get(shingle, ())}
            for i in candidates:
                a = sets[i]
                if 5 * min(len(q), len(a)) < 4 * max(len(q), len(a)):
                    continue
                self.assertLess(5 * len(q & a), 4 * len(q | a), f"Overlap for test ID {row.review_id}")
