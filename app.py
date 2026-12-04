from html import escape
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from reviewlab.benchmark import load_bundle
from reviewlab.data import BUNDLE
from reviewlab.model import MODEL_THRESHOLD, RULE_THRESHOLD, rule_signals, words
from reviewlab.weighted_rules import WEIGHTED_THRESHOLD, weighted_evidence


st.set_page_config(page_title="Amazon review screening", page_icon="📖", layout="wide")


@st.cache_resource
def experiment(path: str, modified_ns: int):
    return load_bundle(Path(path))


def contribution_table(heading, effects, color, scale):
    st.markdown(f"**{heading}**")
    if not effects:
        st.caption("No matching terms in this direction.")
        return
    for term, effect in effects[:5]:
        magnitude = min(abs(effect) / scale, 1.0) * 100
        st.html(
            f'<div class="effect"><span>{escape(term)}</span>'
            f'<i><b style="width:{magnitude:.2f}%;background:{color}"></b></i>'
            f'<strong>{effect:+.3f}</strong></div>'
        )


def render_scores(model, text, rating, label=None):
    probability, evidence = model.explain_terms(text)
    effects = [(item.term, item.contribution) for item in evidence]
    signals = rule_signals(text, rating)
    votes = sum(rule.active for rule in signals)
    model_label = "CG" if probability >= MODEL_THRESHOLD else "OR"
    rule_label = "CG" if votes >= RULE_THRESHOLD else "OR"
    cols = st.columns(3)
    cols[0].metric("Model score for CG", f"{probability:.1%}" if effects else "No match")
    cols[0].caption(f"Model prediction · {model_label}" if effects else "No terms in the fitted vocabulary")
    cols[1].metric("Simple rule votes", f"{votes} / 4")
    cols[1].caption(f"Rule prediction · {rule_label}")
    cols[2].metric("Source label", label or "Unknown")
    cols[2].caption({"CG": "Computer-generated", "OR": "Original Amazon text"}.get(label, "Custom input"))
    st.divider()
    details, rules = st.columns([1.35, 1], gap="large")
    with details:
        st.subheader("Words behind the score")
        st.caption("Each value is the learned coefficient × this review’s TF-IDF weight, in log-odds. "
                   "Positive values favor CG and negative values favor OR.")
        if effects:
            max_effect = max(abs(value) for _, value in effects) or 1.0
            cg, original = st.columns(2)
            with cg:
                contribution_table("Toward generated", [pair for pair in effects if pair[1] > 0],
                                   "#00695e", max_effect)
            with original:
                contribution_table("Toward original", [pair for pair in reversed(effects) if pair[1] < 0],
                                   "#8a4c26", max_effect)
            with st.expander("All term contributions"):
                total = sum(value for _, value in effects)
                st.caption(f"Intercept {model.intercept:+.4f} + term sum {total:+.4f} "
                           f"= log-odds {model.intercept + total:+.4f}.")
                st.write("The coefficient is shared across reviews. A term’s local contribution "
                         "depends on its weight here. These associations describe this training corpus. "
                         "Purchase history and the writer’s intent would require independent evidence.")
                values = [(item.term, item.tfidf, item.coefficient, item.contribution) for item in evidence]
                feature_columns = ["Term", "TF-IDF (x)", "Coefficient (w)", "Contribution (w × x)"]
                st.dataframe(pd.DataFrame(values, columns=feature_columns), hide_index=True,
                             column_config={key: st.column_config.NumberColumn(format="%.4f")
                                            for key in feature_columns[1:]})
        else:
            st.info("The inspector abstains when no training term matches. The fixed benchmark "
                    "uses the intercept-only score for these rows.")
    with rules:
        st.subheader("Rule evidence")
        st.caption("Two or more active rules assign the CG label.")
        for rule in signals:
            flag = "Active" if rule.active else "Off"
            st.html(f'<div class="rule"><div><b>{escape(rule.name)}</b>'
                    f'<small>{escape(rule.detail)}</small></div>'
                    f'<span class="flag {flag.lower()}">{flag}</span></div>')
        with st.expander("Six weighted rules"):
            result = weighted_evidence(text, rating)
            decision = "CG" if result.score >= WEIGHTED_THRESHOLD else "OR"
            st.write(f"**{result.score:.2f} / 1.00** · prediction **{decision}** · threshold 0.45")
            st.dataframe(pd.DataFrame(result.points.items(), columns=["Signal", "Points"]),
                         hide_index=True)


def heldout_review(test: pd.DataFrame):
    category_col, case_col, id_col = st.columns([1, 1.05, 0.8])
    category = category_col.selectbox("Product category", ["All categories", *sorted(test.category.unique())])
    cases = ["All reviews", "Model vs four rules disagree", "Model vs six rules disagree",
             "Model false positive", "Model false negative"]
    case = case_col.selectbox("Show cases", cases)
    subset = test if category == "All categories" else test.loc[test.category.eq(category)]
    predicted = subset.model_score.ge(MODEL_THRESHOLD)
    filters = {
        "Model vs four rules disagree": predicted.ne(subset.rule_votes.ge(RULE_THRESHOLD)),
        "Model vs six rules disagree": predicted.ne(subset.weighted_score.ge(WEIGHTED_THRESHOLD)),
        "Model false positive": predicted & subset.label.eq("OR"),
        "Model false negative": ~predicted & subset.label.eq("CG"),
    }
    if case in filters:
        subset = subset.loc[filters[case]]
    if subset.empty:
        st.info("No held-out reviews match these filters.")
        return None
    ids = subset.review_id.tolist()
    # This held-out example has evidence in both directions and the methods disagree.
    index = ids.index(26) if 26 in ids else 0
    selected = id_col.selectbox("Review ID", ids, index=index, format_func=lambda val: f"#{val:05d}")
    row = subset.loc[subset.review_id.eq(selected)].iloc[0]
    st.caption(f"{len(subset):,} matching records · {row.category} · {row.rating}/5 stars")
    st.html(f'<blockquote class="review">{escape(row.text)}</blockquote>')
    return row.text, int(row.rating), row.label


def custom_review():
    with st.form("custom_input"):
        text = st.text_area("English review", placeholder="Paste or write a product review…",
                            height=110, max_chars=5000)
        rating = st.select_slider("Star rating for the rules", options=[1, 2, 3, 4, 5], value=4)
        submitted = st.form_submit_button("Screen review", type="primary")
    if submitted:
        st.session_state.pop("screened_review", None)
        if not words(text):
            st.warning("Enter review text containing at least one word.")
        else:
            st.session_state["screened_review"] = (text.strip(), rating, None)
    last = st.session_state.get("screened_review")
    if last:
        st.caption(f"Last submitted review · {last[1]}/5 stars")
        st.html(f'<blockquote class="review">{escape(last[0])}</blockquote>')
    return last


def inspector(model, test):
    st.subheader("Review inspector")
    source = st.radio("Review source", ["Held-out example", "Write a review"], horizontal=True,
                      label_visibility="collapsed")
    if source == "Held-out example":
        st.session_state.pop("screened_review", None)
        entry = heldout_review(test)
    else:
        entry = custom_review()
    if entry:
        render_scores(model, *entry)


def matrix(title, numbers):
    a, b = numbers[0]
    c, d = numbers[1]
    st.html(f'''<table class="matrix">
       <caption>{title}</caption><thead><tr><th>Source ↓ / prediction →</th><th>OR</th><th>CG</th></tr></thead>
       <tbody><tr><th>OR · original</th><td class="match">{a:,}</td><td>{b:,}</td></tr>
       <tr><th>CG · generated</th><td>{c:,}</td><td class="match">{d:,}</td></tr></tbody></table>''')


def benchmark(test, report):
    st.subheader("Held-out benchmark")
    st.caption("The primary comparison uses F1 for GPT-2-generated text (CG) at fixed thresholds. "
               "The method with higher CG F1 performs better on this task. "
               "Precision, recall and ROC-AUC give context.")
    category = st.selectbox("Benchmark category", ["All categories", *sorted(report["categories"])])
    subset = test if category == "All categories" else test.loc[test.category.eq(category)]
    metrics = report["overall"] if category == "All categories" else report["categories"][category]
    model, rules, weighted = metrics["model"], metrics["rules"], metrics["weighted_rules"]
    n = len(subset)
    positives = int(subset.target.sum())
    st.caption(f"{n:,} test reviews · {positives:,} CG and {n - positives:,} OR · "
               "CG is the positive class for all metrics.")
    comparison = pd.DataFrame([
        {"Method": name, **{col: row[key] for col, key in [
            ("Precision", "precision"), ("Recall", "recall"), ("F1", "f1"), ("ROC-AUC", "roc_auc")]}}
        for name, row in [("TF-IDF + logistic regression", model), ("Six weighted rules", weighted),
                          ("Four fixed rules", rules)]
    ])
    st.dataframe(comparison, hide_index=True,
                 column_config={key: st.column_config.NumberColumn(format="%.3f")
                                for key in ["Precision", "Recall", "F1", "ROC-AUC"]})
    st.caption(f"Class-balance reference · Assigning CG to every row gives "
               f"F1 = {2 * positives / (n + positives):.3f} and ROC-AUC = 0.500.")
    left, right = st.columns(2, gap="large")
    with left:
        matrix("TF-IDF + logistic regression", model["matrix"])
    with right:
        matrix("Six weighted rules", weighted["matrix"])
    with st.expander("Confusion matrix for the four fixed rules"):
        matrix("Four fixed rules", rules["matrix"])
    fp, fn = model["matrix"][0][1], model["matrix"][1][0]
    st.write(f"The model flagged **{fp:,} original reviews** and missed **{fn:,} generated reviews** "
             "in this selection.")
    with st.expander("Metric definitions and decision thresholds"):
        st.markdown("**Precision** is the fraction of CG predictions carrying the CG source label. "
                    "**Recall** is the fraction of CG rows found. **F1** is their harmonic mean. "
                    "**ROC-AUC** measures ranking across thresholds, using model scores, weighted scores or votes.")
        st.write("The thresholds are 0.50 for logistic regression, 0.45 for the six weighted rules, "
                 "and two votes for the four simple rules. All methods use the same held-out rows.")
    st.download_button("Download benchmark JSON", json.dumps(report, indent=2),
                       file_name="benchmark.json", mime="application/json")


def method(report):
    st.subheader("Data and method")
    audit = report["audit"]
    cols = st.columns(3)
    for col, title, value in zip(cols, ["Source reviews", "Training reviews", "Held-out reviews"],
                                 [audit["source_rows"], report["train_rows"], report["test_rows"]]):
        col.metric(title, f"{value:,}")
    st.markdown("**What the labels mean**")
    st.write(f"The Fake Reviews Dataset contains {audit['source_labels']['OR']:,} OR and "
             f"{audit['source_labels']['CG']:,} CG records before cleaning. "
             "OR marks an original Amazon review in the research corpus. CG marks a text produced by "
             "the authors’ GPT-2 generator. The labels describe provenance. A model score cannot establish "
             "a purchase, the writer’s intent, or whether an individual review is fraudulent.")
    st.markdown("**Preparation and split**")
    st.write(f"After normalization, {audit['empty_after_cleaning']} rows had no content tokens. "
             f"Cleaning removed {audit['duplicate_rows']} exact repeats and "
             f"{audit['conflicting_label_rows']} rows in groups with conflicting source labels.")
    st.write(f"Before splitting, {audit['near_duplicate_rows']} additional rows were removed as "
             f"near duplicates. Reviews were linked when the Jaccard similarity of their sets of "
             f"adjacent content-word pairs reached {audit['near_threshold']:.0%}. "
             "Matching links were grouped across all categories. For a single-label group, "
             "only the earliest source record was retained.")
    st.write(f"The remaining {audit['usable_rows']:,} reviews were split 80/20 by label and category "
             f"with seed {report['seed']}. Vocabulary and inverse document frequencies were fitted on training data.")
    if audit["near_pair_examples"]:
        with st.expander("Show examples of near duplicates"):
            st.caption("These are source CSV row IDs before splitting. Similarity is the number of shared "
                       "word pairs divided by the number of distinct word pairs across the two reviews.")
            examples = pd.DataFrame([
                {"First ID": f"#{pair['review_ids'][0]:05d}", "Second ID": f"#{pair['review_ids'][1]:05d}",
                 "Shared": pair["shared_shingles"], "Distinct across both": pair["union_shingles"],
                 "Similarity": pair["shared_shingles"] / pair["union_shingles"]}
                for pair in audit["near_pair_examples"]
            ])
            st.dataframe(examples, hide_index=True,
                         column_config={"Similarity": st.column_config.NumberColumn(format="%.3f")})
    st.markdown("**What the model sees**")
    st.write(f"The model uses {report['features']:,} text features, comprising unigrams and bigrams. "
             "The rules also use star rating. Dataset fields support a product-category filter. "
             "Product IDs, reviewer IDs and purchase verification are unavailable.")
    with st.expander("How a score links back to its review"):
        st.markdown(
            "| Stored information | How the prototype uses it |\n"
            "| --- | --- |\n"
            "| Source CSV row ID | Links a held-out prediction back to the original record. |\n"
            "| Text and rating | The classifier uses text. The rules also inspect the rating. |\n"
            "| Category and OR/CG label | Determine the stratified split and allow results to be checked by category. |\n"
            "| Score and rule outcomes | Stored with each held-out ID so a prediction and its error can be reproduced. |"
        )
        st.caption("A platform moderation queue would also need decision history and authorized account "
                   "or transaction evidence. This local experiment has no account data and removes no reviews.")
    st.markdown("**Data credit**")
    st.markdown("J. Salminen, C. Kandpal, A. M. Kamel, S. Jung and B. J. Jansen. "
                "The demo includes a filtered, scored subset of their 2021 data release. "
                "[Dataset](https://osf.io/tyue9/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) · "
                "[Research paper](https://doi.org/10.1016/j.jretconser.2021.102771)")


st.html(Path(__file__).with_name("style.css"))
st.title("Amazon review screening")
st.caption("An explainable comparison of original and computer-generated product reviews.")
if not BUNDLE.is_file():
    st.error("The experiment bundle is missing. Rebuild it with python -m reviewlab.train.")
    st.stop()
model, test, report = experiment(str(BUNDLE), BUNDLE.stat().st_mtime_ns)
workspace = st.segmented_control("Workspace", ["Inspect", "Benchmark", "Data & method"],
                                 default="Inspect", required=True, label_visibility="collapsed")
if workspace == "Inspect":
    inspector(model, test)
elif workspace == "Benchmark":
    benchmark(test, report)
else:
    method(report)
