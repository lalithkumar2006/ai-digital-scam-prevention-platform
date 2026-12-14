import json
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Tuple

import joblib

from app.core.config import ROOT_DIR, get_settings

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ml_models.explainability.explainer import compute_lime_factors, compute_shap_factors


class MLInferenceEngine:
    """Loads trained scikit-learn/XGBoost pipelines and produces calibrated predictions + SHAP/LIME."""

    def __init__(self) -> None:
        self._bundles: Dict[str, Dict[str, Any]] = {}
        self._metrics: List[Dict[str, Any]] = []
        self.reload()

    def reload(self) -> None:
        settings = get_settings()
        artifacts_dir = Path(settings.ML_ARTIFACTS_DIR)
        metrics_file = artifacts_dir / "metrics.json"
        self._bundles.clear()
        self._metrics = []

        if not metrics_file.exists():
            return

        payload = json.loads(metrics_file.read_text(encoding="utf-8"))
        self._metrics = payload.get("evaluations", [])

        for item in self._metrics:
            if item.get("is_active"):
                domain = item["domain"]
                artifact_path = ROOT_DIR / item["artifact_path"]
                if artifact_path.exists():
                    self._bundles[domain] = joblib.load(artifact_path)

    def health_status(self) -> str:
        if len(self._bundles) >= 5:
            return f"ready ({len(self._bundles)}/5 domain models loaded)"
        if len(self._bundles) > 0:
            return f"partial ({len(self._bundles)}/5 domain models loaded)"
        return "untrained (run ml_models/training/train_all.py)"

    def get_loaded_metrics(self) -> List[Dict[str, Any]]:
        return self._metrics

    def set_active_bundle(self, domain: str, artifact_rel_path: str) -> None:
        artifact_path = ROOT_DIR / artifact_rel_path
        if artifact_path.exists():
            self._bundles[domain] = joblib.load(artifact_path)

    def predict(
        self,
        domain: str,
        raw_text: str,
    ) -> Tuple[float, float, str, List[Dict[str, Any]]]:
        """
        Returns (scam_probability_0_to_1, model_confidence, model_version_tag, xai_factors).
        """
        bundle = self._bundles.get(domain)
        if bundle is None:
            return 0.35, 0.5, f"{domain}-heuristic-fallback", []

        vectorizer = bundle["vectorizer"]
        clf = bundle["classifier"]
        vec = vectorizer.transform([raw_text])
        dense = vec.toarray() if hasattr(vec, "toarray") else vec

        if hasattr(clf, "predict_proba"):
            probs = clf.predict_proba(dense)[0]
            scam_prob = float(probs[1])
            confidence = float(max(probs[0], probs[1]))
        else:
            pred = int(clf.predict(dense)[0])
            scam_prob = 0.85 if pred == 1 else 0.15
            confidence = 0.75

        shap_factors = compute_shap_factors(bundle, raw_text, top_k=5)
        lime_factors = compute_lime_factors(bundle, raw_text, top_k=3)
        combined_xai = shap_factors + lime_factors

        version_tag = f"{domain}-{bundle['model_name'].lower()}-{bundle['version_tag']}"
        return scam_prob, confidence, version_tag, combined_xai


ml_engine = MLInferenceEngine()
