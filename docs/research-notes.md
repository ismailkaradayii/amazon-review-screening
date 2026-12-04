# From original Amazon reviews to GPT-2 imitations

**Working notes for the individual final report · İsmail Karadayı · 4 December 2026**

These notes separate our experiment, the published evidence and the proposed moderation workflow. The ten-study reading matrix is based on publication records and available abstracts or texts. The final submission still needs the student's full-text reading, synthesis and attribution.

## A · Marketplace and research question

A buyer cannot handle an item before ordering. Reviews can reduce that uncertainty, so a seller has an incentive to influence what prospective customers see. He, Hollenbeck and Proserpio [1] observed a market where firms bought reviews. The Salminen dataset [11] answers a different question because its positive labels record a known writing process.

**Empirical question.** On the same held-out English reviews, does TF-IDF logistic regression achieve higher F1 for GPT-2-generated text (CG) than four fixed rules? A six-rule method provides a second comparison. The unit of analysis is one review. **Marketplace question.** What evidence would a moderator need before acting on a flag, given the costs to shoppers and sellers of the two kinds of error? We can discuss these costs using literature and observed errors. Our dataset contains no sales, consumer choices or moderation decisions.

## B · What the literature can establish

Table 1. The ten peer-reviewed studies supporting the A–F analysis. The first five keep the numbering in the submitted proposal. Full journal titles and reference details follow Part F.

| Study | Data or method | Use and limits |
| --- | --- | --- |
| [1] He, Hollenbeck and Proserpio | Identified firms purchasing reviews and followed their Amazon products. | Ratings benefited temporarily around manipulation. This establishes an economic incentive for Part C. The study observes buyers of reviews, a label our corpus lacks. |
| [2] He et al. | Used observed purchases of fake reviews and the network of reviewers shared by Amazon products. | Products that bought reviews tended to cluster. Part F contrasts the evidence required to identify a participating product with the evidence one text supplies. |
| [3] P. Hájek, L. Hikkerova and J.-M. Sahut | Examined aspect-level sentiment, product type and metadata. | Their analysis motivates a category breakdown. A purchase-verification field would support additional comparisons in our data. |
| [4] R. Das et al. | Constructed an explainable index from attributes and semantic topics. | A moderator can ask what contributed to an index. Our linear model makes each matched term’s contribution available for inspection. |
| [5] O. Chernyaeva, O.-K. D. Lee and T. Hong | Compared human and AI review manipulation using information manipulation theory and explainable features. | The mode of manipulation matters when evaluating linguistic clues. Part D places the single GPT-2 generator used here within that wider problem. |
| [6] J. Luo et al. | Combined evidence in a supervised mixed-probability approach. | Text, behavior and relationships can carry different information. Our missing behavior fields constrain the interpretation of F1. |
| [7] S. Ben Jabeur et al. | Mapped the literature bibliometrically and reviewed its research directions. | The variety of methods motivates a comparison with a shared dataset, unit of analysis and target. |
| [8] K. F. Xylogiannopoulos et al. | Examined original product reviews and ChatGPT paraphrases. | A paraphrase can retain a claim while changing its wording. This motivates testing on independently labeled data from newer generators before generalizing. |
| [9] J. M. T. Jayasinghe and S. Dassanayaka | Examined textual similarity, emotions and neural classification in an Amazon setting. | Purchase-verification data and labeling choices affect what reported scores mean. A direct leaderboard comparison would require a common test set and target. |
| [10] J. Hou et al. | Combined review text and images to investigate intentions. | Images supply context absent from our text-only input. We cannot check whether an image is consistent with a reviewer’s story. |

The distinction that matters for the final synthesis is how each paper knows its outcome. An observed purchase of reviews [1–2], a documented generation process [5, 11] and a proxy such as a transaction badge answer different questions. Before comparing findings, record the unit (review, product or buyer), the label source and which outcomes were independently observed.

## C · Six course lenses

Table 2. Marketplace concepts and the evidence available for each.

| Course lens | Application to this project |
| --- | --- |
| Business and revenue model · Ch. 2 | Amazon earns product and service revenue, including third-party seller services and advertising. Temporary rating gains in [1] explain why sellers may buy reviews. A screening error has costs too. Removing review #00186 would suppress an original contribution. [Amazon annual report](https://www.sec.gov/Archives/edgar/data/1018724/000101872426000004/amzn-20251231.htm) |
| Website design, customers and loyalty · Ch. 3 | Star distributions, purchase badges and review highlights give shoppers different signals. An unexplained removal can hide useful detail. Customer retention would require a separate study with behavior over time. [Amazon on review design](https://www.aboutamazon.com/news/retail/amazon-customer-reviews-star-ratings) |
| Market type and supply chain · Ch. 4 | Marketplace sellers may fulfill an order themselves or use Amazon’s fulfillment services. Delivery, use of a product and independence of an endorsement are three separate facts. This corpus records none of the transactions needed to distinguish them. [Fulfillment by Amazon](https://sell.amazon.com/fulfillment-by-amazon) |
| Infrastructure and software · Ch. 5–6 | The prototype stores the original release and derived records separately. Review ID connects a prediction to the source record. Batch training produces a fixed vocabulary, coefficients and a scored test set. The app can score one new text using this bundle. A proposed moderation queue is described below. |
| Security and trust · Ch. 7 | The same reviewers appearing across multiple products can reveal coordination [2]. The corpus has no persistent reviewer or product identifiers. A high text score therefore leaves the coordination question open. |
| Payments and regulation · Ch. 8 | An order can support a verified-purchase badge. A hidden reward for a review is a separate transaction. Inferring that reward would require evidence beyond the review’s style. EU rules address review-verification representations and commissioned fake reviews. [Amazon on review verification](https://trustworthyshopping.aboutamazon.com/how-amazon-maintains-a-trusted-review-experience) · [Directive (EU) 2019/2161, Art. 3](https://eur-lex.europa.eu/eli/dir/2019/2161/oj/eng) |

**How review metadata would be processed at scale.** In the working prototype the compressed CSV is the immutable source, verified by its published hash. Each derived row has a local review ID, category, rating and source label. Training occurs offline. The bundle stores the model weights, test predictions and metrics. Only the rules consume the rating. Filtering by category lets an analyst inspect which groups bear more of the errors. [Data preparation](../reviewlab/data.py) · [Training](../reviewlab/train.py)

**Proposed extension.** A platform could queue new or edited reviews, attach a model version to each score and make retries update the same review-version record. A moderator would receive the text evidence and, only where authorized and necessary, transaction or account context. An outcome and appeal log would allow a team to measure which decisions were overturned and compare error rates across categories and time. The local demo implements scoring and explanations. It has no event service, customer-account store or removal action. The queue is a design proposal and its throughput has not been benchmarked.

## D · Where generative AI enters the shopping experience

**Generating the review.** Chernyaeva, Lee and Hong [5] study both human and AI manipulation. Their distinction explains why a detector trained on one researcher-run GPT-2 generator needs independent testing before it can be used on human-written paid reviews, newer generators or text edited by a shopper. Our experiment measures only the first generation setting.

**Summarizing reviews.** Amazon describes a shopping interface that draws on customer feedback. [Amazon’s shopping feature description](https://www.aboutamazon.com/news/retail/amazon-agentic-ai-gen-ai-shopping) Zhai and Ching [12] examined Amazon summaries and compared products with different evidence of exposure to manipulation. Higher exposure was associated with more positive summaries even after adjustment for observed characteristics. They discuss repeated praise as a possible mechanism. Their study uses exposure proxies and documented cases. Its working-paper status and observational design should accompany any citation.

**Recommending products.** Three studies establish different links. Chiang et al. [13] showed that generated fake reviews can change outcomes of review-based recommenders in offline evaluations. Luo and Chen [14] showed that manipulated source pages could affect products recommended by search-augmented language models in a controlled study. Their unit was a retrieved web page. Neither experiment measured the live Amazon shopping assistant. In a Wharton technical report, Kumar et al. [15] found that displaying a review source could change agents’ product choices in a shopping simulator. That study varied the information agents saw and did not determine whether a customer was paid to write a review.

These studies already examine downstream effects. The contribution here is an offline, explainable **comparison of review-level classifiers**. The missing evidence in *this dataset* is a link from a specific flagged review to a summary, ranking, shopper decision or seller outcome. We make no field-wide novelty claim, queried no live Amazon AI feature, and measured no change to Amazon rankings or summaries.

**Governance context.** The European Commission lists Amazon Store as a very large online platform. The Digital Services Act addresses risk assessment, mitigation and audits in Articles 34, 35 and 37. The US FTC rule covers specific conduct involving fake or false reviews and certain sentiment-conditioned incentives. A text score alone cannot establish those facts for any reviewer. [Commission designation](https://digital-strategy.ec.europa.eu/en/policies/list-designated-vlops-and-vloses) · [Digital Services Act](https://eur-lex.europa.eu/eli/reg/2022/2065/oj/eng) · [FTC guidance](https://www.ftc.gov/business-guidance/resources/consumer-reviews-testimonials-rule-questions-answers)

## E · Dataset, baselines and evaluation

Salminen et al.’s **Fake Reviews Dataset** [11] is an English-language corpus released on the [Open Science Framework](https://osf.io/tyue9/) under [CC BY 4.0](https://api.osf.io/v2/licenses/563c1cf88c5e4a3877f9e96a/). It has 20,216 original Amazon texts (OR) and 20,216 texts generated by the researchers with GPT-2 (CG) across ten categories. A purchased fake would need independent evidence such as a documented purchase of a review. A platform filter would represent the platform’s decision under its own rules. Neither is a label here. OR does not certify the customer’s experience. We sourced the released CSV and did no scraping.

Two records lost all content words after normalization. Before splitting, 66 exact normalized repeats and 125 additional lexically similar records were removed. We linked reviews sharing at least 80% Jaccard similarity on sets of adjacent content-word pairs and kept the earliest record in each connected single-label group. This threshold measures wording overlap and can miss paraphrases. No conflicting-label group occurred. Seed 42 and joint stratification by label and category produced 32,191 training and 8,048 held-out records from 40,239 retained reviews. TF-IDF learned its vocabulary and inverse document frequencies on the training records only. [Source counts and split design](../README.md#research-question-and-data) · [Split integrity test](../tests/test_deduplicate.py)

The primary comparison is F1 for CG at fixed thresholds on exactly those 8,048 records. The four-rule baseline gives one vote for each of fewer than 12 words, 1 or 5 stars, at least 8% evaluative tokens from the fixed lexicon, and any run of two or more exclamation or question marks. Two votes predict CG. The learned model uses a threshold of 0.50. The additional weighted baseline uses six signals and a threshold of 0.45. The [full definitions and weights](../README.md#rule-baselines) make each score reproducible.

Table 3. Common held-out results. TP means CG predicted CG, FP means OR predicted CG, FN means CG predicted OR, and TN means OR predicted OR.

| Method | Precision | Recall | F1 for CG | ROC-AUC | TP | FP | FN | TN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TF-IDF + logistic regression | 0.926 | 0.898 | **0.912** | 0.973 | 3,595 | 287 | 409 | 3,757 |
| Six weighted rules | 0.662 | 0.361 | **0.467** | 0.635 | 1,446 | 738 | 2,558 | 3,306 |
| Four fixed rules | 0.176 | 0.017 | **0.031** | 0.473 | 68 | 319 | 3,936 | 3,725 |

The model wins on CG F1. The four-rule method rarely flags a record and misses most generated texts. The weighted method finds more of them but also flags more originals. Always predicting CG gives F1 0.664 at this class balance, which is helpful context for the low baseline scores. [Complete matrices and category scores](../results/benchmark.json)

## F · What can a moderator conclude?

**Adaptation and unit of analysis.** He et al. [2] identified products that bought reviews using evidence about which reviewers appeared across products. A writer can change vocabulary or syntax within one review. Changing the pattern of shared reviewers costs more because it depends on a pool of participating accounts and their activity across products. Our classifier sees one text at a time, picks up associations from one generator and has no access to that network. Excellent review-level F1 cannot validate an accusation about a seller. An investigation of coordination would require product and reviewer identifiers and independently documented incidents. No such experiment was conducted here.

**What a coefficient means.** With other features fixed, a coefficient is the change in the model’s CG log-odds per unit of that TF-IDF feature. In review **#00186** the bigram *great product* has coefficient +3.086 and TF-IDF weight 0.224. Their product is **+0.691 log-odds**. *Matched* contributes **−0.543**. The intercept and all matched terms together give a CG score of **63.3%**. The source label is OR. The coefficient therefore explains a decision even when the decision is wrong. Features overlap and are correlated. A contribution is neither a percentage-point increase in probability nor proof of dishonesty. [Inspect the calculation](../reviewlab/model.py)

**Who bears the error?** An automatic removal policy would have hidden 287 source-original reviews in this test. For **#00055**, one of 409 missed CG reviews, the score is **46.7%** and falls below the fixed threshold. A platform that used this signal alone could suppress ordinary descriptions while missing generated submissions. A review queue with corroborating evidence and an appeal path is a more defensible use to evaluate. The human-review workload, market impact and effects on shoppers remain unmeasured.

**Limits and next research question.** Punctuation at the end of the review differed by source in the held-out sample (1,379/4,004 CG, 34.4%, and 3,621/4,044 OR, 89.5%). The classifier strips punctuation, but related wording may still reflect corpus construction. The verified 80% lexical cutoff does not capture all paraphrases. The stratified random split uses a single seed and does not estimate uncertainty across generators, products or time. Class balance also matters. With fewer generated reviews in practice, a larger share of flags could be false positives. A useful future test would use independently adjudicated examples and a product- or time-separated evaluation if identifiers or timestamps were available.

## References

Full journal titles are used consistently. Each number is attached to its citation, including [4] and [5]. The working paper and technical report are additional trend evidence, outside the ten peer-reviewed studies in Table 1.

| Publication |
| --- |
| [1] S. He, B. Hollenbeck and D. Proserpio, “The market for fake reviews,” *Marketing Science*, vol. 41, no. 5, pp. 896–921, 2022. [DOI](https://doi.org/10.1287/mksc.2022.1353) |
| [2] S. He, B. Hollenbeck, G. Overgoor, D. Proserpio and A. Tosyali, “Detecting fake-review buyers using network structure: Direct evidence from Amazon,” *Proceedings of the National Academy of Sciences of the United States of America*, vol. 119, no. 47, art. e2211932119, 2022. [DOI](https://doi.org/10.1073/pnas.2211932119) |
| [3] P. Hájek, L. Hikkerova and J.-M. Sahut, “Fake review detection in e-Commerce platforms using aspect-based sentiment analysis,” *Journal of Business Research*, vol. 167, art. 114143, 2023. [DOI](https://doi.org/10.1016/j.jbusres.2023.114143) |
| [4] R. Das et al., “Towards the development of an explainable e-commerce fake review index: An attribute analytics approach,” *European Journal of Operational Research*, vol. 317, no. 2, pp. 382–400, 2024. [DOI](https://doi.org/10.1016/j.ejor.2024.03.008) |
| [5] O. Chernyaeva, O.-K. D. Lee and T. Hong, “From fake to AI-generated: Leveraging information manipulation theory and explainable AI for robust detection of manipulated reviews,” *Decision Support Systems*, vol. 197, art. 114522, 2025. [DOI](https://doi.org/10.1016/j.dss.2025.114522) |
| [6] J. Luo, J. Luo, G. Nan and D. Li, “Fake review detection system for online E-commerce platforms: A supervised general mixed probability approach,” *Decision Support Systems*, vol. 175, art. 114045, 2023. [DOI](https://doi.org/10.1016/j.dss.2023.114045) |
| [7] S. Ben Jabeur, H. Ballouk, W. Ben Arfi and J.-M. Sahut, “Artificial intelligence applications in fake review detection: Bibliometric analysis and future avenues for research,” *Journal of Business Research*, vol. 158, art. 113631, 2023. [DOI](https://doi.org/10.1016/j.jbusres.2022.113631) |
| [8] K. F. Xylogiannopoulos, P. Xanthopoulos, P. Karampelas and G. A. Bakamitsos, “ChatGPT paraphrased product reviews can confuse consumers and undermine their trust in genuine reviews. Can you tell the difference?” *Information Processing & Management*, vol. 61, no. 6, art. 103842, 2024. [DOI](https://doi.org/10.1016/j.ipm.2024.103842) |
| [9] J. M. T. Jayasinghe and S. Dassanayaka, “Detecting deception: employing deep neural networks for fraudulent review detection on Amazon,” *Neural Computing and Applications*, vol. 37, no. 26, pp. 21715–21742, 2025. [DOI](https://doi.org/10.1007/s00521-025-11485-y) |
| [10] J. Hou, Z. Tan, S. Zhang, Q. Hu and P. Wang, “Detecting fake review intentions in the review context: A multimodal deep learning approach,” *Electronic Commerce Research and Applications*, vol. 70, art. 101485, 2025. [DOI](https://doi.org/10.1016/j.elerap.2025.101485) |
| [11] J. Salminen, C. Kandpal, A. M. Kamel, S.-g. Jung and B. J. Jansen, “Creating and detecting fake reviews of online products,” *Journal of Retailing and Consumer Services*, vol. 64, art. 102771, 2022. [DOI](https://doi.org/10.1016/j.jretconser.2021.102771) · [2021 data release](https://osf.io/tyue9/) |
| [12] S. Zhai and A. T. Ching, “AI summaries overrepresent fake reviews: Evidence from Amazon,” working paper, 2026. [SSRN](https://doi.org/10.2139/ssrn.7370198) · [Author’s publication status](https://sihanzhai.github.io/) |
| [13] H.-Y. Chiang, Y.-S. Chen, Y.-Z. Song, H.-H. Shuai and J. S. Chang, “Shilling black-box review-based recommender systems through fake review generation,” in *Proceedings of the 29th ACM SIGKDD Conference on Knowledge Discovery and Data Mining*, pp. 286–297, 2023. [DOI](https://doi.org/10.1145/3580305.3599502) |
| [14] M. Luo and L. Chen, “One polluted page is enough: Evaluating web content pollution in LLM recommenders,” in *Findings of the Association for Computational Linguistics: EMNLP 2026*, pp. 38779–38805, 2026. [ACL Anthology](https://aclanthology.org/2026.findings-emnlp.1815/) |
| [15] A. Kumar, L. Meincke, D. Shapiro, L. Mollick, S. Puntoni and E. Mollick, “Agentic shopping is complicated and contingent,” Wharton Generative AI Labs, technical report, 2026. [Wharton report](https://gail.wharton.upenn.edu/research-and-insights/technical-report-agentic-shopping/) |
