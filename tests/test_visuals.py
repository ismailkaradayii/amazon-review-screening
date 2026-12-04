import unittest
from math import exp
from unittest.mock import patch

import pandas as pd

from reviewlab.benchmark import load_bundle
from reviewlab.data import BUNDLE
from reviewlab.visuals import DEMO_TEXT, data_flow, rating_case, score_bins, term_panel, threshold_data


class ChartTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.test, cls.report = load_bundle(BUNDLE)

    def test_published_cutoff_matches_every_saved_category(self):
        groups = [("All categories", self.test, self.report["overall"])]
        groups.extend((name, rows, self.report["categories"][name]) for name, rows in self.test.groupby("category"))
        for name, rows, metrics in groups:
            with self.subTest(name=name):
                chart = threshold_data(rows, name)
                self.assertEqual(chart["category"], name)
                self.assertEqual(chart["rows"], len(rows))
                fixed = chart["states"][chart["published"]]
                self.assertEqual([[fixed["tn"], fixed["fp"]], [fixed["fn"], fixed["tp"]]], metrics["model"]["matrix"])
                self.assertAlmostEqual(fixed["f1"], metrics["model"]["f1"])
                for label in ("OR", "CG"):
                    self.assertEqual(sum(chart["hist"][label]), rows.label.eq(label).sum())

    def test_threshold_preview_and_examples_use_the_actual_test_rows(self):
        chart = threshold_data(self.test, "All categories")
        by_id = self.test.set_index("review_id")
        for cutoff, state in enumerate(chart["states"]):
            flagged = self.test.model_score >= cutoff / 100
            original = self.test.label == "OR"
            fp, fn = self.test.loc[flagged & original], self.test.loc[~flagged & ~original]
            tn, tp = int((~flagged & original).sum()), int((flagged & ~original).sum())
            self.assertEqual([state[k] for k in ("tn", "fp", "fn", "tp")], [tn, len(fp), len(fn), tp])
            self.assertAlmostEqual(state["f1"], 2 * tp / (2 * tp + len(fp) + len(fn)))
            for field, rows, label, side in [("flagged", fp, "OR", "min"), ("missed", fn, "CG", "max")]:
                ref = state[field]
                if rows.empty:
                    self.assertIsNone(ref)
                    continue
                entry = chart["examples"][ref]
                actual = by_id.loc[int(ref)]
                self.assertEqual(entry["label"], label)
                self.assertEqual(entry["category"], actual.category)
                self.assertEqual(entry["score"], rows.model_score.agg(side))
                self.assertTrue(actual.text.startswith(entry["text"].removesuffix("…")))

    def test_cutoff_ties_histogram_edges_and_single_class(self):
        frame = pd.DataFrame({"label": ["OR", "CG", "OR", "CG", "OR", "CG"],
                              "model_score": [0, .05, .5, .5, .95, 1],
                              "review_id": range(1, 7), "category": "Sample", "text": "sample"})
        charts = threshold_data(frame, "Sample")
        self.assertEqual([x for x in charts["hist"]["OR"] if x], [1, 1, 1])
        self.assertEqual([i for i, x in enumerate(charts["hist"]["CG"]) if x], [1, 10, 19])
        self.assertEqual([i for i, x in enumerate(score_bins(frame)["OR"]) if x], [0, 10, 19])
        self.assertEqual([charts["states"][50][x] for x in ("tn", "fp", "fn", "tp")], [1, 2, 1, 2])
        self.assertEqual(charts["states"][100]["tp"], 1)
        self.assertIsNone(charts["states"][0]["missed"])
        only_original = threshold_data(frame[frame.label.eq("OR")], "Sample")
        self.assertEqual(only_original["states"][100]["f1"], 0)
        self.assertIsNone(only_original["states"][100]["flagged"])

    def test_star_example_explains_the_two_rule_cutoffs(self):
        score, _ = self.model.explain_terms(DEMO_TEXT)
        sample = rating_case(DEMO_TEXT, 4, score)
        self.assertEqual(f"{sample['score']:.1%}", "42.9%")
        for stars, votes, weighted, generated in [(4, 1, .20, False), (5, 2, .50, True)]:
            s = sample["states"][stars - 1]
            self.assertEqual(s["votes"], votes)
            self.assertAlmostEqual(s["weighted"], weighted)
            self.assertEqual([s["four_cg"], s["six_cg"]], [generated, generated])

    @patch("reviewlab.visuals.mount")
    def test_evidence_keeps_signed_terms_and_stages_conserve_counts(self, mount):
        row = self.test.loc[self.test.review_id.eq(186)].iloc[0]
        score, evidence = self.model.explain_terms(row.text)
        term_panel(evidence, self.model.intercept)
        kind, data = mount.call_args.args
        self.assertEqual(kind, "terms")
        self.assertIn("great product", [t["term"] for t in data["terms"]])
        self.assertLessEqual(len(data["terms"]), 6)
        self.assertTrue(any(t["effect"] < 0 for t in data["terms"]))
        self.assertAlmostEqual(data["score"], score)
        phrase = next(t for t in data["terms"] if t["term"] == "great product")
        self.assertLess(phrase["without"], data["cutoff"])
        self.assertGreater(score, data["cutoff"])
        for term in data["terms"]:
            self.assertAlmostEqual(term["effect"], term["weight"] * term["coefficient"])
            self.assertAlmostEqual(term["without"], 1 / (1 + exp(term["effect"]) * (1 - score) / score))
        data_flow(self.report)
        kind, data = mount.call_args.args
        self.assertEqual(kind, "flow")
        raw, clean, train, test = data["steps"]
        for label in ("original", "generated"):
            self.assertEqual(train[label] + test[label], clean[label])
        totals = [s["original"] + s["generated"] for s in [raw, clean, train, test]]
        self.assertEqual(totals, [40432, 40239, 32191, 8048])
