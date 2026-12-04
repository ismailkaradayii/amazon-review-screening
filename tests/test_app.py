from pathlib import Path
import unittest

from streamlit.testing.v1 import AppTest


APP = Path(__file__).resolve().parents[1] / "app.py"


class InspectorTests(unittest.TestCase):
    def setUp(self):
        self.app = AppTest.from_file(str(APP), default_timeout=20).run()

    def test_heldout_filter_and_model_false_positive(self):
        app = self.app
        self.assertEqual(app.metric[2].value, "CG")
        app.selectbox[0].select("Home and Kitchen").run()
        app.selectbox[1].select("Model false positive").run()
        app.selectbox[2].select(186).run()
        self.assertFalse(app.exception)
        self.assertEqual([metric.value for metric in app.metric], ["63.3%", "2 / 4", "OR"])
        evidence = app.dataframe[0].value
        term = evidence.set_index("Term").loc["great product"]
        self.assertAlmostEqual(term["TF-IDF (x)"] * term["Coefficient (w)"], term["Contribution (w × x)"])

    def test_custom_text_empty_unknown_and_known(self):
        app = self.app
        app.radio[0].set_value("Write a review").run()
        app.button[0].click().run()
        self.assertTrue(app.warning)
        app.text_area[0].set_value("zyxqvzyxqv")
        app.button[0].click().run()
        self.assertEqual(app.metric[0].value, "No match")
        app.text_area[0].set_value("The coffee grinder makes a consistent grind.")
        app.button[0].click().run()
        self.assertTrue(app.metric[0].value.endswith("%"))
        self.assertEqual(app.metric[2].value, "Unknown")
        self.assertFalse(app.exception)

    def test_category_benchmark_and_data_view(self):
        app = self.app
        app.segmented_control[0].set_value("Benchmark").run()
        app.selectbox[0].select("Books").run()
        self.assertTrue(any("872 test reviews" in item.value for item in app.caption))
        self.assertTrue(any("primary comparison" in item.value for item in app.caption))
        self.assertEqual(len(app.dataframe[0].value), 3)
        app.segmented_control[0].set_value("Data & method").run()
        self.assertFalse(app.exception)
        self.assertEqual([metric.value for metric in app.metric], ["40,432", "32,191", "8,048"])
        self.assertTrue(any("125 additional rows" in item.value for item in app.markdown))
        pairs = app.dataframe[0].value.set_index(["First ID", "Second ID"])
        self.assertEqual(pairs.loc[("#00984", "#16033"), "Similarity"], 0.8)
        self.assertTrue(any("Source CSV row ID" in item.value for item in app.markdown))
