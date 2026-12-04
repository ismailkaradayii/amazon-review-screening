from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
import unittest

import numpy as np
import pandas as pd
from scipy.special import expit

from reviewlab.benchmark import compare, load_bundle
from reviewlab.data import BUNDLE, SHA256, prepare, verified_source
from reviewlab.model import content_tokens, rule_signals, rule_votes
from reviewlab.weighted_rules import weighted_evidence


class ScreeningTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.test, cls.report = load_bundle(BUNDLE)

    def test_cleaning_removes_equivalent_text_and_conflicting_labels(self):
        raw = pd.DataFrame({
            "category": ["Books_5"] * 6, "rating": [4] * 6, "label": ["OR", "OR", "CG", "OR", "CG", "OR"],
            "text_": ["<b>Small</b> cup!", "the SMALL cup", "Mixed reviews", "mixed REVIEWS!",
                      "The and a", "It is not broken"],
        })
        frame, audit = prepare(raw)
        self.assertEqual(frame.review_id.tolist(), [1, 6])
        self.assertEqual(frame.category.tolist(), ["Books", "Books"])
        self.assertEqual((audit["duplicate_rows"], audit["conflicting_label_rows"],
                          audit["empty_after_cleaning"]), (1, 2, 1))
        self.assertIn("not", content_tokens("It is not broken"))

    def test_rule_boundaries(self):
        self.assertEqual(rule_votes("Perfect!!!", 5), 4)
        twelve = " ".join(["table"] * 12)
        self.assertFalse(rule_signals(twelve, 3)[0].active)
        self.assertTrue(rule_signals("perfect " * 2 + "table " * 23, 3)[2].active)
        self.assertFalse(rule_signals("perfect " * 2 + "table " * 24, 3)[2].active)
        with self.assertRaises(ValueError):
            rule_votes(twelve, 6)

    def test_checksum_rejects_an_unrelated_file(self):
        with TemporaryDirectory() as dest:
            path = Path(dest) / "reviews.csv"
            path.write_bytes(b"unrelated file")
            with self.assertRaisesRegex(ValueError, "checksum"):
                verified_source(path)
            self.assertEqual(path.read_bytes(), b"unrelated file")

    def test_source_archive_recreates_the_published_bytes(self):
        with TemporaryDirectory() as dest:
            path = verified_source(Path(dest) / "new" / "reviews.csv")
            self.assertEqual(sha256(path.read_bytes()).hexdigest(), SHA256)

    def test_frozen_model_and_rules_reproduce_all_test_scores(self):
        matrix = self.model.tfidf.transform(self.test.text)
        expected = expit(matrix @ self.model.weights + self.model.intercept)
        np.testing.assert_allclose(self.test.model_score, expected, rtol=1e-12, atol=1e-13)
        votes = [rule_votes(text, rating) for text, rating in zip(self.test.text, self.test.rating)]
        np.testing.assert_array_equal(self.test.rule_votes, votes)
        scores = [weighted_evidence(text, rating).score for text, rating in zip(self.test.text, self.test.rating)]
        np.testing.assert_allclose(self.test.weighted_score, scores, atol=1e-14)
        self.assertEqual(self.report["zero_feature_test_rows"], int((matrix.getnnz(axis=1) == 0).sum()))

    def test_signed_local_contributions_recover_score(self):
        row = self.test.loc[self.test.review_id.eq(26)].iloc[0]
        score, effects = self.model.explain(row.text)
        values = [value for _, value in effects]
        self.assertGreater(max(values), 0)
        self.assertLess(min(values), 0)
        self.assertAlmostEqual(score, expit(self.model.intercept + sum(values)), places=12)
        self.assertAlmostEqual(score, row.model_score, places=12)
        empty_score, empty_terms = self.model.explain("the and a")
        self.assertEqual(empty_terms, [])
        self.assertAlmostEqual(empty_score, expit(self.model.intercept))

    def test_explanation_uses_the_fitted_weight_and_the_reviews_own_tfidf(self):
        row = self.test.loc[self.test.review_id.eq(186)].iloc[0]
        score, evidence = self.model.explain_terms(row.text)
        x = self.model.tfidf.transform([row.text])
        for item in evidence:
            j = self.model.tfidf.vocabulary_[item.term]
            self.assertAlmostEqual(item.tfidf, x[0, j])
            self.assertAlmostEqual(item.coefficient, self.model.weights[j])
            self.assertAlmostEqual(item.contribution, x[0, j] * self.model.weights[j])
        self.assertAlmostEqual(score, row.model_score)
        self.assertGreater(evidence[0].contribution, 0)
        self.assertLess(evidence[-1].contribution, 0)

    def test_weighted_promotion_and_repetition(self):
        points = weighted_evidence("Great product! I highly recommend it.", 5)
        self.assertAlmostEqual(points.score, 0.65)
        repeated = weighted_evidence("BEST DEAL!!! " * 16, 5)
        self.assertAlmostEqual(repeated.points["Repeated word pairs"], 0.25)
        self.assertTrue(0.45 <= repeated.score <= 1.0)

    def test_metrics_and_category_counts_match_predictions(self):
        self.assertEqual(len(self.test), self.report["test_rows"])
        self.assertEqual(self.test.review_id.nunique(), len(self.test))
        self.assertEqual(self.report["overall"], compare(self.test))
        for category, group in self.test.groupby("category"):
            self.assertEqual(self.report["categories"][category], {"rows": len(group), **compare(group)})
        audit = self.report["audit"]
        self.assertEqual(self.report["train_rows"] + len(self.test), audit["usable_rows"])
        self.assertEqual(audit["usable_rows"] + audit["empty_after_cleaning"] +
                         audit["duplicate_rows"] + audit["near_duplicate_rows"] +
                         audit["conflicting_label_rows"], audit["source_rows"])
        self.assertEqual(audit["usable_labels"], {
            label: n + self.report["test_labels"][label] for label, n in self.report["train_labels"].items()
        })

    def test_exported_report_is_the_one_served_by_the_app(self):
        path = BUNDLE.parents[1] / "results" / "benchmark.json"
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")), self.report)
