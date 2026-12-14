import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import ModelEvaluation, ModelVersion
from app.services.audit_service import enqueue_outbox_event


def sync_trained_models_to_db(db: Session) -> int:
    """Sync real computed ML metrics from ml_models/artifacts/metrics.json into PostgreSQL."""
    settings = get_settings()
    metrics_path = Path(settings.ML_ARTIFACTS_DIR) / "metrics.json"
    if not metrics_path.exists():
        return 0

    payload = json.loads(metrics_path.read_text(encoding="utf-8"))
    evaluations = payload.get("evaluations", [])
    synced = 0

    for item in evaluations:
        mv = (
            db.query(ModelVersion)
            .filter(
                ModelVersion.domain == item["domain"],
                ModelVersion.model_name == item["model_name"],
                ModelVersion.version_tag == item["version_tag"],
            )
            .first()
        )
        if not mv:
            mv = ModelVersion(
                domain=item["domain"],
                model_name=item["model_name"],
                version_tag=item["version_tag"],
                artifact_path=item["artifact_path"],
                is_active=bool(item.get("is_active", False)),
                feature_schema={"dataset": item["dataset_name"]},
            )
            db.add(mv)
            db.flush()

        existing_eval = (
            db.query(ModelEvaluation)
            .filter(ModelEvaluation.model_version_id == mv.id)
            .first()
        )
        if not existing_eval:
            ev = ModelEvaluation(
                model_version_id=mv.id,
                dataset_name=item["dataset_name"],
                sample_count=int(item["sample_count"]),
                accuracy=float(item["accuracy"]),
                precision_score=float(item["precision_score"]),
                recall_score=float(item["recall_score"]),
                f1_score=float(item["f1_score"]),
                roc_auc=float(item["roc_auc"]),
                pr_auc=float(item["pr_auc"]),
                confusion_matrix=item["confusion_matrix"],
            )
            db.add(ev)
            db.flush()
            enqueue_outbox_event(
                db,
                worksheet="Model Evaluations",
                record_id=str(ev.id),
                operation="UPSERT",
                row_payload={
                    "Evaluation ID": str(ev.id),
                    "Model Name": f"{mv.domain}:{mv.model_name}",
                    "Model Version": mv.version_tag,
                    "Accuracy": round(ev.accuracy, 4),
                    "Precision": round(ev.precision_score, 4),
                    "Recall": round(ev.recall_score, 4),
                    "F1 Score": round(ev.f1_score, 4),
                    "ROC-AUC": round(ev.roc_auc, 4),
                    "Evaluation Date": ev.evaluated_at.isoformat(),
                },
            )
            synced += 1

    db.commit()
    return synced
