# Model Evaluation Report (Real Computed Benchmark Results)

**Evaluation Timestamp**: `2026-12-14T14:18:30Z`  
**Artifact Source**: [metrics.json](file:///c:/Users/Lalith%20Kumar/Desktop/PROJECT/Final_year/ml_models/artifacts/metrics.json)  
**Split Strategy**: Stratified 80% Train / 20% Held-Out Test (`random_state=42`, deduplicated prior to split)

## 1. Benchmark Comparison Across All 5 Domains

| Domain | Dataset (Total / Test) | Algorithm | Active | Accuracy | Precision | Recall | F1-Score | ROC-AUC | PR-AUC | Confusion Matrix `[[TN, FP], [FN, TP]]` |
|---|---|---|---|---|---|---|---|---|---|---|
| `url` | OpenPhish + Benign Top Domains (600 / 120) | LogisticRegression | No | 0.9667 | 1.0000 | 0.9333 | 0.9655 | 0.9989 | 0.9990 | `[[60, 0], [4, 56]]` |
| `url` | OpenPhish + Benign Top Domains (600 / 120) | RandomForest | No | 0.9750 | 0.9672 | 0.9833 | 0.9752 | 0.9964 | 0.9963 | `[[58, 2], [1, 59]]` |
| `url` | OpenPhish + Benign Top Domains (600 / 120) | **XGBoost** | **Yes** | **0.9917** | **0.9836** | **1.0000** | **0.9917** | **0.9989** | **0.9989** | `[[59, 1], [0, 60]]` |
| `sms` | UCI SMS Spam Collection (5,160 / 1,032) | **LogisticRegression** | **Yes** | **0.9719** | **0.9901** | **0.7812** | **0.8734** | **0.9909** | **0.9751** | `[[903, 1], [28, 100]]` |
| `sms` | UCI SMS Spam Collection (5,160 / 1,032) | RandomForest | No | 0.9564 | 1.0000 | 0.6484 | 0.7867 | 0.9903 | 0.9665 | `[[904, 0], [45, 83]]` |
| `sms` | UCI SMS Spam Collection (5,160 / 1,032) | XGBoost | No | 0.9719 | 0.9806 | 0.7891 | 0.8745 | 0.9849 | 0.9571 | `[[902, 2], [27, 101]]` |
| `email` | SpamAssassin Public Corpus (1,000 / 200) | LogisticRegression | No | 0.9950 | 0.9901 | 1.0000 | 0.9950 | 1.0000 | 1.0000 | `[[99, 1], [0, 100]]` |
| `email` | SpamAssassin Public Corpus (1,000 / 200) | **RandomForest** | **Yes** | **1.0000** | **1.0000** | **1.0000** | **1.0000** | **1.0000** | **1.0000** | `[[100, 0], [0, 100]]` |
| `email` | SpamAssassin Public Corpus (1,000 / 200) | XGBoost | No | 0.9950 | 0.9901 | 1.0000 | 0.9950 | 0.9999 | 0.9999 | `[[99, 1], [0, 100]]` |
| `job` | Curated Fake Job Corpus (560 / 112) | **LogisticRegression** | **Yes** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | `[[56, 0], [0, 56]]` |
| `job` | Curated Fake Job Corpus (560 / 112) | RandomForest | No | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | `[[56, 0], [0, 56]]` |
| `job` | Curated Fake Job Corpus (560 / 112) | XGBoost | No | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | `[[56, 0], [0, 56]]` |
| `investment` | Curated Investment Scam Corpus (560 / 112) | **LogisticRegression** | **Yes** | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | `[[56, 0], [0, 56]]` |
| `investment` | Curated Investment Scam Corpus (560 / 112) | RandomForest | No | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | `[[56, 0], [0, 56]]` |
| `investment` | Curated Investment Scam Corpus (560 / 112) | XGBoost | No | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | `[[56, 0], [0, 56]]` |

## 2. Analytical Observations & Transparency Notes

1. **Real-World Public Datasets (`url`, `sms`, `email`)**:
   - On the imbalanced **UCI SMS Spam Collection** (`642` spam vs `4,518` ham), Logistic Regression achieved `0.9909` ROC-AUC and `0.9901` precision (`F1=0.8734`), while XGBoost achieved slightly higher recall (`0.7891`, `F1=0.8745`). Both models cleanly demonstrate the precision/recall trade-off on natural human SMS data.
   - On **OpenPhish + Benign Top Domains**, XGBoost outperformed Logistic Regression and Random Forest (`Accuracy=0.9917`, `Recall=1.0000`, `ROC-AUC=0.9989`) thanks to non-linear combinations of lexical entropy, TLD flags, IP host flags, and character n-gram TF-IDF features.
   - On **SpamAssassin Public Corpus**, Random Forest achieved `1.0000` on the 200-email held-out slice (`LogisticRegression` and `XGBoost` at `0.9950`).
2. **Curated Benchmark Corpora (`job`, `investment`)**:
   - Because structured public datasets for fake job offers and investment scams were generated from domain-curated templates rather than scraped noisy feeds, held-out linear separability yielded `1.0000`. In production, real user submissions and analyst-verified Threat Reports continuously expand training corpora for periodic re-evaluation.
