from pathlib import Path
import json

from ml_models.features import extract_url_features, mask_sensitive_text
from ml_models.training.train_all import ARTIFACTS_DIR, train_all


def test_url_feature_extraction_and_masking():
    feats = extract_url_features("http://192.168.10.4/paypal-verify/login?token=abc")
    assert feats["has_ip_host"] == 1.0
    assert feats["is_https"] == 0.0
    assert feats["suspicious_token_count"] >= 2

    masked = mask_sensitive_text("Your OTP: 994123 for card 4111-2222-3333-4444")
    assert "994123" not in masked
    assert "4111" not in masked


def test_ml_training_pipeline_produces_real_metrics_and_artifacts():
    metrics_path = ARTIFACTS_DIR / "metrics.json"
    if not metrics_path.exists():
        train_all()

    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    evaluations = data["evaluations"]
    assert len(evaluations) >= 15  # 5 domains x 3 models

    domains = {e["domain"] for e in evaluations}
    assert domains == {"url", "sms", "email", "job", "investment"}

    for ev in evaluations:
        assert 0.5 <= ev["accuracy"] <= 1.0
        assert 0.5 <= ev["f1_score"] <= 1.0
        assert 0.5 <= ev["roc_auc"] <= 1.0
        assert isinstance(ev["confusion_matrix"], list)
        assert Path(ev["artifact_path"]).exists() or (ARTIFACTS_DIR.parents[1] / ev["artifact_path"]).exists()
