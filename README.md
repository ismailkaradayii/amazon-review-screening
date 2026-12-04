# Amazon review screening

Can a text classifier distinguish GPT-2-generated product reviews from original Amazon reviews better than four simple rules?

## Research question and data

[Salminen et al.](https://doi.org/10.1016/j.jretconser.2021.102771) released the [Fake Reviews Dataset](https://osf.io/tyue9/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). It contains English reviews from ten product categories. **OR** marks an original Amazon review. **CG** marks a review the researchers generated with GPT-2. Neither label tells us whether a reviewer was paid.

| Reviews | OR | CG | Total |
| --- | ---: | ---: | ---: |
| Source | 20,216 | 20,216 | 40,432 |
| After cleaning | 20,215 | 20,024 | 40,239 |
| Training | 16,171 | 16,020 | 32,191 |
| Test | 4,044 | 4,004 | 8,048 |

Cleaning removed two entries with no usable words, 66 exact duplicates and 125 near duplicates. The 80/20 split was stratified by label and product category (seed 42). Only training reviews were used to fit TF-IDF and logistic regression.

![Data & method with the test set selected. It contains 4,044 original reviews and 4,004 generated reviews.](docs/screenshots/data-split.png)

## Rule baselines

The [four-rule baseline](reviewlab/model.py) predicts CG when at least two conditions hold.

- The review has fewer than 12 words.
- The rating is 1 or 5 stars.
- At least 8% of the words are on a fixed list that includes *perfect* and *terrible*.
- Two or more exclamation or question marks appear in a row.

The model predicts CG at a score of 0.50 or higher. A second [baseline with six weighted rules](reviewlab/weighted_rules.py) also checks for repetition and promotional phrases. Its threshold is 0.45.

In the five-word example below, changing the rating from four to five stars makes both rule methods flag the review. The text model's score stays at 42.9%.

<img src="docs/screenshots/star-rating.png" width="510" alt="At five stars, the four-rule method gives 2 votes and the weighted method scores 0.50. Both predict generated text.">

## Results

| Method | F1 for CG on 8,048 test reviews |
| --- | ---: |
| TF-IDF + logistic regression | **0.912** |
| Six weighted rules | 0.467 |
| Four fixed rules | 0.031 |

The model incorrectly flagged 287 original reviews and missed 409 generated reviews. **Test results** shows the [confusion matrices for all three methods](results/benchmark.json).

![Test results at the published 50% cutoff. The score histogram shows originals above the line and generated reviews below it. The model found 3,595 of the 4,004 generated reviews.](docs/screenshots/test-results.png)

## Run the demo

With Python 3.13 installed, double-click [start-demo.cmd](start-demo.cmd) on Windows or run the following in the project folder.

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open [localhost:8501](http://localhost:8501). The trained model is included. The project uses Streamlit, scikit-learn, pandas, NumPy and SciPy. [Library versions](requirements.txt)

In **Inspect**, select **False alarm** to see how *great product* pushed original review **#00186** above the CG threshold. Select **Write your own** to try another English review.

![The Inspect view shows the original Amazon review about a shower curtain beside the model's incorrect GPT-2 prediction at 63.3%.](docs/screenshots/inspect-false-alarm.png)
