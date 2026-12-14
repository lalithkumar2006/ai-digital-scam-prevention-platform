from typing import Dict, List, Set

WORKBOOK_FILENAME = "Digital_Scam_Prevention_Database.xlsx"

WORKSHEET_SCHEMAS: Dict[str, Dict[str, object]] = {
    "Users": {
        "pk": "User ID",
        "columns": [
            "User ID",
            "Full Name",
            "Email",
            "Role",
            "Account Status",
            "Created Date",
            "Last Updated",
        ],
        "editable": {"Account Status"},
        "validators": {
            "Account Status": {"active", "suspended", "pending", "locked"},
        },
        "allowed_roles": {"admin"},
    },
    "Scan History": {
        "pk": "Scan ID",
        "columns": [
            "Scan ID",
            "User ID",
            "Scan Type",
            "Submitted Input",
            "Scan Date",
            "Status",
            "Risk Score",
            "Classification",
        ],
        "editable": set(),
        "validators": {},
        "allowed_roles": set(),
    },
    "Scan Results": {
        "pk": "Result ID",
        "columns": [
            "Result ID",
            "Scan ID",
            "Prediction",
            "Confidence Score",
            "Threat Category",
            "Suspicious Indicators",
            "AI Explanation",
            "Model Version",
            "Analysis Date",
        ],
        "editable": set(),
        "validators": {},
        "allowed_roles": set(),
    },
    "Threat Intelligence": {
        "pk": "Threat ID",
        "columns": [
            "Threat ID",
            "Indicator Type",
            "Indicator Value",
            "Threat Category",
            "Threat Source",
            "Reputation",
            "Verification Status",
            "First Seen",
            "Last Updated",
        ],
        "editable": {"Threat Category", "Reputation", "Verification Status"},
        "validators": {
            "Reputation": {"clean", "suspicious", "malicious"},
            "Verification Status": {"unverified", "verified", "false_positive", "archived"},
        },
        "allowed_roles": {"admin", "analyst"},
    },
    "Threat Reports": {
        "pk": "Report ID",
        "columns": [
            "Report ID",
            "Submitted By",
            "Threat Type",
            "Description",
            "Evidence Reference",
            "Report Status",
            "Reviewed By",
            "Submission Date",
        ],
        "editable": {"Report Status"},
        "validators": {
            "Report Status": {"pending", "investigating", "verified", "rejected"},
        },
        "allowed_roles": {"admin", "analyst"},
    },
    "Notifications": {
        "pk": "Notification ID",
        "columns": [
            "Notification ID",
            "User ID",
            "Notification Type",
            "Message",
            "Read Status",
            "Created Date",
        ],
        "editable": {"Read Status"},
        "validators": {
            "Read Status": {"Read", "Unread"},
        },
        "allowed_roles": {"admin", "analyst", "user"},
    },
    "Model Evaluations": {
        "pk": "Evaluation ID",
        "columns": [
            "Evaluation ID",
            "Model Name",
            "Model Version",
            "Accuracy",
            "Precision",
            "Recall",
            "F1 Score",
            "ROC-AUC",
            "Evaluation Date",
        ],
        "editable": set(),
        "validators": {},
        "allowed_roles": set(),
    },
    "API Integration Logs": {
        "pk": "Log ID",
        "columns": [
            "Log ID",
            "Provider",
            "Request Type",
            "Response Status",
            "Error Details",
            "Timestamp",
        ],
        "editable": set(),
        "validators": {},
        "allowed_roles": set(),
    },
    "Audit Logs": {
        "pk": "Audit ID",
        "columns": [
            "Audit ID",
            "User ID",
            "Action",
            "Resource",
            "Action Status",
            "Timestamp",
        ],
        "editable": set(),
        "validators": {},
        "allowed_roles": set(),
    },
    "Excel Sync Logs": {
        "pk": "Sync ID",
        "columns": [
            "Sync ID",
            "Direction",
            "Worksheet",
            "Record ID",
            "Sync Status",
            "Sync Timestamp",
            "Error Details",
        ],
        "editable": set(),
        "validators": {},
        "allowed_roles": set(),
    },
    "System Summary": {
        "pk": "Metric",
        "columns": ["Metric", "Value", "Source"],
        "editable": set(),
        "validators": {},
        "allowed_roles": set(),
    },
}

WORKSHEET_ORDER: List[str] = list(WORKSHEET_SCHEMAS.keys())

FORBIDDEN_IMPORT_FIELDS: Set[str] = {
    "password",
    "password_hash",
    "secret",
    "secret_key",
    "token",
    "access_token",
    "refresh_token",
    "artifact_path",
    "raw_content_hash",
}


def get_editable_columns(worksheet: str) -> Set[str]:
    schema = WORKSHEET_SCHEMAS.get(worksheet)
    if not schema:
        return set()
    return set(schema["editable"])  # type: ignore[arg-type]
