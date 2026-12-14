"""
Unified SHAP & LIME Explainability Engine for AegisScam AI.

Produces human-readable feature attributions combining:
  - SHAP (TreeExplainer / LinearExplainer) over vectorized features
  - LIME (LimeTextExplainer) for text-domain token attributions
"""

from typing import Any, Dict, List
import numpy as np

try:
    import shap
except Exception:  # pragma: no cover
    shap = None

try:
    from lime.lime_text import LimeTextExplainer
except Exception:  # pragma: no cover
    LimeTextExplainer = None


def _clean_feature_label(raw_name: str) -> str:
    return raw_name.replace("lexical__", "").replace("char_tfidf__", "pattern:")


def compute_shap_factors(
    bundle: Dict[str, Any],
    raw_input: str,
    top_k: int = 5,
) -> List[Dict[str, Any]]:
    vectorizer = bundle["vectorizer"]
    clf = bundle["classifier"]
    feature_names: List[str] = bundle.get("feature_names") or []
    background = bundle.get("background_matrix")

    vec = vectorizer.transform([raw_input])
    dense = vec.toarray() if hasattr(vec, "toarray") else np.asarray(vec)

    values: np.ndarray | None = None

    if shap is not None:
        try:
            cls_name = clf.__class__.__name__.lower()
            if "forest" in cls_name or "xgb" in cls_name or "gradient" in cls_name:
                explainer = shap.TreeExplainer(clf)
                sv = explainer.shap_values(dense)
                if isinstance(sv, list):
                    values = np.asarray(sv[1][0])
                elif getattr(sv, "ndim", 0) == 3:
                    values = np.asarray(sv[0, :, 1])
                else:
                    values = np.asarray(sv[0])
            elif "logistic" in cls_name and background is not None:
                explainer = shap.LinearExplainer(clf, background)
                sv = explainer.shap_values(dense)
                values = np.asarray(sv[0] if np.ndim(sv) == 2 else sv)
        except Exception:
            values = None

    # Fallback sensitivity via model weights or feature magnitude if SHAP throws on sparse input
    if values is None:
        if hasattr(clf, "coef_"):
            values = dense[0] * clf.coef_[0]
        elif hasattr(clf, "feature_importances_"):
            values = dense[0] * clf.feature_importances_
        else:
            return []

    factors: List[Dict[str, Any]] = []
    idx_sorted = np.argsort(np.abs(values))[::-1]
    for idx in idx_sorted:
        impact = float(values[idx])
        if abs(impact) < 1e-4:
            continue
        fname = _clean_feature_label(feature_names[idx]) if idx < len(feature_names) else f"feature_{idx}"
        # Skip absent TF-IDF tokens for cleaner explanations
        if dense[0][idx] == 0 and abs(impact) < 0.03:
            continue
        direction = "risk_increasing" if impact > 0 else "risk_decreasing"
        factors.append(
            {
                "feature": fname,
                "impact": round(abs(impact), 4),
                "direction": direction,
                "method": "SHAP",
                "description": (
                    f"Feature '{fname}' pushes risk upward (+{impact:.3f})"
                    if impact > 0
                    else f"Feature '{fname}' lowers predicted risk ({impact:.3f})"
                ),
            }
        )
        if len(factors) >= top_k:
            break

    return factors


def compute_lime_factors(
    bundle: Dict[str, Any],
    raw_input: str,
    top_k: int = 3,
) -> List[Dict[str, Any]]:
    if LimeTextExplainer is None or bundle.get("domain") == "url":
        return []

    vectorizer = bundle["vectorizer"]
    clf = bundle["classifier"]

    def predict_fn(texts: List[str]) -> np.ndarray:
        vec = vectorizer.transform(texts)
        dense = vec.toarray() if hasattr(vec, "toarray") else vec
        if hasattr(clf, "predict_proba"):
            return clf.predict_proba(dense)
        preds = clf.predict(dense)
        return np.column_stack([1.0 - preds, preds])

    try:
        explainer = LimeTextExplainer(class_names=["Safe", "Scam"], random_state=42)
        exp = explainer.explain_instance(
            raw_input[:1200],
            predict_fn,
            num_features=top_k,
            num_samples=120,
        )
        factors: List[Dict[str, Any]] = []
        for token, weight in exp.as_list():
            direction = "risk_increasing" if weight > 0 else "risk_decreasing"
            factors.append(
                {
                    "feature": f"token:{token}",
                    "impact": round(abs(float(weight)), 4),
                    "direction": direction,
                    "method": "LIME",
                    "description": (
                        f"Token '{token}' increased scam probability in LIME perturbation"
                        if weight > 0
                        else f"Token '{token}' decreased scam probability in LIME perturbation"
                    ),
                }
            )
        return factors
    except Exception:
        return []
