from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
import uuid

from sqlalchemy.orm import Session

from app.core.security import sha256_text
from app.models.entities import ModelVersion, Scan, ScanResult, SystemSetting, User
from app.services.audit_service import create_notification, enqueue_outbox_event, record_audit
from app.services.ml_engine import ml_engine
from app.services.risk_engine import (
    analyze_domain_context,
    analyze_phone_number,
    analyze_shopping_scam,
    analyze_url_heuristics,
    extract_urls_from_text,
    fuse_risk_assessment,
)
from app.services.threat_intel import gather_threat_intelligence
from ml_models.features import mask_sensitive_text


def _get_threshold(db: Session, key: str, default: float) -> float:
    row = db.query(SystemSetting).filter(SystemSetting.setting_key == key).first()
    if row:
        try:
            return float(row.setting_value)
        except ValueError:
            pass
    return default


def execute_scan(
    db: Session,
    *,
    user: User,
    category: str,
    raw_input: str,
    ml_domain: str,
    ml_text: str,
    urls: List[str],
    payload_meta: Dict[str, Any],
    ip_address: Optional[str] = None,
    extra_indicators: Optional[List[str]] = None,
) -> Dict[str, Any]:
    masked = mask_sensitive_text(raw_input)
    preview = masked[:450] + ("..." if len(masked) > 450 else "")

    heuristic_boost, heuristic_indicators, heuristic_factors = analyze_domain_context_and_specials(
        category, urls, payload_meta
    )

    if category in ("phone", "shopping"):
        ml_prob = min(0.95, heuristic_boost / 100.0)
        ml_conf = 0.82 if heuristic_boost >= 35 else 0.72
        model_version_tag = f"{category}-risk-analyzer-v1.0.0"
        xai_factors = heuristic_factors
    else:
        ml_prob, ml_conf, model_version_tag, ml_xai = ml_engine.predict(ml_domain, ml_text)
        xai_factors = ml_xai + heuristic_factors

    intel_findings = gather_threat_intelligence(
        db,
        urls=urls,
        text_context=ml_text,
        extra_indicators=extra_indicators,
    )

    mal_thresh = _get_threshold(db, "risk_threshold_malicious", 70.0)
    susp_thresh = _get_threshold(db, "risk_threshold_suspicious", 35.0)
    _, _, threat_cat = analyze_domain_context(category, payload_meta)

    assessed = fuse_risk_assessment(
        category=category,
        ml_prob=ml_prob,
        ml_confidence=ml_conf,
        model_version=model_version_tag,
        xai_factors=xai_factors,
        heuristic_boost=heuristic_boost,
        heuristic_indicators=heuristic_indicators,
        intel_findings=intel_findings,
        threat_category=threat_cat,
        malicious_threshold=mal_thresh,
        suspicious_threshold=susp_thresh,
    )

    active_model = (
        db.query(ModelVersion)
        .filter(ModelVersion.domain == ml_domain, ModelVersion.is_active.is_(True))
        .first()
    )

    scan = Scan(
        user_id=user.id,
        scan_type=category,
        raw_content_hash=sha256_text(raw_input),
        masked_input=preview,
        raw_input_preview=preview,
        status="completed",
        risk_score=assessed["risk_score"],
        classification=assessed["classification"],
    )
    db.add(scan)
    db.flush()

    serializable_intel = [
        {
            **f,
            "checked_at": f["checked_at"].isoformat()
            if isinstance(f["checked_at"], datetime)
            else f["checked_at"],
        }
        for f in intel_findings
    ]

    scan_result = ScanResult(
        scan_id=scan.id,
        model_version_id=active_model.id if active_model else None,
        prediction=assessed["classification"],
        confidence_score=assessed["model_confidence"],
        threat_category=assessed["threat_category"],
        suspicious_indicators=assessed["suspicious_indicators"],
        external_intel_findings=serializable_intel,
        explainability_data=assessed["explainability_factors"],
        ai_explanation=assessed["ai_explanation"],
        recommended_actions=assessed["recommended_safety_actions"],
        model_version_tag=assessed["model_version"],
    )
    db.add(scan_result)
    db.flush()

    # Queue transactional outbox updates for Excel Sheet 2 (Scan History) and Sheet 3 (Scan Results)
    enqueue_outbox_event(
        db,
        worksheet="Scan History",
        record_id=str(scan.id),
        operation="UPSERT",
        row_payload={
            "Scan ID": str(scan.id),
            "User ID": str(scan.user_id),
            "Scan Type": scan.scan_type,
            "Submitted Input": scan.masked_input,
            "Scan Date": scan.created_at.isoformat(),
            "Status": scan.status,
            "Risk Score": scan.risk_score,
            "Classification": scan.classification,
        },
        source_version=scan.row_version,
    )
    enqueue_outbox_event(
        db,
        worksheet="Scan Results",
        record_id=str(scan_result.id),
        operation="UPSERT",
        row_payload={
            "Result ID": str(scan_result.id),
            "Scan ID": str(scan.id),
            "Prediction": scan_result.prediction,
            "Confidence Score": round(scan_result.confidence_score, 4),
            "Threat Category": scan_result.threat_category,
            "Suspicious Indicators": "; ".join(scan_result.suspicious_indicators[:6]),
            "AI Explanation": scan_result.ai_explanation,
            "Model Version": scan_result.model_version_tag,
            "Analysis Date": scan_result.analyzed_at.isoformat(),
        },
        source_version=1,
    )

    if assessed["classification"] in ("Malicious", "Suspicious"):
        create_notification(
            db,
            user_id=user.id,
            notification_type="SECURITY_ALERT",
            title=f"{assessed['classification']} {category.upper()} detected",
            message=(
                f"Scan {str(scan.id)[:8]} flagged '{preview[:80]}' as {assessed['classification']} "
                f"(Risk {assessed['risk_score']}/100)."
            ),
            metadata={"scan_id": str(scan.id), "classification": assessed["classification"]},
        )

    record_audit(
        db,
        user_id=user.id,
        action=f"SCAN_{category.upper()}",
        resource="scans",
        resource_id=str(scan.id),
        action_status="SUCCESS",
        ip_address=ip_address,
        details={"classification": assessed["classification"], "risk_score": assessed["risk_score"]},
    )

    db.commit()
    db.refresh(scan)
    db.refresh(scan_result)

    return serialize_scan_report(scan, scan_result)


def analyze_domain_context_and_specials(
    category: str,
    urls: List[str],
    payload_meta: Dict[str, Any],
) -> tuple[float, List[str], List[Dict[str, Any]]]:
    boost, inds, _ = analyze_domain_context(category, payload_meta)
    factors: List[Dict[str, Any]] = []

    if category == "phone":
        phone_res = analyze_phone_number(
            payload_meta.get("phone_number", ""),
            payload_meta.get("country_code"),
            payload_meta.get("context", ""),
        )
        return phone_res["base_risk"], phone_res["indicators"], phone_res["factors"]

    if category == "shopping":
        shop_res = analyze_shopping_scam(
            payload_meta.get("store_name", ""),
            payload_meta.get("store_url"),
            payload_meta.get("product_description", ""),
            payload_meta.get("listed_price"),
            payload_meta.get("payment_methods"),
        )
        return shop_res["base_risk"], shop_res["indicators"], shop_res["factors"]

    for u in urls[:2]:
        u_boost, u_inds, u_facs = analyze_url_heuristics(u)
        boost += u_boost
        inds.extend(u_inds)
        factors.extend(u_facs)

    return boost, inds, factors


def serialize_scan_report(scan: Scan, result: Optional[ScanResult]) -> Dict[str, Any]:
    classification = scan.classification if scan.classification in ("Safe", "Suspicious", "Malicious") else "Suspicious"
    disclaimer = (
        "Classification is 'Safe' based on current ML analysis and available threat feeds; "
        "however, absence of detection never guarantees safety. Always verify unexpected links, "
        "payment requests, or urgent messages independently."
        if classification == "Safe"
        else "Potentially deceptive or malicious indicators were identified. Do not enter credentials, "
        "authorize payments, or download attachments before independent verification."
    )
    return {
        "scan_id": str(scan.id),
        "input_category": scan.scan_type,
        "submitted_content": scan.masked_input,
        "classification": classification,
        "risk_score": float(scan.risk_score),
        "model_confidence": float(result.confidence_score) if result else 0.5,
        "threat_category": result.threat_category if result else scan.scan_type,
        "external_intelligence_findings": result.external_intel_findings if result else [],
        "suspicious_indicators": result.suspicious_indicators if result else [],
        "explainability_factors": result.explainability_data if result else [],
        "ai_explanation": result.ai_explanation if result else "Analysis completed.",
        "recommended_safety_actions": result.recommended_actions if result else [],
        "safety_disclaimer": disclaimer,
        "model_version": result.model_version_tag if result else "v1.0.0",
        "scan_timestamp": scan.created_at,
        "status": scan.status,
    }


def extract_all_urls(*texts: str) -> List[str]:
    found: List[str] = []
    for t in texts:
        if t:
            found.extend(extract_urls_from_text(t))
    return list(dict.fromkeys(found))
