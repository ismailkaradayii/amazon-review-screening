"""Read-only data for the interactive review charts. Nothing here fits a model."""

from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from scipy.special import expit
import streamlit as st
from streamlit.components.v2 import component

from reviewlab.model import MODEL_THRESHOLD, RULE_THRESHOLD, rule_votes
from reviewlab.weighted_rules import WEIGHTED_THRESHOLD, weighted_evidence


ASSETS = Path(__file__).with_name("ui_assets")
VISUAL = component(
    "review_charts",
    html='<div class="visual-root"></div>',
    css=(ASSETS / "charts.css").read_text(encoding="utf-8"),
    js=(ASSETS / "charts.js").read_text(encoding="utf-8"),
)
EDGES = np.arange(0, 101, 5) / 100
DEMO_TEXT = "Good product for my kitchen."


def mount(kind, data):
    # Preserve local interactions across unrelated Streamlit reruns, and reset for a different review or category.
    signature = sha256(json.dumps(data, separators=(",", ":"), allow_nan=False).encode()).hexdigest()[:20]
    VISUAL(key=f"visual_{kind}", data={"kind": kind, "signature": signature, **data})


def score_bins(frame):
    return {label: np.histogram(frame.loc[frame.label.eq(label), "model_score"], bins=EDGES)[0].tolist()
            for label in ("OR", "CG")}


def cover(test):
    counts = score_bins(test)
    peak = max(1, *counts["OR"], *counts["CG"])
    columns = []
    for i, (original, generated) in enumerate(zip(counts["OR"], counts["CG"])):
        columns.append(f'<span title="{i*5}–{(i+1)*5}% · {original:,} original · {generated:,} generated">'
                       f'<i style="height:{46*original/peak:.3f}%"></i><b style="height:{46*generated/peak:.3f}%"></b></span>')
    st.html(f'''<header class="masthead lab-cover">
      <div class="cover-copy"><p class="eyebrow"><i aria-hidden="true"></i> E-commerce project</p>
        <h1 id="amazon-review-screening">Amazon review <em>screening</em></h1>
        <p>What gives a generated review away? Follow the words, change a star rating and see where the model gets it wrong.</p></div>
      <figure class="cover-figure"><figcaption>Model scores <small>{len(test):,} test reviews</small></figcaption>
        <div class="cover-bars" role="img" aria-label="Score distribution. Amazon originals cluster at low scores above the line. GPT-2 reviews cluster at high scores below it.">{''.join(columns)}</div>
        <div class="cover-axis"><span>0%</span><span>Score for generated text</span><span>100%</span></div>
        <div class="cover-legend"><span><i></i>Amazon original</span><span><i></i>GPT-2 generated</span></div>
      </figure></header>''')


def threshold_data(frame, category):
    """Compute each preview directly from the frozen scores, including threshold ties."""
    frames = [frame.loc[frame.label.eq(label)].sort_values(["model_score", "review_id"]) for label in ("OR", "CG")]
    cuts = np.arange(101) / 100.0
    indices = [np.searchsorted(group.model_score.to_numpy(), cuts, side="left") for group in frames]
    n_or, n_cg = map(len, frames)
    examples, states = {}, []

    def example(group, index):
        row = group.iloc[index]
        ref = str(int(row.review_id))
        if ref not in examples:
            excerpt = str(row.text)
            examples[ref] = {"text": excerpt if len(excerpt) <= 300 else excerpt[:297].rstrip() + "…",
                             "category": str(row.category), "score": float(row.model_score), "label": str(row.label)}
        return ref

    for o, g in zip(*indices):
        tn, fn = int(o), int(g)
        fp, tp = n_or - tn, n_cg - fn
        states.append({"fp": fp, "fn": fn, "tp": tp, "tn": tn,
                       "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
                       "flagged": example(frames[0], tn) if fp else None,
                       "missed": example(frames[1], fn - 1) if fn else None})
    return {"category": category, "rows": len(frame), "published": round(100 * MODEL_THRESHOLD),
            "hist": score_bins(frame), "states": states, "examples": examples}


def rating_case(text, base, score):
    states = []
    for rating in range(1, 6):
        weighted = weighted_evidence(text, rating)
        votes = rule_votes(text, rating)
        states.append({"votes": votes, "weighted": weighted.score, "four_cg": votes >= RULE_THRESHOLD,
                       "six_cg": weighted.score >= WEIGHTED_THRESHOLD})
    return {"rating": base, "score": score, "states": states}


def rating_panel(review, probability, has_evidence, model):
    demo_score, _ = model.explain_terms(DEMO_TEXT)
    current = rating_case(review.text, review.rating, probability if has_evidence else None)
    current["name"] = f"Test review #{review.review_id:05d}" if review.review_id is not None else "Your submitted review"
    demo = rating_case(DEMO_TEXT, 4, demo_score)
    demo["name"] = DEMO_TEXT
    mount("rating", {"current": current, "demo": demo, "votesCut": RULE_THRESHOLD, "weightCut": WEIGHTED_THRESHOLD})


def term_panel(evidence, intercept):
    positive = [x for x in evidence if x.contribution > 0][:3]
    negative = [x for x in reversed(evidence) if x.contribution < 0][:3]
    ordered = sorted(positive + negative, key=lambda x: (-abs(x.contribution), x.term))
    if ordered:
        log_odds = intercept + sum(x.contribution for x in evidence)
        mount("terms", {"score": float(expit(log_odds)), "cutoff": MODEL_THRESHOLD,
                        "terms": [{"term": x.term, "weight": x.tfidf, "coefficient": x.coefficient,
                                   "effect": x.contribution, "without": float(expit(log_odds - x.contribution))}
                                  for x in ordered]})


def data_flow(report):
    audit = report["audit"]
    rows = [
        ("Source", audit["source_labels"], "All ten product categories before any cleaning."),
        ("Cleaned", audit["usable_labels"],
         f"Removed {audit['empty_after_cleaning']} empty records, {audit['duplicate_rows']} exact repeats "
         f"and {audit['near_duplicate_rows']} near duplicates."),
        ("Training", report["train_labels"], "The model learned its vocabulary and coefficients from this partition."),
        ("Test", report["test_labels"], "These separate reviews were used to measure all three methods."),
    ]
    mount("flow", {"steps": [{"name": name, "original": counts["OR"], "generated": counts["CG"], "note": note}
                             for name, counts, note in rows]})
