# Amazon review screening

An individual e-commerce term project by **İsmail Karadayı**. The prototype compares TF-IDF logistic regression with two transparent rule sets on English product reviews. Each prediction can be traced to the words, bigrams and rules that affected it.

**Progress meeting, 3 December 2026** · [One-page brief (PDF)](output/pdf/progress-brief.pdf) · [Türkçe demo akışı ve bireysel plan](docs/meeting-tr.md) · [Research evidence and six course lenses](docs/research-notes.md)

## Run the demo

On Windows with Python 3.13, double-click **start-demo.cmd**. On the first run it creates a local environment and installs dependencies. It opens the app in the default browser. The trained model, test reviews and results are included, so the installed demo works offline. Stop the server with Ctrl+C.

For manual setup in PowerShell, run the following from the repository root.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open [the local app](http://127.0.0.1:8501). On macOS or Linux, create the environment with `python3.13 -m venv .venv` and use `.venv/bin/python` for the remaining commands.

| View | What to try |
| --- | --- |
| Inspect | Open the default example **#00026**. Compare the model's score, the rule votes and the source label. Select **Model false positive** and **#00186** to see both methods flag an original review. **Write a review** accepts your own English input. |
| Benchmark | Compare all three methods on the same records. Select a category to view its scores and confusion matrices. The JSON download includes all ten categories. |
| Data & method | Check the source labels, attrition, split, training inputs and attribution. |

## Research question

How well can an explainable text classifier distinguish generated review text from original Amazon reviews compared with fixed rules? What do its errors imply for customer trust, seller competition and platform governance? The experiment addresses the comparison. The course analysis connects the errors to those marketplace questions.

## Data and evaluation

Salminen, Kandpal, Kamel, Jung and Jansen released **40,432** reviews in ten product categories, half original Amazon texts (OR), half texts from their GPT-2 generator (CG). OR describes provenance. An original review can contain deceptive claims. CG is the positive class in this experiment. [OSF dataset](https://osf.io/tyue9/) · [Authors’ study](https://doi.org/10.1016/j.jretconser.2021.102771)

The OSF project lists **Creative Commons Attribution 4.0 International**. The [compressed source CSV](artifacts/salminen-reviews.csv.gz) reproduces the published bytes when unpacked. The bundled test subset retains the source text and labels, trims surrounding whitespace, renames category display values and adds local record IDs and predictions. IDs are one-based CSV data-record positions. Product ASINs, reviewer IDs and verified-purchase fields are unavailable. The app filters by product category. [Project metadata](https://api.osf.io/v2/nodes/tyue9/) · [OSF license record](https://api.osf.io/v2/licenses/563c1cf88c5e4a3877f9e96a/) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

1. Verify the source CSV against the OSF SHA-256 digest, `ea03422988824bc917b5f7217e3867e27b597c647d5261adfae73cd7a85e1e1a`. Normalize Unicode, decode HTML entities, strip tags, lowercase, tokenize and remove English stopwords. Preserve negations such as *not* and *never*.
2. Remove two records with no content tokens and 66 repeated token sequences. No sequence carried conflicting labels. Split the remaining **40,364** records by label and category, using an 80/20 split and seed 42. Exact normalized token sequences are disjoint across partitions.
3. Fit vocabulary, sublinear term frequencies with IDF, and an L2-regularized logistic regression on **32,291** training records. Use unigrams and bigrams, up to 50,000 features, minimum document frequency 2 and C = 4. Rating and category are excluded from model features.
4. Give one rule vote each for fewer than 12 words, a one- or five-star rating, at least 8% strong evaluative words from a fixed lexicon, and two or more consecutive exclamation or question marks. The rule text and lexicon are in [model.py](reviewlab/model.py). Two votes predict CG. The model uses a fixed 0.50 threshold.
5. Run the six weighted rules from the earlier Gemini-assisted prototype at their original 0.45 threshold. They consider short extreme reviews, promotional phrases, word diversity, repeated word pairs, emphatic typography and repeated sentence openings. The score is capped at one. [Rule weights](reviewlab/weighted_rules.py) · [Comparison of the two prototypes, in Turkish](docs/comparison-tr.md)

### Results on 8,073 held-out reviews

| Method | Precision | Recall | F1 | ROC-AUC |
| --- | ---: | ---: | ---: | ---: |
| TF-IDF + logistic regression | 0.923 | 0.896 | **0.909** | 0.972 |
| Six weighted rules | 0.675 | 0.370 | **0.478** | 0.640 |
| Four fixed rules | 0.183 | 0.018 | **0.032** | 0.477 |
| Always predict CG, class-balance reference | 0.499 | 1.000 | 0.666 | 0.500 |

| Source label | Model → OR | Model → CG | Six rules → OR | Six rules → CG | Four rules → OR | Four rules → CG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| OR (4,044) | 3,744 | 300 | 3,327 | 717 | 3,726 | 318 |
| CG (4,029) | 420 | 3,609 | 2,537 | 1,492 | 3,958 | 71 |

ROC-AUC uses the continuous model score, the weighted rule score or the simple vote count. The four rules caught 71 of 4,029 CG texts. Repetition-aware rules caught 1,492 and also flagged 717 original reviews. The classifier misclassified 300 original reviews. Checking an individual review for fraud would require independent evidence of the reviewer's experience and intent.

For an input with term vector **x**, the model score is **sigmoid(intercept + Σ wⱼxⱼ)**. The inspector displays the exact positive and negative log-odds contributions and the full list under **All term contributions**. One test row had no vocabulary match. The fixed benchmark includes its intercept-only prediction. In interactive use the inspector indicates **No match** and abstains.

## Reproduce the experiment

These commands use the environment created above. Training unpacks the included OSF source, checks its digest and caches it at `data/reviews.csv`. It fits the classifier, scores all three methods and writes the model, holdout and metrics as one ZIP containing ordinary JSON and CSV. Training and comparison both work offline after dependency installation.

```powershell
.\.venv\Scripts\python.exe -m reviewlab.train
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The test suite checks data cleaning, the rule boundaries, all 8,073 saved scores and votes, every category's metrics, the signed explanation arithmetic and the main Streamlit interactions. The experimental artifact contains [the fitted model, scored holdout and benchmark](artifacts/screening.zip).

To repeat the earlier prototype's classifier on the identical split, run `python -m reviewlab.compare_variants` in the environment. [Numerical comparison](results/variant-comparison.json)

## Individual scope and AI assistance

İsmail Karadayı owns Parts A–F in the individual project plan. Codex assisted with implementation, source lookup, experiments, tests and drafting these progress materials. Student review, the final interpretation, an updated disclosure and the signed contribution statement are scheduled for final submission.
