from datetime import datetime, timezone
import ipaddress
import socket
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse
import base64

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.redis_client import cache_backend
from app.models.entities import ApiIntegrationLog, Threat, ThreatSource


def _log_api_call(
    db: Session,
    provider: str,
    request_type: str,
    http_status: Optional[int],
    response_status: str,
    latency_ms: int,
    error_details: Optional[str] = None,
) -> None:
    db.add(
        ApiIntegrationLog(
            provider=provider,
            request_type=request_type,
            http_status=http_status,
            response_status=response_status,
            latency_ms=latency_ms,
            error_details=error_details,
        )
    )
    src = db.query(ThreatSource).filter(ThreatSource.name == provider).first()
    if src:
        src.availability_status = (
            "AVAILABLE" if response_status in ("SUCCESS", "DETECTED", "CLEAN") else response_status
        )
        src.last_checked_at = datetime.now(timezone.utc)


def _extract_host(target_url: str) -> str:
    candidate = target_url if "://" in target_url else f"http://{target_url}"
    return (urlparse(candidate).hostname or "").lower()


def _resolve_ip(host: str) -> Optional[str]:
    if not host:
        return None
    try:
        ipaddress.ip_address(host)
        return host
    except ValueError:
        pass
    try:
        return socket.gethostbyname(host)
    except Exception:
        return None


def _check_google_safe_browsing(db: Session, url: str) -> Dict[str, Any]:
    provider = "Google Safe Browsing"
    settings = get_settings()
    now = datetime.now(timezone.utc)
    if not settings.GOOGLE_SAFE_BROWSING_API_KEY:
        _log_api_call(db, provider, "threatMatches:find", None, "UNAVAILABLE", 0, "API key not configured")
        return {
            "provider": provider,
            "status": "UNAVAILABLE",
            "verdict": None,
            "confidence": None,
            "details": "GOOGLE_SAFE_BROWSING_API_KEY is not configured; cannot verify via Safe Browsing.",
            "checked_at": now,
        }

    cache_key = f"ti:gsb:{url}"
    cached = cache_backend.get_json(cache_key)
    if cached:
        cached["checked_at"] = datetime.fromisoformat(cached["checked_at"])
        return cached

    if not cache_backend.check_rate_limit("rl:ti:gsb", limit=120, window_seconds=60):
        _log_api_call(db, provider, "threatMatches:find", 429, "RATE_LIMITED", 0, "Local rate limit hit")
        return {
            "provider": provider,
            "status": "RATE_LIMITED",
            "verdict": None,
            "confidence": None,
            "details": "Provider query skipped due to local rate limit.",
            "checked_at": now,
        }

    t0 = time.monotonic()
    try:
        endpoint = f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={settings.GOOGLE_SAFE_BROWSING_API_KEY}"
        payload = {
            "client": {"clientId": "aegisscam-ai", "clientVersion": "1.0.0"},
            "threatInfo": {
                "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"],
                "platformTypes": ["ANY_PLATFORM"],
                "threatEntryTypes": ["URL"],
                "threatEntries": [{"url": url}],
            },
        }
        with httpx.Client(timeout=settings.THREAT_INTEL_TIMEOUT_SECONDS) as client:
            resp = client.post(endpoint, json=payload)
        ms = int((time.monotonic() - t0) * 1000)
        if resp.status_code != 200:
            _log_api_call(db, provider, "threatMatches:find", resp.status_code, "ERROR", ms, resp.text[:300])
            return {
                "provider": provider,
                "status": "ERROR",
                "verdict": None,
                "confidence": None,
                "details": f"Safe Browsing API returned HTTP {resp.status_code}.",
                "checked_at": now,
            }
        data = resp.json()
        matches = data.get("matches", [])
        if matches:
            verdict = matches[0].get("threatType", "SOCIAL_ENGINEERING")
            _log_api_call(db, provider, "threatMatches:find", 200, "DETECTED", ms, None)
            result = {
                "provider": provider,
                "status": "DETECTED",
                "verdict": verdict,
                "confidence": 0.96,
                "details": f"Google Safe Browsing flagged URL as {verdict}.",
                "checked_at": now,
            }
        else:
            _log_api_call(db, provider, "threatMatches:find", 200, "CLEAN", ms, None)
            result = {
                "provider": provider,
                "status": "CLEAN",
                "verdict": "no_matches",
                "confidence": 0.75,
                "details": "No active threat match in Google Safe Browsing.",
                "checked_at": now,
            }
        cache_backend.set_json(
            cache_key,
            {**result, "checked_at": now.isoformat()},
            ttl_seconds=settings.THREAT_INTEL_CACHE_TTL_SECONDS,
        )
        return result
    except Exception as exc:
        ms = int((time.monotonic() - t0) * 1000)
        _log_api_call(db, provider, "threatMatches:find", None, "UNAVAILABLE", ms, str(exc)[:300])
        return {
            "provider": provider,
            "status": "UNAVAILABLE",
            "verdict": None,
            "confidence": None,
            "details": f"Safe Browsing request failed ({exc}). Not treated as safe.",
            "checked_at": now,
        }


def _check_urlhaus(db: Session, url: str) -> Dict[str, Any]:
    provider = "URLhaus"
    settings = get_settings()
    now = datetime.now(timezone.utc)
    if not settings.URLHAUS_AUTH_KEY:
        _log_api_call(db, provider, "v1/url", None, "UNAVAILABLE", 0, "URLHAUS_AUTH_KEY not configured")
        return {
            "provider": provider,
            "status": "UNAVAILABLE",
            "verdict": None,
            "confidence": None,
            "details": "URLHAUS_AUTH_KEY is not configured; live URLhaus query unavailable.",
            "checked_at": now,
        }

    cache_key = f"ti:urlhaus:{url}"
    cached = cache_backend.get_json(cache_key)
    if cached:
        cached["checked_at"] = datetime.fromisoformat(cached["checked_at"])
        return cached

    t0 = time.monotonic()
    try:
        headers = {"Auth-Key": settings.URLHAUS_AUTH_KEY}
        with httpx.Client(timeout=settings.THREAT_INTEL_TIMEOUT_SECONDS) as client:
            resp = client.post("https://urlhaus-api.abuse.ch/v1/url/", data={"url": url}, headers=headers)
        ms = int((time.monotonic() - t0) * 1000)
        if resp.status_code != 200:
            _log_api_call(db, provider, "v1/url", resp.status_code, "ERROR", ms, resp.text[:250])
            return {
                "provider": provider,
                "status": "ERROR",
                "verdict": None,
                "confidence": None,
                "details": f"URLhaus returned HTTP {resp.status_code}.",
                "checked_at": now,
            }
        data = resp.json()
        qstatus = data.get("query_status", "")
        if qstatus == "ok":
            threat_tag = data.get("threat") or "malware_distribution"
            _log_api_call(db, provider, "v1/url", 200, "DETECTED", ms, None)
            res = {
                "provider": provider,
                "status": "DETECTED",
                "verdict": threat_tag,
                "confidence": 0.95,
                "details": f"Listed in abuse.ch URLhaus ({data.get('url_status', 'active')}): {threat_tag}.",
                "checked_at": now,
            }
        else:
            _log_api_call(db, provider, "v1/url", 200, "CLEAN", ms, None)
            res = {
                "provider": provider,
                "status": "CLEAN",
                "verdict": qstatus or "no_results",
                "confidence": 0.7,
                "details": "URL not present in URLhaus malware database.",
                "checked_at": now,
            }
        cache_backend.set_json(cache_key, {**res, "checked_at": now.isoformat()}, settings.THREAT_INTEL_CACHE_TTL_SECONDS)
        return res
    except Exception as exc:
        ms = int((time.monotonic() - t0) * 1000)
        _log_api_call(db, provider, "v1/url", None, "UNAVAILABLE", ms, str(exc)[:250])
        return {
            "provider": provider,
            "status": "UNAVAILABLE",
            "verdict": None,
            "confidence": None,
            "details": f"URLhaus lookup failed ({exc}).",
            "checked_at": now,
        }


def _check_phishtank(db: Session, url: str) -> Dict[str, Any]:
    provider = "PhishTank"
    settings = get_settings()
    now = datetime.now(timezone.utc)
    if not settings.PHISHTANK_APP_KEY:
        _log_api_call(db, provider, "checkurl", None, "UNAVAILABLE", 0, "PHISHTANK_APP_KEY not configured")
        return {
            "provider": provider,
            "status": "UNAVAILABLE",
            "verdict": None,
            "confidence": None,
            "details": "PHISHTANK_APP_KEY is not configured; live PhishTank lookup unavailable.",
            "checked_at": now,
        }

    cache_key = f"ti:phishtank:{url}"
    cached = cache_backend.get_json(cache_key)
    if cached:
        cached["checked_at"] = datetime.fromisoformat(cached["checked_at"])
        return cached

    t0 = time.monotonic()
    try:
        with httpx.Client(timeout=settings.THREAT_INTEL_TIMEOUT_SECONDS) as client:
            resp = client.post(
                "https://checkurl.phishtank.com/checkurl/",
                data={"url": url, "format": "json", "app_key": settings.PHISHTANK_APP_KEY},
                headers={"User-Agent": "phishtank/aegisscam-ai"},
            )
        ms = int((time.monotonic() - t0) * 1000)
        if resp.status_code != 200:
            _log_api_call(db, provider, "checkurl", resp.status_code, "ERROR", ms, resp.text[:250])
            return {
                "provider": provider,
                "status": "ERROR",
                "verdict": None,
                "confidence": None,
                "details": f"PhishTank returned HTTP {resp.status_code}.",
                "checked_at": now,
            }
        results = resp.json().get("results", {})
        in_db = bool(results.get("in_database"))
        valid = bool(results.get("valid"))
        if in_db and valid:
            _log_api_call(db, provider, "checkurl", 200, "DETECTED", ms, None)
            res = {
                "provider": provider,
                "status": "DETECTED",
                "verdict": "verified_phishing",
                "confidence": 0.96,
                "details": f"Verified phishing URL in PhishTank (ID: {results.get('phish_id')}).",
                "checked_at": now,
            }
        else:
            _log_api_call(db, provider, "checkurl", 200, "CLEAN", ms, None)
            res = {
                "provider": provider,
                "status": "CLEAN",
                "verdict": "not_in_database",
                "confidence": 0.65,
                "details": "Not found as active phishing in PhishTank.",
                "checked_at": now,
            }
        cache_backend.set_json(cache_key, {**res, "checked_at": now.isoformat()}, settings.THREAT_INTEL_CACHE_TTL_SECONDS)
        return res
    except Exception as exc:
        ms = int((time.monotonic() - t0) * 1000)
        _log_api_call(db, provider, "checkurl", None, "UNAVAILABLE", ms, str(exc)[:250])
        return {
            "provider": provider,
            "status": "UNAVAILABLE",
            "verdict": None,
            "confidence": None,
            "details": f"PhishTank lookup failed ({exc}).",
            "checked_at": now,
        }


def _check_abuseipdb(db: Session, host: str) -> Dict[str, Any]:
    provider = "AbuseIPDB"
    settings = get_settings()
    now = datetime.now(timezone.utc)
    if not settings.ABUSEIPDB_API_KEY:
        _log_api_call(db, provider, "v2/check", None, "UNAVAILABLE", 0, "ABUSEIPDB_API_KEY not configured")
        return {
            "provider": provider,
            "status": "UNAVAILABLE",
            "verdict": None,
            "confidence": None,
            "details": "ABUSEIPDB_API_KEY is not configured; IP reputation check unavailable.",
            "checked_at": now,
        }

    ip = _resolve_ip(host)
    if not ip:
        return {
            "provider": provider,
            "status": "UNAVAILABLE",
            "verdict": None,
            "confidence": None,
            "details": "Could not resolve target hostname to an IPv4/IPv6 address.",
            "checked_at": now,
        }

    cache_key = f"ti:abuseipdb:{ip}"
    cached = cache_backend.get_json(cache_key)
    if cached:
        cached["checked_at"] = datetime.fromisoformat(cached["checked_at"])
        return cached

    t0 = time.monotonic()
    try:
        with httpx.Client(timeout=settings.THREAT_INTEL_TIMEOUT_SECONDS) as client:
            resp = client.get(
                "https://api.abuseipdb.com/api/v2/check",
                params={"ipAddress": ip, "maxAgeInDays": "90"},
                headers={"Key": settings.ABUSEIPDB_API_KEY, "Accept": "application/json"},
            )
        ms = int((time.monotonic() - t0) * 1000)
        if resp.status_code != 200:
            _log_api_call(db, provider, "v2/check", resp.status_code, "ERROR", ms, resp.text[:250])
            return {
                "provider": provider,
                "status": "ERROR",
                "verdict": None,
                "confidence": None,
                "details": f"AbuseIPDB returned HTTP {resp.status_code}.",
                "checked_at": now,
            }
        data = resp.json().get("data", {})
        score = int(data.get("abuseConfidenceScore", 0))
        if score >= 50:
            status_val = "DETECTED"
            verdict = f"abuse_score_{score}"
        elif score >= 15:
            status_val = "SUSPICIOUS"
            verdict = f"abuse_score_{score}"
        else:
            status_val = "CLEAN"
            verdict = f"abuse_score_{score}"
        _log_api_call(db, provider, "v2/check", 200, status_val, ms, None)
        res = {
            "provider": provider,
            "status": status_val,
            "verdict": verdict,
            "confidence": min(0.95, 0.5 + score / 200.0),
            "details": f"IP {ip} abuse confidence: {score}% ({data.get('totalReports', 0)} reports).",
            "checked_at": now,
        }
        cache_backend.set_json(cache_key, {**res, "checked_at": now.isoformat()}, settings.THREAT_INTEL_CACHE_TTL_SECONDS)
        return res
    except Exception as exc:
        ms = int((time.monotonic() - t0) * 1000)
        _log_api_call(db, provider, "v2/check", None, "UNAVAILABLE", ms, str(exc)[:250])
        return {
            "provider": provider,
            "status": "UNAVAILABLE",
            "verdict": None,
            "confidence": None,
            "details": f"AbuseIPDB check failed ({exc}).",
            "checked_at": now,
        }


def _check_virustotal(db: Session, url: str) -> Dict[str, Any]:
    provider = "VirusTotal"
    settings = get_settings()
    now = datetime.now(timezone.utc)
    if not settings.VIRUSTOTAL_API_KEY:
        _log_api_call(db, provider, "v3/urls", None, "UNAVAILABLE", 0, "VIRUSTOTAL_API_KEY not configured")
        return {
            "provider": provider,
            "status": "UNAVAILABLE",
            "verdict": None,
            "confidence": None,
            "details": "VIRUSTOTAL_API_KEY is not configured; multi-engine URL lookup unavailable.",
            "checked_at": now,
        }

    cache_key = f"ti:vt:{url}"
    cached = cache_backend.get_json(cache_key)
    if cached:
        cached["checked_at"] = datetime.fromisoformat(cached["checked_at"])
        return cached

    if not cache_backend.check_rate_limit("rl:ti:vt", limit=4, window_seconds=60):
        _log_api_call(db, provider, "v3/urls", 429, "RATE_LIMITED", 0, "VirusTotal free-tier 4/min limit reached")
        return {
            "provider": provider,
            "status": "RATE_LIMITED",
            "verdict": None,
            "confidence": None,
            "details": "VirusTotal public API quota (4 requests/min) reached; try again shortly.",
            "checked_at": now,
        }

    t0 = time.monotonic()
    try:
        url_id = base64.urlsafe_b64encode(url.encode("utf-8")).decode("utf-8").rstrip("=")
        with httpx.Client(timeout=settings.THREAT_INTEL_TIMEOUT_SECONDS) as client:
            resp = client.get(
                f"https://www.virustotal.com/api/v3/urls/{url_id}",
                headers={"x-apikey": settings.VIRUSTOTAL_API_KEY},
            )
        ms = int((time.monotonic() - t0) * 1000)
        if resp.status_code == 404:
            _log_api_call(db, provider, "v3/urls", 404, "UNAVAILABLE", ms, "URL not yet indexed in VirusTotal")
            return {
                "provider": provider,
                "status": "UNAVAILABLE",
                "verdict": "not_indexed",
                "confidence": None,
                "details": "URL has no existing VirusTotal report (not assumed safe).",
                "checked_at": now,
            }
        if resp.status_code != 200:
            _log_api_call(db, provider, "v3/urls", resp.status_code, "ERROR", ms, resp.text[:250])
            return {
                "provider": provider,
                "status": "ERROR",
                "verdict": None,
                "confidence": None,
                "details": f"VirusTotal returned HTTP {resp.status_code}.",
                "checked_at": now,
            }
        stats = resp.json().get("data", {}).get("attributes", {}).get("last_analysis_stats", {})
        malicious = int(stats.get("malicious", 0))
        suspicious = int(stats.get("suspicious", 0))
        if malicious >= 2:
            status_val = "DETECTED"
        elif malicious == 1 or suspicious >= 2:
            status_val = "SUSPICIOUS"
        else:
            status_val = "CLEAN"
        _log_api_call(db, provider, "v3/urls", 200, status_val, ms, None)
        res = {
            "provider": provider,
            "status": status_val,
            "verdict": f"malicious:{malicious},suspicious:{suspicious}",
            "confidence": 0.9 if malicious > 0 else 0.75,
            "details": f"VirusTotal engines: {malicious} malicious, {suspicious} suspicious.",
            "checked_at": now,
        }
        cache_backend.set_json(cache_key, {**res, "checked_at": now.isoformat()}, settings.THREAT_INTEL_CACHE_TTL_SECONDS)
        return res
    except Exception as exc:
        ms = int((time.monotonic() - t0) * 1000)
        _log_api_call(db, provider, "v3/urls", None, "UNAVAILABLE", ms, str(exc)[:250])
        return {
            "provider": provider,
            "status": "UNAVAILABLE",
            "verdict": None,
            "confidence": None,
            "details": f"VirusTotal check failed ({exc}).",
            "checked_at": now,
        }


def _check_openphish(db: Session, url: str) -> Dict[str, Any]:
    provider = "OpenPhish"
    settings = get_settings()
    now = datetime.now(timezone.utc)
    feed_cache_key = "ti:openphish:feed"
    feed_urls = cache_backend.get_json(feed_cache_key)

    if feed_urls is None:
        t0 = time.monotonic()
        try:
            with httpx.Client(timeout=settings.THREAT_INTEL_TIMEOUT_SECONDS) as client:
                resp = client.get(settings.OPENPHISH_FEED_URL)
            ms = int((time.monotonic() - t0) * 1000)
            if resp.status_code != 200:
                _log_api_call(db, provider, "feed.txt", resp.status_code, "ERROR", ms, f"HTTP {resp.status_code}")
                return {
                    "provider": provider,
                    "status": "UNAVAILABLE",
                    "verdict": None,
                    "confidence": None,
                    "details": f"OpenPhish feed returned HTTP {resp.status_code}.",
                    "checked_at": now,
                }
            feed_urls = [line.strip().lower() for line in resp.text.splitlines() if line.strip().startswith("http")]
            cache_backend.set_json(feed_cache_key, feed_urls, ttl_seconds=1800)
            _log_api_call(db, provider, "feed.txt", 200, "SUCCESS", ms, None)
        except Exception as exc:
            ms = int((time.monotonic() - t0) * 1000)
            _log_api_call(db, provider, "feed.txt", None, "UNAVAILABLE", ms, str(exc)[:250])
            return {
                "provider": provider,
                "status": "UNAVAILABLE",
                "verdict": None,
                "confidence": None,
                "details": f"OpenPhish feed unreachable ({exc}).",
                "checked_at": now,
            }

    norm = url.strip().lower().rstrip("/")
    host = _extract_host(norm)
    matched = any(u.rstrip("/") == norm or (host and host in u) for u in feed_urls)
    if matched:
        return {
            "provider": provider,
            "status": "DETECTED",
            "verdict": "active_phishing_feed",
            "confidence": 0.94,
            "details": "Matched active phishing entry in OpenPhish community feed.",
            "checked_at": now,
        }
    return {
        "provider": provider,
        "status": "CLEAN",
        "verdict": "not_in_feed",
        "confidence": 0.65,
        "details": f"Not listed in current OpenPhish snapshot ({len(feed_urls)} URLs checked).",
        "checked_at": now,
    }


def _check_cert_in(db: Session, text_or_url: str) -> Dict[str, Any]:
    provider = "CERT-In"
    settings = get_settings()
    now = datetime.now(timezone.utc)
    cache_key = "ti:cert_in:advisories"
    advisories_text = cache_backend.get_str(cache_key)

    if advisories_text is None:
        t0 = time.monotonic()
        try:
            with httpx.Client(timeout=settings.THREAT_INTEL_TIMEOUT_SECONDS, follow_redirects=True) as client:
                resp = client.get(settings.CERT_IN_FEED_URL)
            ms = int((time.monotonic() - t0) * 1000)
            if resp.status_code != 200:
                _log_api_call(db, provider, "advisories", resp.status_code, "UNAVAILABLE", ms, f"HTTP {resp.status_code}")
                return {
                    "provider": provider,
                    "status": "UNAVAILABLE",
                    "verdict": None,
                    "confidence": None,
                    "details": f"CERT-In portal returned HTTP {resp.status_code}.",
                    "checked_at": now,
                }
            advisories_text = resp.text[:50000].lower()
            cache_backend.set_str(cache_key, advisories_text, ttl_seconds=3600)
            _log_api_call(db, provider, "advisories", 200, "SUCCESS", ms, None)
        except Exception as exc:
            ms = int((time.monotonic() - t0) * 1000)
            _log_api_call(db, provider, "advisories", None, "UNAVAILABLE", ms, str(exc)[:250])
            return {
                "provider": provider,
                "status": "UNAVAILABLE",
                "verdict": None,
                "confidence": None,
                "details": f"CERT-In advisory feed unreachable ({exc}).",
                "checked_at": now,
            }

    lowered = text_or_url.lower()
    keywords = [kw for kw in ("kyc", "upi", "phishing", "ransomware", "apk", "banking") if kw in lowered]
    if keywords and any(kw in advisories_text for kw in keywords):
        return {
            "provider": provider,
            "status": "SUSPICIOUS",
            "verdict": "advisory_keyword_overlap",
            "confidence": 0.6,
            "details": f"Corresponds to active CERT-In scam advisory themes ({', '.join(keywords)}).",
            "checked_at": now,
        }
    return {
        "provider": provider,
        "status": "CLEAN",
        "verdict": "no_advisory_hit",
        "confidence": 0.55,
        "details": "No direct indicator overlap in cached CERT-In advisories.",
        "checked_at": now,
    }


def _check_local_db_threats(db: Session, indicator_candidates: List[str]) -> Dict[str, Any]:
    now = datetime.now(timezone.utc)
    cleaned = [c.strip().lower() for c in indicator_candidates if c and len(c.strip()) >= 3]
    if not cleaned:
        return {
            "provider": "PostgreSQL Threat Registry",
            "status": "CLEAN",
            "verdict": "no_local_match",
            "confidence": 0.6,
            "details": "No verified internal IOC match.",
            "checked_at": now,
        }

    matches = (
        db.query(Threat)
        .filter(Threat.verification_status.in_(["verified", "unverified"]))
        .all()
    )
    for thr in matches:
        val = thr.indicator_value.strip().lower()
        if any(val in cand or cand in val for cand in cleaned):
            status_val = "DETECTED" if thr.reputation == "malicious" else "SUSPICIOUS"
            return {
                "provider": "PostgreSQL Threat Registry",
                "status": status_val,
                "verdict": thr.threat_category,
                "confidence": round(min(0.98, thr.severity_score / 100.0), 2),
                "details": f"Matched PostgreSQL IOC ({thr.indicator_type}: {thr.indicator_value}, status={thr.verification_status}).",
                "checked_at": now,
            }

    return {
        "provider": "PostgreSQL Threat Registry",
        "status": "CLEAN",
        "verdict": "no_local_match",
        "confidence": 0.65,
        "details": "No matching IOC found in internal PostgreSQL threat intelligence repository.",
        "checked_at": now,
    }


def gather_threat_intelligence(
    db: Session,
    *,
    urls: List[str],
    text_context: str = "",
    extra_indicators: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """Query local threat database plus external threat intelligence providers."""
    findings: List[Dict[str, Any]] = []
    candidates = list(urls) + (extra_indicators or [])
    for u in urls:
        host = _extract_host(u)
        if host:
            candidates.append(host)

    findings.append(_check_local_db_threats(db, candidates))

    primary_url = urls[0] if urls else ""
    if primary_url:
        host = _extract_host(primary_url)
        findings.append(_check_google_safe_browsing(db, primary_url))
        findings.append(_check_urlhaus(db, primary_url))
        findings.append(_check_phishtank(db, primary_url))
        findings.append(_check_virustotal(db, primary_url))
        findings.append(_check_openphish(db, primary_url))
        findings.append(_check_abuseipdb(db, host))

    findings.append(_check_cert_in(db, f"{primary_url} {text_context}"))
    return findings
