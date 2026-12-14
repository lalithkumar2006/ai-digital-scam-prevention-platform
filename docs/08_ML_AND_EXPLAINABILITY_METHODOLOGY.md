# Machine Learning & Explainable AI Methodology

## 1. Multi-Domain Architecture

Rather than using a single generic classifier, AegisScam AI trains and benchmarks **5 specialized domain pipelines**:

1. **Malicious URL Classification (`url`)**:
   - **Feature Engineering**: Hybrid `FeatureUnion` combining:
     - **18 Structural & Lexical Features** (`UrlLexicalExtractor`): URL length, host length, path length, dot/hyphen/`@`/`?`/`&`/`=`/`/` counts, digit ratio, raw IP host flag, HTTPS flag, Punycode (`xn--`) homograph indicator, known shortener flag, high-risk TLD flag, suspicious keyword count, and hostname Shannon entropy.
     - **Character N-Gram TF-IDF**: `TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=350)` to capture deceptive typosquatting substrings (`paypa1`, `m1crosoft`, `kyc`).
2. **SMS Scam Classification (`sms`)**:
   - **Feature Engineering**: Word/bigram TF-IDF (`ngram_range=(1, 2)`, `sublinear_tf=True`) capturing smishing lures (KYC suspension, parcel clearance fees, fake prizes, urgent OTP links).
3. **Email Phishing Detection (`email`)**:
   - **Feature Engineering**: Word/bigram TF-IDF across combined Subject + Sender + Body text, fused with SPF/DKIM/DMARC header checks and lookalike sender domain heuristics.
4. **Fake Job Offer Detection (`job`)**:
   - **Feature Engineering**: Word/bigram TF-IDF fused with advance-fee / security deposit flags, free-webmail recruiter checks, and instant-hire messaging app indicators.
5. **Investment Scam Indicator Analysis (`investment`)**:
   - **Feature Engineering**: Word/bigram TF-IDF fused with guaranteed-ROI / zero-risk claims and unverified Telegram/WhatsApp solicitation indicators.

## 2. Algorithm Benchmarking

For every domain, the training pipeline (`ml_models/training/train_all.py`) splits the labeled corpus into stratified `80% train / 20% held-out test` sets (`random_state=42`) and evaluates three model families:
- **Logistic Regression** (`C=1.5`, `max_iter=1000`)
- **Random Forest** (`n_estimators=160`, `max_depth=18`)
- **XGBoost** (`n_estimators=160`, `max_depth=5`, `learning_rate=0.1`)

The highest-scoring model by composite `0.55 * F1 + 0.45 * ROC-AUC` is automatically marked `is_active = True` in `metrics.json` and PostgreSQL `model_versions`, while administrators can inspect all benchmark metrics and switch active versions from `/admin/models`.

## 3. Explainability (SHAP & LIME)

- **SHAP (`shap.TreeExplainer` / `shap.LinearExplainer`)**: Computes exact or background-sampled feature attribution values over the trained pipeline's feature space, returning the top positive (risk-increasing) and negative (risk-decreasing) contributors.
- **LIME (`LimeTextExplainer`)**: Perturbs natural-language submissions across SMS, Email, Job, and Investment domains to highlight specific high-impact tokens driving the scam probability.
- **Unified Risk Fusion**: Combines ML risk probability, domain heuristics, and external Threat Intelligence verdicts into a calibrated `0–100` risk score (`Safe`, `Suspicious`, `Malicious`) with explicit safety disclaimers.
