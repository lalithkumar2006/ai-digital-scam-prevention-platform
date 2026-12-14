# Datasets & Provenance

Datasets used by `ml_models/training/train_all.py` are prepared via `datasets/build_datasets.py`:

- **SMS (`sms_dataset.csv`)**: Attempts to download the public **UCI SMS Spam Collection** (`https://archive.ics.uci.edu/static/public/228/sms+spam+collection.zip`). When offline or unreachable, builds a curated balanced smishing/ham benchmark corpus (`640` rows) in `datasets/processed/sms_dataset.csv`.
- **URL (`url_dataset.csv`)**: Combines live **OpenPhish** community phishing URLs (`https://openphish.com/feed.txt`) when reachable with a balanced benign/phishing benchmark URL corpus (`650+` rows).
- **Email (`email_dataset.csv`)**: Balanced phishing/legitimate email corpus covering urgent credential theft, CEO wire fraud, spoofed domains, and benign organizational correspondence (`600` rows).
- **Job (`job_dataset.csv`)**: Balanced fake job offer (upfront equipment fees, instant-hire Telegram lures, free webmail recruiters) vs authentic recruitment postings (`560` rows).
- **Investment (`investment_dataset.csv`)**: Balanced guaranteed-ROI / crypto arbitrage scam pitches vs regulated financial disclosures (`560` rows).

Exact counts, dataset source names, and hashes for each training run are recorded in `datasets/processed/manifest.json`.
