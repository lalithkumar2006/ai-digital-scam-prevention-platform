from sqlalchemy.orm import Session

from app.models.entities import Role, SystemSetting, ThreatSource


DEFAULT_ROLES = [
    ("user", "Standard authenticated platform user able to run scam scans and report threats."),
    ("analyst", "Cybersecurity analyst able to verify threats and review community reports."),
    ("admin", "Platform administrator with full governance, model, audit, and Excel sync permissions."),
]

DEFAULT_THREAT_SOURCES = [
    ("Google Safe Browsing", "API", "https://safebrowsing.googleapis.com/v4/threatMatches:find", 300),
    ("URLhaus", "API", "https://urlhaus-api.abuse.ch/v1/url/", 120),
    ("PhishTank", "API", "https://checkurl.phishtank.com/checkurl/", 60),
    ("AbuseIPDB", "API", "https://api.abuseipdb.com/api/v2/check", 60),
    ("VirusTotal", "API", "https://www.virustotal.com/api/v3/urls", 4),
    ("OpenPhish", "FEED", "https://openphish.com/feed.txt", 30),
    ("CERT-In", "ADVISORY", "https://www.cert-in.org.in/", 20),
    ("Community Report", "INTERNAL", "internal://threat-reports", 1000),
]

DEFAULT_SETTINGS = [
    ("risk_threshold_malicious", "70", False, "Minimum risk score (0-100) classified as Malicious"),
    ("risk_threshold_suspicious", "35", False, "Minimum risk score (0-100) classified as Suspicious"),
    ("excel_auto_sync_enabled", "true", False, "Enable automatic PG -> Excel transactional outbox worker"),
    ("excel_reconcile_interval_seconds", "120", False, "Scheduled fallback reconciliation interval in seconds"),
    ("excel_workbook_name", "Digital_Scam_Prevention_Database.xlsx", False, "Managed workbook filename"),
    ("excel_cloud_location", "/AegisScam/Digital_Scam_Prevention_Database.xlsx", False, "OneDrive/SharePoint path"),
    ("excel_delta_token", "", False, "Last Microsoft Graph delta query token for inbound Excel sync"),
]


def seed_reference_data(db: Session) -> None:
    """Idempotently seed canonical roles, threat intelligence providers, and system settings."""
    for name, desc in DEFAULT_ROLES:
        if not db.query(Role).filter(Role.name == name).first():
            db.add(Role(name=name, description=desc))

    for name, ptype, url, rate in DEFAULT_THREAT_SOURCES:
        if not db.query(ThreatSource).filter(ThreatSource.name == name).first():
            db.add(
                ThreatSource(
                    name=name,
                    provider_type=ptype,
                    base_url=url,
                    availability_status="UNCONFIGURED",
                    rate_limit_per_min=rate,
                )
            )

    for key, val, is_secret, desc in DEFAULT_SETTINGS:
        if not db.query(SystemSetting).filter(SystemSetting.setting_key == key).first():
            db.add(
                SystemSetting(
                    setting_key=key,
                    setting_value=val,
                    is_secret=is_secret,
                    description=desc,
                )
            )

    db.commit()
