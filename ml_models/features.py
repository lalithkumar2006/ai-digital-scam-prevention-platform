import math
import re
from typing import Dict, Iterable, List
from urllib.parse import urlparse

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin

SUSPICIOUS_URL_TOKENS = (
    "login",
    "verify",
    "update",
    "secure",
    "account",
    "banking",
    "confirm",
    "wallet",
    "signin",
    "password",
    "kyc",
    "bonus",
    "claim",
    "paypal",
    "amazon",
    "apple",
    "microsoft",
    "refund",
    "urgent",
    "suspend",
)

RISKY_TLDS = {
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "club", "work", "click", "loan", "win", "zip", "shop"
}

URL_SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly", "rb.gy", "cutt.ly"
}

URL_NUMERIC_FEATURES: List[str] = [
    "url_length",
    "host_length",
    "path_length",
    "num_dots",
    "num_hyphens",
    "num_at",
    "num_question",
    "num_ampersand",
    "num_equals",
    "num_slashes",
    "digit_ratio",
    "has_ip_host",
    "is_https",
    "has_punycode",
    "is_shortener",
    "risky_tld",
    "suspicious_token_count",
    "host_entropy",
]


def shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    freq = {ch: text.count(ch) for ch in set(text)}
    length = len(text)
    return -sum((count / length) * math.log2(count / length) for count in freq.values())


def extract_url_features(url: str) -> Dict[str, float]:
    raw = url.strip()
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://", raw):
        raw = "http://" + raw
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower()
    path = parsed.path or ""
    lowered = raw.lower()

    digits = sum(c.isdigit() for c in raw)
    is_ip = 1.0 if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", host) else 0.0
    tld = host.rsplit(".", 1)[-1] if "." in host else ""

    return {
        "url_length": float(len(raw)),
        "host_length": float(len(host)),
        "path_length": float(len(path)),
        "num_dots": float(host.count(".")),
        "num_hyphens": float(raw.count("-")),
        "num_at": float(raw.count("@")),
        "num_question": float(raw.count("?")),
        "num_ampersand": float(raw.count("&")),
        "num_equals": float(raw.count("=")),
        "num_slashes": float(raw.count("/")),
        "digit_ratio": float(digits / max(1, len(raw))),
        "has_ip_host": is_ip,
        "is_https": 1.0 if parsed.scheme == "https" else 0.0,
        "has_punycode": 1.0 if "xn--" in host else 0.0,
        "is_shortener": 1.0 if host in URL_SHORTENERS else 0.0,
        "risky_tld": 1.0 if tld in RISKY_TLDS else 0.0,
        "suspicious_token_count": float(sum(1 for tok in SUSPICIOUS_URL_TOKENS if tok in lowered)),
        "host_entropy": float(round(shannon_entropy(host), 4)),
    }


def url_feature_vector(url: str) -> List[float]:
    feats = extract_url_features(url)
    return [feats[name] for name in URL_NUMERIC_FEATURES]


def mask_sensitive_text(text: str) -> str:
    """Mask OTPs, long numeric identifiers (cards/accounts), and API keys before storage."""
    masked = re.sub(r"\b\d{12,19}\b", "[MASKED_ACCOUNT]", text)
    masked = re.sub(r"\b(?:\d{4}[-\s]?){3}\d{4}\b", "[MASKED_CARD]", masked)
    masked = re.sub(r"(?i)(otp|pin|code)\s*[:\-]?\s*\d{4,8}", r"\1:[MASKED]", masked)
    masked = re.sub(r"(?i)(api[_-]?key|token|secret)\s*[=:]\s*[A-Za-z0-9._\-]{8,}", r"\1=[MASKED]", masked)
    return masked


class UrlLexicalExtractor(BaseEstimator, TransformerMixin):
    """Scikit-learn compatible transformer extracting 18 numerical URL risk features."""

    def fit(self, X: Iterable[str], y=None):
        return self

    def transform(self, X: Iterable[str]) -> np.ndarray:
        return np.array([url_feature_vector(str(item)) for item in X], dtype=float)

    def get_feature_names_out(self, input_features=None) -> np.ndarray:
        return np.array(URL_NUMERIC_FEATURES, dtype=object)

