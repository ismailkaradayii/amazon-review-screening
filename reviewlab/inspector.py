"""Streamlit interactions for inspecting one review without changing the experiment."""

from dataclasses import dataclass
from html import escape

import pandas as pd
import streamlit as st

from reviewlab.model import MODEL_THRESHOLD, RULE_THRESHOLD, rule_signals, words
from reviewlab.weighted_rules import WEIGHTED_THRESHOLD, weighted_evidence


LABELS = {"CG": "GPT-2 generated", "OR": "Amazon original"}
EXAMPLES = {
    "Correct prediction": ("CG", True, 26),
    "False alarm": ("OR", True, 186),
    "Missed review": ("CG", False, 55),
}


@dataclass(frozen=True)
class Review:
    text: str
    rating: int
    label: str | None = None
    review_id: int | None = None
    category: str | None = None

    @classmethod
    def from_row(cls, row):
        return cls(row.text, int(row.rating), row.label, int(row.review_id), row.category)


def guided(test, name):
    label, predicted_cg, preferred = EXAMPLES[name]
    rows = test.loc[test.label.eq(label) & test.model_score.ge(MODEL_THRESHOLD).eq(predicted_cg)]
    if rows.empty:
        st.info("There is no test review for this outcome. Choose another example or browse the test set.")
        return None
    preferred_rows = rows.loc[rows.review_id.eq(preferred)]
    return Review.from_row((preferred_rows if not preferred_rows.empty else rows).iloc[0])


def browse(test):
    category_col, case_col, id_col = st.columns([1.1, 1.4, 0.9])
    category = category_col.selectbox("Product category", ["All categories", *sorted(test.category.unique())],
                                      key="browse_category", persist_state="session")
    cases = ["All reviews", "Model false positive", "Model false negative",
             "Model vs four rules disagree", "Model vs six rules disagree"]
    case = case_col.selectbox("Show cases", cases, key="browse_case", persist_state="session",
                              help="A false positive is an original marked as generated. A false negative is a missed generated review.")
    rows = test if category == "All categories" else test.loc[test.category.eq(category)]
    predicted = rows.model_score.ge(MODEL_THRESHOLD)
    conditions = {
        cases[1]: predicted & rows.label.eq("OR"), cases[2]: ~predicted & rows.label.eq("CG"),
        cases[3]: predicted.ne(rows.rule_votes.ge(RULE_THRESHOLD)),
        cases[4]: predicted.ne(rows.weighted_score.ge(WEIGHTED_THRESHOLD)),
    }
    if case in conditions:
        rows = rows.loc[conditions[case]]
    if rows.empty:
        st.info("No reviews match both filters. Try another category or choose All reviews.")
        return None
    ids = rows.review_id.tolist()
    selected = id_col.selectbox("Review ID", ids, key="browse_id", format_func=lambda n: f"#{n:05d}",
                                index=ids.index(26) if 26 in ids else 0, help="Type a source row number to find it.")
    st.caption(f"{len(ids):,} matching test reviews")
    return Review.from_row(rows.loc[rows.review_id.eq(selected)].iloc[0])


def custom():
    with st.form("custom_input"):
        text = st.text_area("Review text in English", placeholder="Paste or write an English product review…",
                            height=100, max_chars=5000, key="draft_text", persist_state="session")
        left, right = st.columns([1.4, 1], vertical_alignment="bottom")
        rating = left.select_slider("Star rating for the rules", options=[1, 2, 3, 4, 5], value=4,
                                    key="draft_rating", persist_state="session")
        submitted = right.form_submit_button("Analyze this review", type="primary")
    if submitted:
        st.session_state.pop("last_custom", None)
        if not words(text):
            st.warning("Write at least one word, then select Analyze this review.")
        else:
            st.session_state["last_custom"] = (text.strip(), int(rating))
    last = st.session_state.get("last_custom")
    if last:
        return Review(*last)
    return None


def quote_text(text):
    tokens = text.split()
    if len(tokens) <= 65:
        return f'<blockquote>{escape(text)}</blockquote>'
    preview = escape(" ".join(tokens[:45]))
    return (f'<blockquote>{preview}…</blockquote><details class="full-review">'
            f'<summary>Read full review ({len(tokens)} words)</summary><p>{escape(text)}</p></details>')


def result_card(review, probability, evidence, votes):
    actual = LABELS.get(review.label, "Unknown")
    predicted = "CG" if probability >= MODEL_THRESHOLD else "OR"
    if not evidence:
        tone, status, heading = "neutral", "No prediction", "No matching words"
        detail = "None of these words matched the training vocabulary. The model cannot give a useful score."
    elif review.label is None:
        tone, status, heading = "neutral", "Source unknown", LABELS[predicted]
        detail = "This is a model prediction. There is no dataset label to check it against."
    elif predicted == review.label:
        tone, status, heading = "match", "Matches dataset", LABELS[predicted]
        detail = "The model identified the source recorded for this review."
    else:
        tone, status, heading = "error", ("False alarm" if predicted == "CG" else "Missed generated review"), LABELS[predicted]
        detail = ("The model flagged an original Amazon review as generated." if predicted == "CG"
                  else "The model classified a GPT-2 review as an Amazon original.")
    score = f"{probability:.1%}" if evidence else "No score"
    rule_label = LABELS["CG" if votes >= RULE_THRESHOLD else "OR"]
    reference = f"Test review #{review.review_id:05d}" if review.review_id is not None else "Last submitted review"
    meta = [review.category, f"{review.rating} / 5 stars"]
    tags = "".join(f'<span>{escape(item)}</span>' for item in meta if item)
    st.html(f'''
      <div class="review-spread">
        <article class="review-paper" aria-label="Selected review">
          <p class="eyebrow">{reference}</p>
          {quote_text(review.text)}
          <div class="review-meta">{tags}</div>
        </article>
        <section class="decision-card {tone}" aria-label="Model decision" aria-live="polite">
          <div class="decision-top"><span class="eyebrow">Model prediction</span><span class="status">{status}</span></div>
          <h2>{heading}</h2><p class="decision-note">{detail}</p>
          <dl class="score-list">
            <div><dt>Score for generated text</dt><dd>{score}</dd></div>
            <div><dt>Dataset label</dt><dd>{actual}</dd></div>
            <div><dt>Four-rule prediction</dt><dd>{rule_label} <small>({votes}/4)</small></dd></div>
          </dl>
        </section>
      </div>''')


def term_list(title, items, scale, direction):
    rows = []
    for item in items[:3]:
        effect = item.contribution
        width = 100 * abs(effect) / scale
        rows.append(f'<li><span class="term">{escape(item.term)}</span>'
                    f'<i aria-hidden="true"><b style="width:{width:.2f}%"></b></i><strong>{effect:+.3f}</strong></li>')
    listing = '<ul>' + ''.join(rows) + '</ul>' if rows else '<p class="no-terms">No terms in this direction.</p>'
    return f'<div class="terms {direction}"><h4>{title}</h4>{listing}</div>'


def explanation(model, review, evidence):
    st.subheader("Why this prediction?")
    if not evidence:
        st.write("There are no matched terms to explain. In the test results, such rows use only the model intercept.")
        return
    st.write("A word or phrase can push the score toward either source. A longer bar means a larger contribution.")
    scale = max(abs(item.contribution) for item in evidence) or 1.0
    toward_cg = [item for item in evidence if item.contribution > 0]
    toward_or = [item for item in reversed(evidence) if item.contribution < 0]
    st.html('<div class="term-grid">' + term_list("Toward GPT-2", toward_cg, scale, "cg") +
            term_list("Toward original", toward_or, scale, "or") + '</div>')
    with st.expander("All term contributions"):
        total = sum(item.contribution for item in evidence)
        st.write("Each contribution is the term’s TF-IDF weight in this review multiplied by its learned coefficient. "
                 "Positive values raise the model’s log-odds for generated text. Negative values lower them.")
        st.caption(f"Intercept {model.intercept:+.4f} + term sum {total:+.4f} = log-odds {model.intercept + total:+.4f}.")
        values = [(i.term, i.tfidf, i.coefficient, i.contribution) for i in evidence]
        cols = ["Term", "TF-IDF (x)", "Coefficient (w)", "Contribution (w × x)"]
        st.dataframe(pd.DataFrame(values, columns=cols), hide_index=True,
                     column_config={c: st.column_config.NumberColumn(format="%.4f") for c in cols[1:]})
    if review.label == "OR" and toward_cg:
        st.caption("An original reviewer can use these same expressions. The model’s weights describe this training dataset.")


def rules_panel(review, signals, votes):
    st.subheader("What did the rules find?")
    st.write(f"{votes} of 4 rules matched. At least {RULE_THRESHOLD} matches predict generated text.")
    rows = []
    for rule in signals:
        name, detail = escape(rule.name), escape(rule.detail)
        flag = "Matched" if rule.active else "Off"
        rows.append(f'<li><div><strong>{name}</strong><small>{detail}</small></div>'
                    f'<span class="flag {"on" if rule.active else ""}">{flag}</span></li>')
    st.html('<ul class="rule-list">' + ''.join(rows) + '</ul>')
    with st.expander("Six weighted rules"):
        result = weighted_evidence(review.text, review.rating)
        decision = LABELS["CG" if result.score >= WEIGHTED_THRESHOLD else "OR"]
        st.write(f"**{decision}** · score {result.score:.2f} · threshold {WEIGHTED_THRESHOLD:.2f}")
        st.dataframe(pd.DataFrame(result.points.items(), columns=["Signal", "Points"]), hide_index=True)


def inspector(model, test):
    left, right = st.columns([1.25, 1], vertical_alignment="bottom")
    source = left.radio("Review source", ["Guided examples", "Write your own", "Browse test reviews"],
                        horizontal=True, key="review_source", persist_state="session")
    if source == "Guided examples":
        choice = right.pills("Choose an example", list(EXAMPLES), default="Correct prediction", required=True, wrap=True,
                             key="guided_example", persist_state="session")
        review = guided(test, choice)
    elif source == "Browse test reviews":
        review = browse(test)
    else:
        right.caption("The model was trained on English text. Your entry stays in this local session.")
        review = custom()
    if review is None:
        return
    probability, evidence = model.explain_terms(review.text)
    signals = rule_signals(review.text, review.rating)
    votes = sum(rule.active for rule in signals)
    result_card(review, probability, evidence, votes)
    st.caption(f"A score of {MODEL_THRESHOLD:.0%} or higher predicts generated text. "
               "This score cannot verify a purchase or a payment for a review.")
    left, right = st.columns([1.25, 1], gap="large")
    with left:
        explanation(model, review, evidence)
    with right:
        rules_panel(review, signals, votes)
