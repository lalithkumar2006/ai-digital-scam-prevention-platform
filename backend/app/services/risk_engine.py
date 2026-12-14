import re
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

import cv2
import numpy as np
import phonenumbers
from phonenumbers import geocoder, carrier, NumberParseException

from ml_models.features import extract_url_features, RISKY_TLDS, URL_SHORTENERS

URL_REGEX = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)

SAFETY_DISCLAIMER_SAFE = (
    "Classification is 'Safe' based on current ML analysis and available threat feeds; "
    "however, absence of detection never guarantees safety. Always verify unexpected links, "
    "payment requests, or urgent messages independently."
)
SAFETY_DISCLAIMER_ELEVATED = (
    "Potentially deceptive or malicious indicators were identified. Do not enter credentials, "
    "authorize payments, or download attachments before independent verification."
)


def extract_urls_from_text(text: str) -> List[str]:
    return URL_REGEX.findall(text or "")


def decode_qr_image_bytes(image_bytes: bytes) -> Optional[str]:
    np_arr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
    if img is None:
        return None
    detector = cv2.QRCodeDetector()
    data, _, _ = detector.detectAndDecode(img)
    if data:
        return data.strip()
    return None


def analyze_url_heuristics(url: str) -> Tuple[float, List[str], List[Dict[str, Any]]]:
    feats = extract_url_features(url)
    indicators: List[str] = []
    factors: List[Dict[str, Any]] = []
    score_boost = 0.0

    if feats["has_ip_host"] > 0:
        indicators.append("Raw IP address used as hostname instead of a verified domain")
        score_boost += 24
    if feats["has_punycode"] > 0:
        indicators.append("Internationalized punycode (xn--) domain detected (homograph risk)")
        score_boost += 22
    if feats["risky_tld"] > 0:
        indicators.append("Domain uses a high-abuse top-level domain")
        score_boost += 15
    if feats["is_shortener"] > 0:
        indicators.append("URL shortener obscures the true final destination")
        score_boost += 12
    if feats["is_https"] == 0:
        indicators.append("Insecure HTTP scheme without TLS encryption")
        score_boost += 10
    if feats["suspicious_token_count"] >= 2:
        indicators.append(f"Multiple credential/urgency lure tokens detected ({int(feats['suspicious_token_count'])})")
        score_boost += 18
    if feats["host_entropy"] >= 3.7:
        indicators.append(f"High domain lexical entropy ({feats['host_entropy']:.2f}) suggesting algorithmic domain")
        score_boost += 10
    if feats["num_at"] > 0:
        indicators.append("Contains '@' authority-confusion symbol in URL")
        score_boost += 20

    if score_boost > 0:
        factors.append(
            {
                "feature": "url_lexical_heuristics",
                "impact": round(min(0.95, score_boost / 100.0), 3),
                "direction": "risk_increasing",
                "method": "HEURISTIC",
                "description": "; ".join(indicators[:3]),
            }
        )
    return min(45.0, score_boost), indicators, factors


def analyze_phone_number(phone_number: str, country_code: Optional[str], context: str) -> Dict[str, Any]:
    indicators: List[str] = []
    factors: List[Dict[str, Any]] = []
    risk = 12.0

    raw = phone_number.strip()
    region = country_code.strip().upper() if country_code and not country_code.startswith("+") else None
    candidate = raw if raw.startswith("+") else (f"{country_code}{raw}" if country_code and country_code.startswith("+") else raw)

    try:
        parsed = phonenumbers.parse(candidate, region)
        valid = phonenumbers.is_valid_number(parsed)
        possible = phonenumbers.is_possible_number(parsed)
        number_type = phonenumbers.number_type(parsed)
        desc = geocoder.description_for_number(parsed, "en") or "Unknown region"
        carr = carrier.name_for_number(parsed, "en") or "Unknown carrier"

        if not valid:
            indicators.append("Phone number fails official E.164 numbering plan validation")
            risk += 28
        if number_type in (phonenumbers.PhoneNumberType.VOIP, phonenumbers.PhoneNumberType.PREMIUM_RATE):
            indicators.append("Number classified as VoIP or Premium Rate (frequently abused in vishing scams)")
            risk += 26
        factors.append(
            {
                "feature": "e164_number_validation",
                "impact": round(risk / 100.0, 3),
                "direction": "risk_increasing" if not valid else "risk_decreasing",
                "method": "HEURISTIC",
                "description": f"Region: {desc}, Carrier: {carr}, Valid E.164: {valid}, Possible: {possible}",
            }
        )
    except NumberParseException:
        indicators.append("Malformed phone number format that cannot be parsed as E.164")
        risk += 30

    lowered_ctx = (context or "").lower()
    vishing_terms = ("otp", "kyc", "customs", "arrest", "gift card", "upi", "anydesk", "teamviewer", "urgent", "tax")
    matched_terms = [t for t in vishing_terms if t in lowered_ctx]
    if matched_terms:
        indicators.append(f"High-risk vishing context keywords: {', '.join(matched_terms)}")
        risk += min(40.0, 12.0 * len(matched_terms))
        factors.append(
            {
                "feature": "vishing_context_signals",
                "impact": round(min(0.6, 0.14 * len(matched_terms)), 3),
                "direction": "risk_increasing",
                "method": "HEURISTIC",
                "description": f"Context matched social engineering phrases: {', '.join(matched_terms)}",
            }
        )

    return {
        "base_risk": min(95.0, risk),
        "indicators": indicators,
        "factors": factors,
        "threat_category": "Vishing / Phone Fraud" if risk >= 35 else "Telephone Number Check",
    }


def analyze_shopping_scam(
    store_name: str,
    store_url: Optional[str],
    description: str,
    listed_price: Optional[str],
    payment_methods: Optional[str],
) -> Dict[str, Any]:
    indicators: List[str] = []
    factors: List[Dict[str, Any]] = []
    risk = 10.0

    combined = f"{store_name} {description} {listed_price or ''} {payment_methods or ''}".lower()
    if any(p in combined for p in ("crypto only", "usdt", "bitcoin only", "wire transfer", "zelle only", "gift card")):
        indicators.append("Demands non-reversible payment methods (crypto/wire/gift card) without buyer protection")
        risk += 32
    if any(p in combined for p in ("90% off", "95% off", "80% off", "clearance flash", "ends in 5 min")):
        indicators.append("Extreme discount urgency pattern typical of counterfeit or non-delivery storefronts")
        risk += 24
    if store_url:
        url_boost, url_inds, url_facs = analyze_url_heuristics(store_url)
        risk += url_boost
        indicators.extend(url_inds)
        factors.extend(url_facs)

    if indicators:
        factors.append(
            {
                "feature": "ecommerce_fraud_signals",
                "impact": round(min(0.7, risk / 100.0), 3),
                "direction": "risk_increasing",
                "method": "HEURISTIC",
                "description": "; ".join(indicators[:2]),
            }
        )

    return {
        "base_risk": min(95.0, risk),
        "indicators": indicators,
        "factors": factors,
        "threat_category": "Online Shopping Fraud" if risk >= 35 else "E-Commerce Store Check",
    }


def analyze_domain_context(category: str, payload: Dict[str, Any]) -> Tuple[float, List[str], str]:
    indicators: List[str] = []
    boost = 0.0
    threat_cat = {
        "url": "Phishing / Malicious URL",
        "sms": "SMS Smishing",
        "email": "Email Phishing",
        "job": "Employment Scam",
        "investment": "Investment / Crypto Fraud",
        "qr": "QR Destination Threat",
        "phone": "Vishing / Phone Fraud",
        "shopping": "Online Shopping Fraud",
    }.get(category, "Digital Scam")

    if category == "email":
        sender = (payload.get("sender_email") or "").lower()
        headers = (payload.get("headers") or "").lower()
        domain = sender.split("@")[-1] if "@" in sender else ""
        tld = domain.rsplit(".", 1)[-1] if "." in domain else ""
        if tld in RISKY_TLDS:
            indicators.append(f"Sender uses high-risk TLD '.{tld}'")
            boost += 18
        if "spf=fail" in headers or "dkim=fail" in headers or "dmarc=fail" in headers:
            indicators.append("Email authentication header failure (SPF/DKIM/DMARC)")
            boost += 28
        if any(char.isdigit() for char in domain):
            indicators.append("Lookalike digits present in sender domain")
            boost += 12

    elif category == "job":
        recruiter_email = (payload.get("recruiter_email") or "").lower()
        if payload.get("requests_payment"):
            indicators.append("Recruiter requests upfront payment, deposit, or equipment fee")
            boost += 38
        if any(free in recruiter_email for free in ("@gmail.com", "@yahoo.com", "@outlook.com", "@proton.me")):
            indicators.append("Recruiter contacts candidates from a free webmail address")
            boost += 15
        if any(w in (payload.get("description") or "").lower() for w in ("without interview", "telegram", "whatsapp", "usdt")):
            indicators.append("Suspicious instant-hire or messaging-app recruitment workflow")
            boost += 20

    elif category == "investment":
        combined = f"{payload.get('promised_return', '')} {payload.get('pitch_text', '')}".lower()
        if any(w in combined for w in ("guaranteed", "zero risk", "risk-free", "double your", "10x", "daily profit", "weekly profit")):
            indicators.append("Promises guaranteed or risk-free extraordinary financial returns")
            boost += 35
        if any(w in (payload.get("contact_channel") or "").lower() for w in ("telegram", "whatsapp")):
            indicators.append("Solicitation via unverified private messaging group")
            boost += 12

    elif category == "sms":
        msg = (payload.get("message") or "").lower()
        if any(w in msg for w in ("kyc", "suspended", "disconnected", "otp", "customs", "prize", "won")):
            indicators.append("Urgency, suspension, or reward lure detected in SMS text")
            boost += 15
        urls = extract_urls_from_text(payload.get("message") or "")
        for u in urls:
            host = (urlparse(u).hostname or "").lower()
            if host in URL_SHORTENERS:
                indicators.append(f"SMS embeds shortened URL ({host}) concealing destination")
                boost += 16

    elif category == "qr":
        decoded = (payload.get("decoded_payload") or "").lower()
        if decoded.startswith("upi://pay"):
            indicators.append("QR code initiates a UPI payment request rather than opening a website")
            boost += 18
            threat_cat = "UPI / Payment QR Trap"

    return boost, indicators, threat_cat


def fuse_risk_assessment(
    *,
    category: str,
    ml_prob: float,
    ml_confidence: float,
    model_version: str,
    xai_factors: List[Dict[str, Any]],
    heuristic_boost: float,
    heuristic_indicators: List[str],
    intel_findings: List[Dict[str, Any]],
    threat_category: str,
    malicious_threshold: float = 70.0,
    suspicious_threshold: float = 35.0,
) -> Dict[str, Any]:
    """Combine ML probabilities, heuristic signals, and external Threat Intel into final verdict."""
    indicators = list(dict.fromkeys(heuristic_indicators))
    intel_boost = 0.0
    detected_providers: List[str] = []
    unavailable_providers: List[str] = []

    for finding in intel_findings:
        st = finding["status"]
        prov = finding["provider"]
        if st == "DETECTED":
            intel_boost += 40.0
            detected_providers.append(prov)
            indicators.append(f"{prov} flagged indicator: {finding.get('verdict') or 'malicious'}")
        elif st == "SUSPICIOUS":
            intel_boost += 20.0
            indicators.append(f"{prov} reported suspicious activity")
        elif st in ("UNAVAILABLE", "ERROR", "RATE_LIMITED"):
            unavailable_providers.append(prov)

    # Combine weighted ML risk (0-100) + heuristic boost + threat intel hits
    base_ml_score = ml_prob * 75.0 if heuristic_boost > 0 else ml_prob * 88.0
    raw_score = base_ml_score + heuristic_boost + intel_boost
    if detected_providers:
        raw_score = max(raw_score, 82.0)
    risk_score = round(max(0.0, min(100.0, raw_score)), 2)

    if risk_score >= malicious_threshold:
        classification = "Malicious"
    elif risk_score >= suspicious_threshold:
        classification = "Suspicious"
    else:
        classification = "Safe"

    if classification == "Malicious":
        actions = [
            "Do NOT click links, enter passwords, OTPs, or financial details.",
            "Block the sender/domain and report this indicator via Threat Reports.",
            "If you already interacted or entered credentials, change passwords and freeze accounts immediately.",
        ]
    elif classification == "Suspicious":
        actions = [
            "Treat this content with caution and verify via official channels independently.",
            "Inspect full URLs and sender domains carefully before replying or paying.",
            "Avoid downloading attachments or installing remote-access apps.",
        ]
    else:
        actions = [
            "No immediate scam signature matched, but remain vigilant against social engineering.",
            "Confirm requests involving money or credentials using an out-of-band phone call or official app.",
        ]

    if unavailable_providers:
        actions.append(
            f"Note: External provider(s) unavailable during scan ({', '.join(unavailable_providers[:4])}); "
            "unavailable feeds are never treated as clean."
        )

    top_factors_text = ", ".join(f["feature"] for f in xai_factors[:3]) if xai_factors else "domain heuristics"
    explanation = (
        f"Assessed as {classification} (Risk {risk_score:.0f}/100, ML confidence {ml_confidence * 100:.1f}%). "
        f"Key drivers: {top_factors_text}."
    )
    if detected_providers:
        explanation += f" Confirmed threat intelligence match from {', '.join(detected_providers)}."
    elif unavailable_providers:
        explanation += f" {len(unavailable_providers)} external feed(s) were unavailable and excluded from clearance."

    return {
        "classification": classification,
        "risk_score": risk_score,
        "model_confidence": round(ml_confidence, 4),
        "threat_category": threat_category,
        "suspicious_indicators": indicators,
        "explainability_factors": xai_factors,
        "ai_explanation": explanation,
        "recommended_safety_actions": actions,
        "safety_disclaimer": SAFETY_DISCLAIMER_SAFE if classification == "Safe" else SAFETY_DISCLAIMER_ELEVATED,
        "model_version": model_version,
    }
