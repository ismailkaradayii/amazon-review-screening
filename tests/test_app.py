from pathlib import Path
import json
import unittest

from streamlit.testing.v1 import AppTest


PROJECT = Path(__file__).resolve().parents[1]
APP = PROJECT / "app.py"


def html_block(app, marker):
    return next(item.proto.body for item in app.get("html")
                if not item.proto.body.startswith("<style>") and marker in item.proto.body)


class InspectorTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(APP), default_timeout=20).run()
        self.report = json.loads((PROJECT / "results/benchmark.json").read_text(encoding="utf-8"))

    def test_guided_examples_have_the_expected_predictions_and_explanations(self):
        app = self.app
        self.assertEqual(app.radio(key="review_source").value, "Guided examples")
        self.assertFalse(app.selectbox)
        for choice, review_id, score, status, source in [
            ("Correct prediction", "00026", "98.7%", "Matches dataset", "GPT-2 generated"),
            ("False alarm", "00186", "63.3%", "False alarm", "Amazon original"),
            ("Missed review", "00055", "46.7%", "Missed generated review", "GPT-2 generated"),
        ]:
            with self.subTest(choice=choice):
                app.pills(key="guided_example").set_value(choice).run()
                card = html_block(app, "review-spread")
                self.assertIn(f"Test review #{review_id}", card)
                self.assertIn(f"<dd>{score}</dd>", card)
                self.assertIn(f'<span class="status">{status}</span>', card)
                self.assertIn(f"<dt>Dataset label</dt><dd>{source}</dd>", card)
                if review_id == "00186":
                    term = app.dataframe[0].value.set_index("Term").loc["great product"]
                    self.assertAlmostEqual(term["TF-IDF (x)"] * term["Coefficient (w)"], term["Contribution (w × x)"])
                self.assertFalse(app.exception)

    def test_browse_by_category_case_and_id_and_reset_filters(self):
        app = self.app
        app.radio(key="review_source").set_value("Browse test reviews").run()
        app.selectbox(key="browse_category").select("Home and Kitchen").run()
        app.selectbox(key="browse_case").select("Model false positive").run()
        app.selectbox(key="browse_id").select(186).run()
        self.assertIn("Test review #00186", html_block(app, "review-spread"))
        app.selectbox(key="browse_case").select("Model false negative").run()
        self.assertIn("Missed generated review", html_block(app, "review-spread"))
        app.selectbox(key="browse_category").select("Books").run()
        self.assertIn("<span>Books</span>", html_block(app, "review-spread"))
        app.selectbox(key="browse_category").select("All categories").run()
        app.selectbox(key="browse_case").select("All reviews").run()
        self.assertTrue(any("8,048 matching test reviews" in item.value for item in app.caption))
        self.assertFalse(app.exception)

    def test_custom_validation_abstention_and_submitted_review_survives_navigation(self):
        app = self.app
        app.radio(key="review_source").set_value("Write your own").run()
        app.button[0].click().run()
        self.assertTrue(app.warning)
        app.text_area(key="draft_text").set_value("zyxqvzyxqv")
        app.button[0].click().run()
        card = html_block(app, "review-spread")
        self.assertIn("No matching words", card)
        self.assertIn("<dd>No score</dd>", card)
        self.assertIn("<dt>Dataset label</dt><dd>Unknown</dd>", card)
        sample = "My <b>coffee grinder</b> makes a consistent grind."
        app.text_area(key="draft_text").set_value(sample)
        app.select_slider(key="draft_rating").set_value(3)
        app.button[0].click().run()
        card = html_block(app, "review-spread")
        self.assertIn("&lt;b&gt;coffee grinder&lt;/b&gt;", card)
        self.assertIn("Source unknown", card)
        self.assertNotIn("No score", card)
        app.segmented_control(key="workspace").set_value("Test results").run()
        app.segmented_control(key="workspace").set_value("Inspect").run()
        self.assertEqual(app.text_area(key="draft_text").value, sample)
        self.assertEqual(app.select_slider(key="draft_rating").value, 3)
        self.assertEqual(html_block(app, "review-spread"), card)
        app.text_area(key="draft_text").set_value("   ")
        app.button[0].click().run()
        self.assertTrue(app.warning)
        self.assertFalse(any('class="review-spread"' in el.proto.body for el in app.get("html")))
        self.assertFalse(app.exception)

    def test_long_custom_text_has_keyboard_accessible_full_review(self):
        app = self.app
        app.radio(key="review_source").set_value("Write your own").run()
        app.text_area(key="draft_text").set_value("coffee " * 65 + "finalword")
        app.button[0].click().run()
        card = html_block(app, "review-spread")
        self.assertIn("<summary>Read full review (66 words)</summary>", card)
        self.assertIn("finalword</p></details>", card)

    def test_category_results_bars_and_each_confusion_matrix_use_the_saved_counts(self):
        app = self.app
        app.segmented_control(key="workspace").set_value("Test results").run()
        for category in ["All categories", "Books"]:
            app.selectbox(key="results_category").select(category).run()
            metrics = self.report["overall"] if category == "All categories" else self.report["categories"][category]
            n = self.report["test_rows"] if category == "All categories" else metrics["rows"]
            self.assertTrue(any(f"{n:,} test reviews" in x.value for x in app.caption))
            bars = html_block(app, "f1-panel")
            for name, key in [("TF-IDF + logistic regression", "model"), ("Six weighted rules", "weighted_rules"),
                              ("Four fixed rules", "rules")]:
                self.assertIn(f'<strong>{metrics[key]["f1"]:.3f}</strong>', bars)
                app.selectbox(key="matrix_method").select(name).run()
                (tn, fp), (fn, tp) = metrics[key]["matrix"]
                matrix = html_block(app, 'class="matrix"')
                self.assertIn(f"<caption>{name}</caption>", matrix)
                self.assertIn(f'>{tn:,}</td><td>{fp:,}</td>', matrix)
                self.assertIn(f'<td>{fn:,}</td><td class="match">{tp:,}</td>', matrix)
            self.assertEqual(len(app.dataframe[0].value), 3)
        self.assertFalse(app.exception)

    def test_data_audit_and_glossary(self):
        app = self.app
        app.segmented_control(key="workspace").set_value("Data & method").run()
        self.assertEqual([metric.value for metric in app.metric], ["40,432", "32,191", "8,048"])
        self.assertTrue(any("125 additional near duplicates" in item.value for item in app.markdown))
        pairs = app.dataframe[0].value.set_index(["First ID", "Second ID"])
        self.assertEqual(pairs.loc[("#00984", "#16033"), "Similarity"], 0.8)
        self.assertTrue(any("Source CSV row ID" in item.value for item in app.markdown))
        glossary = "\n".join(x.value for x in app.get("popover")[0].markdown)
        for item in ["Original review", "Computer-generated review", "Term frequency", "F1 score", "Yanlış alarm"]:
            self.assertIn(item, glossary)
        self.assertFalse(app.exception)
