"""
Multi-Domain ML Training & Benchmarking Pipeline for AegisScam AI.

Trains and compares Logistic Regression, Random Forest, and XGBoost (with
GradientBoosting fallback if xgboost is unavailable) across 5 domains:
  - url
  - sms
  - email
  - job
  - investment

Computes genuine held-out test metrics (Accuracy, Precision, Recall, F1,
ROC-AUC, PR-AUC, Confusion Matrix) and persists models + metrics.json.
"""

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import FeatureUnion, Pipeline
from sklearn.preprocessing import StandardScaler

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from datasets.build_datasets import build_all_datasets
from ml_models.features import UrlLexicalExtractor

try:
    from xgboost import XGBClassifier

    HAS_XGBOOST = True
except Exception:  # pragma: no cover
    HAS_XGBOOST = False


ARTIFACTS_DIR = ROOT_DIR / "ml_models" / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR = ROOT_DIR / "datasets" / "processed"


def build_feature_extractor(domain: str) -> Any:
    if domain == "url":
        return FeatureUnion(
            [
                (
                    "lexical",
                    Pipeline([("extract", UrlLexicalExtractor()), ("scale", StandardScaler())]),
                ),
                (
                    "char_tfidf",
                    TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=350),
                ),
            ]
        )
    return TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=1500,
        sublinear_tf=True,
        stop_words="english",
    )


def build_classifiers() -> Dict[str, Any]:
    models: Dict[str, Any] = {
        "LogisticRegression": LogisticRegression(max_iter=1000, C=1.5, random_state=42),
        "RandomForest": RandomForestClassifier(
            n_estimators=160, max_depth=18, random_state=42, n_jobs=-1
        ),
    }
    if HAS_XGBOOST:
        models["XGBoost"] = XGBClassifier(
            n_estimators=160,
            max_depth=5,
            learning_rate=0.1,
            eval_metric="logloss",
            random_state=42,
        )
    else:
        models["GradientBoosting"] = GradientBoostingClassifier(
            n_estimators=120, learning_rate=0.1, random_state=42
        )
    return models


def train_domain(domain: str, dataset_path: Path, dataset_source: str) -> List[Dict[str, Any]]:
    df = pd.read_csv(dataset_path)
    X = df["text"].astype(str).tolist()
    y = df["label"].astype(int).to_numpy()

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )

    vectorizer = build_feature_extractor(domain)
    X_train_vec = vectorizer.fit_transform(X_train)
    X_test_vec = vectorizer.transform(X_test)

    # Dense conversion only if needed by tree estimators with small feature counts
    if hasattr(X_train_vec, "toarray"):
        X_train_dense = X_train_vec.toarray()
        X_test_dense = X_test_vec.toarray()
    else:
        X_train_dense = X_train_vec
        X_test_dense = X_test_vec

    classifiers = build_classifiers()
    results: List[Dict[str, Any]] = []
    version_tag = "v1.0.0"

    # Keep small background slice for SHAP Kernel/Tree explainability
    bg_indices = np.linspace(0, len(X_train_dense) - 1, min(40, len(X_train_dense)), dtype=int)
    background_matrix = X_train_dense[bg_indices]

    best_idx = 0
    best_score = -1.0

    for idx, (model_name, clf) in enumerate(classifiers.items()):
        clf.fit(X_train_dense, y_train)
        y_pred = clf.predict(X_test_dense)
        if hasattr(clf, "predict_proba"):
            y_prob = clf.predict_proba(X_test_dense)[:, 1]
        else:
            y_prob = y_pred.astype(float)

        acc = float(accuracy_score(y_test, y_pred))
        prec = float(precision_score(y_test, y_pred, zero_division=0))
        rec = float(recall_score(y_test, y_pred, zero_division=0))
        f1 = float(f1_score(y_test, y_pred, zero_division=0))
        roc = float(roc_auc_score(y_test, y_prob))
        pr = float(average_precision_score(y_test, y_prob))
        cm = confusion_matrix(y_test, y_pred).tolist()

        composite = 0.55 * f1 + 0.45 * roc
        if composite > best_score:
            best_score = composite
            best_idx = idx

        artifact_filename = f"{domain}_{model_name.lower()}_{version_tag}.joblib"
        artifact_path = ARTIFACTS_DIR / artifact_filename

        feature_names = []
        if hasattr(vectorizer, "get_feature_names_out"):
            feature_names = [str(f) for f in vectorizer.get_feature_names_out()]

        bundle = {
            "domain": domain,
            "model_name": model_name,
            "version_tag": version_tag,
            "vectorizer": vectorizer,
            "classifier": clf,
            "feature_names": feature_names,
            "background_matrix": background_matrix,
            "trained_at": datetime.now(timezone.utc).isoformat(),
        }
        joblib.dump(bundle, artifact_path, compress=3)

        results.append(
            {
                "domain": domain,
                "model_name": model_name,
                "version_tag": version_tag,
                "artifact_path": str(artifact_path.relative_to(ROOT_DIR)).replace("\\", "/"),
                "dataset_name": dataset_source,
                "sample_count": len(df),
                "test_sample_count": len(y_test),
                "accuracy": round(acc, 4),
                "precision_score": round(prec, 4),
                "recall_score": round(rec, 4),
                "f1_score": round(f1, 4),
                "roc_auc": round(roc, 4),
                "pr_auc": round(pr, 4),
                "confusion_matrix": cm,
                "is_active": False,
                "evaluated_at": datetime.now(timezone.utc).isoformat(),
            }
        )

    results[best_idx]["is_active"] = True
    return results


def train_all(force_rebuild_datasets: bool = False) -> Dict[str, Any]:
    manifest_file = PROCESSED_DIR / "manifest.json"
    manifest: Dict[str, Any] | None = None
    if manifest_file.exists() and not force_rebuild_datasets:
        candidate = json.loads(manifest_file.read_text(encoding="utf-8"))
        if candidate and all((PROCESSED_DIR / f"{d}_dataset.csv").exists() for d in candidate):
            for domain, info in candidate.items():
                info["path"] = str(PROCESSED_DIR / f"{domain}_dataset.csv")
            manifest = candidate
    if manifest is None:
        manifest = build_all_datasets()
    all_evaluations: List[Dict[str, Any]] = []
    for domain, info in manifest.items():
        domain_results = train_domain(
            domain=domain,
            dataset_path=Path(info["path"]),
            dataset_source=info["source"],
        )
        all_evaluations.extend(domain_results)

    summary = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "xgboost_available": HAS_XGBOOST,
        "evaluations": all_evaluations,
    }
    (ARTIFACTS_DIR / "metrics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    report = train_all()
    print(f"Trained {len(report['evaluations'])} model pipelines across 5 domains.")
    for item in report["evaluations"]:
        active_flag = " [ACTIVE]" if item["is_active"] else ""
        print(
            f"  {item['domain']:10s} | {item['model_name']:18s} | Acc={item['accuracy']:.4f} "
            f"F1={item['f1_score']:.4f} ROC-AUC={item['roc_auc']:.4f}{active_flag}"
        )
