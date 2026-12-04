import json
from pathlib import Path

import pandas as pd
import streamlit as st

from reviewlab.benchmark import load_bundle
from reviewlab.data import BUNDLE
from reviewlab.inspector import inspector
from reviewlab.visuals import cover, data_flow, mount, threshold_data


st.set_page_config(page_title="Amazon review screening", page_icon="📖", layout="wide")


@st.cache_resource
def experiment(path: str, modified_ns: int):
    return load_bundle(Path(path))


def glossary():
    with st.popover("Glossary / Terimler", key="glossary"):
        st.markdown("**OR · Original review**  \nAn original Amazon text. Türkçesi *özgün yorum*.")
        st.markdown("**CG · Computer-generated review**  \nText the researchers generated with GPT-2. "
                    "Türkçesi *bilgisayarla üretilmiş yorum*.")
        st.markdown("**TF-IDF · Term frequency–inverse document frequency**  \n"
                    "A word gains weight if it appears often in this review and rarely across the training reviews. "
                    "Bir kelime bu yorumda sık, eğitim kümesinde seyrek geçiyorsa daha fazla ağırlık alır.")
        st.markdown("**F1 · F1 score**  \nCombines how many generated reviews are found with how often a flag is correct. "
                    "Üretilmiş yorumları bulma ile işaretlenenlerde isabeti birlikte ölçer.")
        st.markdown("**False positive · Yanlış alarm**  \nAn original review is flagged as generated.")
        st.markdown("**False negative · Gözden kaçan yorum**  \nA generated review is classified as original.")


def matrix(title, numbers):
    (tn, fp), (fn, tp) = numbers
    st.html(f'''<table class="matrix">
      <caption>{title}</caption>
      <thead><tr><th scope="col">Dataset label</th><th scope="col">Predicted original</th>
        <th scope="col">Predicted generated</th></tr></thead>
      <tbody><tr><th scope="row">Amazon original</th><td class="match">{tn:,}</td><td>{fp:,}</td></tr>
      <tr><th scope="row">GPT-2 generated</th><td>{fn:,}</td><td class="match">{tp:,}</td></tr></tbody></table>''')


def benchmark(test, report):
    st.header("How well did each method do?")
    st.write("Explore the text model’s cutoff on the same test reviews used to compare all three methods.")
    category = st.selectbox("Product category for test results", ["All categories", *sorted(report["categories"])],
                            key="results_category", persist_state="session")
    metrics = report["overall"] if category == "All categories" else report["categories"][category]
    methods = {"TF-IDF + logistic regression": metrics["model"], "Six weighted rules": metrics["weighted_rules"],
               "Four fixed rules": metrics["rules"]}
    (tn, fp), (fn, tp) = metrics["model"]["matrix"]
    n, positives = tn + fp + fn + tp, fn + tp
    st.caption(f"{n:,} test reviews · {positives:,} generated and {n - positives:,} original")
    sample = test if category == "All categories" else test.loc[test.category.eq(category)]
    mount("threshold", threshold_data(sample, category))
    st.subheader("Published results at the fixed thresholds")
    st.write("F1 combines how many generated reviews a method found with how often it was right when it flagged one. "
             "A score of 1 is perfect.")
    bars = []
    for i, (name, scores) in enumerate(methods.items()):
        value = scores["f1"]
        bars.append(f'<li><span>{name}</span><i aria-hidden="true"><b class="bar-{i}" style="width:{100*value:.2f}%"></b>'
                    f'</i><strong>{value:.3f}</strong></li>')
    st.html('<div class="f1-panel"><h3>F1 for generated reviews</h3><ul>' + ''.join(bars) + '</ul></div>')
    st.write(f"The text model found **{tp:,} of {positives:,} generated reviews**. "
             f"It flagged **{fp:,} original reviews** and missed **{fn:,} generated reviews**.")
    st.subheader("Where did the mistakes happen?")
    method = st.selectbox("Method for the confusion matrix", list(methods), key="matrix_method", persist_state="session")
    st.caption("Read across a row to see how the method classified reviews with that source label.")
    matrix(method, methods[method]["matrix"])
    with st.expander("Precision, recall and other metrics"):
        st.write("Precision is the share of flagged reviews that were generated. Recall is the share of all generated "
                 "reviews found. F1 is their harmonic mean. ROC-AUC measures how well scores rank the two classes.")
        fields = {"Precision": "precision", "Recall": "recall", "F1": "f1", "ROC-AUC": "roc_auc"}
        table = [{"Method": name, **{col: row[key] for col, key in fields.items()}} for name, row in methods.items()]
        st.dataframe(pd.DataFrame(table), hide_index=True,
                     column_config={col: st.column_config.NumberColumn(format="%.3f") for col in fields})
        st.caption(f"Always predicting generated text gives F1 = {2 * positives / (n + positives):.3f} "
                   "at this class balance. Its ROC-AUC is 0.500.")
        st.caption(f"The model threshold is {report['model_threshold']:.2f}. Six weighted rules use "
                   f"{report['weighted_rule_threshold']:.2f}, and the four-rule method needs "
                   f"{report['rule_vote_threshold']} votes.")
    st.download_button("Download full benchmark (JSON)", json.dumps(report, indent=2), file_name="benchmark.json",
                       mime="application/json", key="download_report")


def method(report):
    audit = report["audit"]
    st.header("Where do the reviews come from?")
    st.write("Salminen and colleagues released the English Fake Reviews Dataset on the Open Science Framework. "
             "The app reads the published dataset. It does not fetch live Amazon reviews.")
    data_flow(report)
    with st.expander("Source labels and exact totals"):
        st.markdown(f"**Amazon original (OR)** · {audit['source_labels']['OR']:,} original Amazon reviews.  \n"
                    f"**GPT-2 generated (CG)** · {audit['source_labels']['CG']:,} reviews produced by the researchers with GPT-2.")
        cols = st.columns(3)
        for col, name, value in zip(cols, ["Source reviews", "Training reviews", "Test reviews"],
                                    [audit["source_rows"], report["train_rows"], report["test_rows"]]):
            col.metric(name, f"{value:,}", border=True)
    st.subheader("How were training and testing kept separate?")
    st.write(f"Cleaning removed {audit['empty_after_cleaning']} entries with no usable words, {audit['duplicate_rows']} "
             f"exact repeats and {audit['near_duplicate_rows']} additional near duplicates before the split. "
             f"The remaining {audit['usable_rows']:,} reviews were split 80/20 by label and category with seed {report['seed']}. "
             "Only training reviews were used to learn word weights and fit the model.")
    if audit["near_pair_examples"]:
        with st.expander("Show examples of near duplicates"):
            st.write(f"A pair of reviews was linked when at least {audit['near_threshold']:.0%} of its distinct adjacent "
                     "word pairs were shared. Linked reviews were grouped across categories. The earliest record from "
                     "each single-label group was kept. "
                     f"{audit['conflicting_label_rows']} rows belonged to groups with conflicting labels.")
            examples = pd.DataFrame([
                {"First ID": f"#{pair['review_ids'][0]:05d}", "Second ID": f"#{pair['review_ids'][1]:05d}",
                 "Shared": pair["shared_shingles"], "Distinct across both": pair["union_shingles"],
                 "Similarity": pair["shared_shingles"] / pair["union_shingles"]}
                for pair in audit["near_pair_examples"]
            ])
            st.dataframe(examples, hide_index=True, column_config={"Similarity": st.column_config.NumberColumn(format="%.3f")})
    with st.expander("What the model reads and stores"):
        st.write(f"The model uses {report['features']:,} words and word pairs. The four-rule and six-rule methods "
                 "can also use the star rating. The dataset contains no product IDs, reviewer IDs or purchase verification.")
        st.markdown(
            "| Stored information | Use |\n| --- | --- |\n"
            "| Source CSV row ID | Links each scored review to its original record. |\n"
            "| Text and rating | Input for the classifier and rule comparisons. |\n"
            "| Category and source label | Stratified split and category-level evaluation. |\n"
            "| Score and rule outcomes | Allow errors to be checked and reproduced. |"
        )
        st.caption("Investigating a seller would require independent account or transaction evidence. The app removes no reviews.")
    st.markdown("**Source and licence**  \nJ. Salminen, C. Kandpal, A. M. Kamel, S. Jung and B. J. Jansen. "
                "The app uses a cleaned and scored subset of their 2021 release. "
                "[Dataset](https://osf.io/tyue9/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · "
                "[Research paper](https://doi.org/10.1016/j.jretconser.2021.102771)")


st.html(Path(__file__).with_name("style.css"))
if not BUNDLE.is_file():
    st.title("Amazon review screening")
    st.error("The experiment bundle is missing. Rebuild it with python -m reviewlab.train.")
    st.stop()
model, test, report = experiment(str(BUNDLE), BUNDLE.stat().st_mtime_ns)
cover(test)
with st.container(horizontal=True, vertical_alignment="center", key="view_tools"):
    workspace = st.segmented_control("Choose a view", ["Inspect", "Test results", "Data & method"],
                                     default="Inspect", required=True, wrap=True, label_visibility="collapsed", key="workspace")
    glossary()
if workspace == "Inspect":
    inspector(model, test)
elif workspace == "Test results":
    benchmark(test, report)
else:
    method(report)
