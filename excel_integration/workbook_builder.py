from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple

import openpyxl
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo
from sqlalchemy.orm import Session

from app.models.entities import (
    ApiIntegrationLog,
    AuditLog,
    ExcelSyncLog,
    ModelEvaluation,
    ModelVersion,
    Notification,
    Scan,
    ScanResult,
    Threat,
    ThreatReport,
    User,
)
from excel_integration.schema_rules import WORKSHEET_ORDER, WORKSHEET_SCHEMAS

HEADER_FILL = PatternFill(start_color="0F1B35", end_color="0F1B35", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
BODY_FONT = Font(name="Calibri", size=10, color="0F172A")

SAFE_FILL = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
SAFE_FONT = Font(name="Calibri", size=10, bold=True, color="166534")
SUSPICIOUS_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
SUSPICIOUS_FONT = Font(name="Calibri", size=10, bold=True, color="92400E")
MALICIOUS_FILL = PatternFill(start_color="FFE4E6", end_color="FFE4E6", fill_type="solid")
MALICIOUS_FONT = Font(name="Calibri", size=10, bold=True, color="9F1239")


def _fmt_dt(dt: datetime | None) -> str:
    if not dt:
        return ""
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def query_all_sheets_from_postgres(db: Session) -> Tuple[Dict[str, List[List[Any]]], Dict[str, Dict[str, Any]]]:
    """Query PostgreSQL to populate all 11 workbook sheets + version baseline metadata."""
    data: Dict[str, List[List[Any]]] = {name: [] for name in WORKSHEET_ORDER}
    meta: Dict[str, Dict[str, Any]] = {}

    users = db.query(User).order_by(User.created_at.desc()).all()
    for u in users:
        roles = ", ".join(ur.role.name for ur in u.user_roles if ur.role) or "user"
        uid = str(u.id)
        data["Users"].append([
            uid, u.full_name, u.email, roles, u.account_status, _fmt_dt(u.created_at), _fmt_dt(u.updated_at)
        ])
        meta[f"Users::{uid}"] = {"version": u.row_version, "Account Status": u.account_status}

    scans = db.query(Scan).order_by(Scan.created_at.desc()).all()
    for s in scans:
        data["Scan History"].append([
            str(s.id),
            str(s.user_id),
            s.scan_type,
            s.masked_input,
            _fmt_dt(s.created_at),
            s.status,
            round(float(s.risk_score), 2),
            s.classification,
        ])

    results = db.query(ScanResult).order_by(ScanResult.analyzed_at.desc()).all()
    for r in results:
        indicators = "; ".join(str(i) for i in (r.suspicious_indicators or [])[:5])
        data["Scan Results"].append([
            str(r.id),
            str(r.scan_id),
            r.prediction,
            round(float(r.confidence_score), 4),
            r.threat_category,
            indicators,
            r.ai_explanation,
            r.model_version_tag,
            _fmt_dt(r.analyzed_at),
        ])

    threats = db.query(Threat).order_by(Threat.last_updated.desc()).all()
    for t in threats:
        tid = str(t.id)
        src_name = t.source.name if t.source else "Internal"
        data["Threat Intelligence"].append([
            tid,
            t.indicator_type,
            t.indicator_value,
            t.threat_category,
            src_name,
            t.reputation,
            t.verification_status,
            _fmt_dt(t.first_seen),
            _fmt_dt(t.last_updated),
        ])
        meta[f"Threat Intelligence::{tid}"] = {
            "version": t.row_version,
            "Threat Category": t.threat_category,
            "Reputation": t.reputation,
            "Verification Status": t.verification_status,
        }

    reports = db.query(ThreatReport).order_by(ThreatReport.created_at.desc()).all()
    for rep in reports:
        rid = str(rep.id)
        data["Threat Reports"].append([
            rid,
            str(rep.submitted_by),
            rep.threat_type,
            rep.description,
            rep.evidence_reference or "",
            rep.report_status,
            str(rep.reviewed_by) if rep.reviewed_by else "",
            _fmt_dt(rep.created_at),
        ])
        meta[f"Threat Reports::{rid}"] = {"version": rep.row_version, "Report Status": rep.report_status}

    notifs = db.query(Notification).order_by(Notification.created_at.desc()).all()
    for n in notifs:
        nid = str(n.id)
        read_str = "Read" if n.is_read else "Unread"
        data["Notifications"].append([
            nid,
            str(n.user_id),
            n.notification_type,
            n.message,
            read_str,
            _fmt_dt(n.created_at),
        ])
        meta[f"Notifications::{nid}"] = {"version": 1, "Read Status": read_str}

    evals = (
        db.query(ModelEvaluation, ModelVersion)
        .join(ModelVersion, ModelEvaluation.model_version_id == ModelVersion.id)
        .order_by(ModelEvaluation.evaluated_at.desc())
        .all()
    )
    for ev, mv in evals:
        data["Model Evaluations"].append([
            str(ev.id),
            f"{mv.domain}:{mv.model_name}",
            mv.version_tag,
            round(float(ev.accuracy), 4),
            round(float(ev.precision_score), 4),
            round(float(ev.recall_score), 4),
            round(float(ev.f1_score), 4),
            round(float(ev.roc_auc), 4),
            _fmt_dt(ev.evaluated_at),
        ])

    api_logs = db.query(ApiIntegrationLog).order_by(ApiIntegrationLog.created_at.desc()).limit(500).all()
    for al in api_logs:
        data["API Integration Logs"].append([
            str(al.id),
            al.provider,
            al.request_type,
            al.response_status,
            al.error_details or "",
            _fmt_dt(al.created_at),
        ])

    audit_logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(500).all()
    for au in audit_logs:
        data["Audit Logs"].append([
            str(au.id),
            str(au.user_id) if au.user_id else "SYSTEM",
            au.action,
            au.resource,
            au.action_status,
            _fmt_dt(au.created_at),
        ])

    sync_logs = db.query(ExcelSyncLog).order_by(ExcelSyncLog.synced_at.desc()).limit(500).all()
    for sl in sync_logs:
        data["Excel Sync Logs"].append([
            str(sl.id),
            sl.direction,
            sl.worksheet,
            sl.record_id,
            sl.sync_status,
            _fmt_dt(sl.synced_at),
            sl.error_details or "",
        ])

    safe_count = sum(1 for s in scans if s.classification == "Safe")
    susp_count = sum(1 for s in scans if s.classification == "Suspicious")
    mal_count = sum(1 for s in scans if s.classification == "Malicious")
    verified_threats = sum(1 for t in threats if t.verification_status == "verified")
    last_sync_dt = sync_logs[0].synced_at if sync_logs else datetime.now(timezone.utc)

    data["System Summary"] = [
        ["Total Registered Users", len(users), "PostgreSQL: users"],
        ["Total Scans", len(scans), "PostgreSQL: scans"],
        ["Safe Scans", safe_count, "PostgreSQL: scans (classification='Safe')"],
        ["Suspicious Scans", susp_count, "PostgreSQL: scans (classification='Suspicious')"],
        ["Malicious Scans", mal_count, "PostgreSQL: scans (classification='Malicious')"],
        ["Total Threat Reports", len(reports), "PostgreSQL: threat_reports"],
        ["Total Verified Threats", verified_threats, "PostgreSQL: threats (verification_status='verified')"],
        ["Last Synchronization Time", _fmt_dt(last_sync_dt), "PostgreSQL: excel_sync_logs"],
    ]

    return data, meta


def _style_worksheet(ws: openpyxl.worksheet.worksheet.Worksheet, sheet_name: str, columns: List[str], row_count: int) -> None:
    ws.freeze_panes = "A2"
    ws.views.sheetView[0].showGridLines = True

    for col_idx, col_name in enumerate(columns, start=1):
        cell = ws.cell(row=1, column=col_idx, value=col_name)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="left", vertical="center")
        ws.row_dimensions[1].height = 24

    for r_idx in range(2, row_count + 2):
        for c_idx in range(1, len(columns) + 1):
            cell = ws.cell(row=r_idx, column=c_idx)
            cell.font = BODY_FONT
            cell.alignment = Alignment(vertical="center", wrap_text=False)

    last_col_letter = get_column_letter(len(columns))
    last_row = max(2, row_count + 1)

    if row_count >= 1:
        table_name = f"Tbl_{sheet_name.replace(' ', '_')}"
        tab = Table(displayName=table_name, ref=f"A1:{last_col_letter}{last_row}")
        style = TableStyleInfo(
            name="TableStyleMedium9",
            showFirstColumn=False,
            showLastColumn=False,
            showRowStripes=True,
            showColumnStripes=False,
        )
        tab.tableStyleInfo = style
        ws.add_table(tab)
    else:
        ws.auto_filter.ref = f"A1:{last_col_letter}1"

    # Risk Score conditional formatting & Classification pills
    if "Risk Score" in columns and row_count >= 1:
        col_let = get_column_letter(columns.index("Risk Score") + 1)
        rng = f"{col_let}2:{col_let}{last_row}"
        ws.conditional_formatting.add(
            rng,
            ColorScaleRule(
                start_type="num", start_value=0, start_color="10B981",
                mid_type="num", mid_value=50, mid_color="F59E0B",
                end_type="num", end_value=100, end_color="F43F5E",
            ),
        )
        for r in range(2, last_row + 1):
            ws[f"{col_let}{r}"].number_format = "0.00"

    for metric_col in ("Accuracy", "Precision", "Recall", "F1 Score", "ROC-AUC", "Confidence Score"):
        if metric_col in columns and row_count >= 1:
            col_let = get_column_letter(columns.index(metric_col) + 1)
            for r in range(2, last_row + 1):
                ws[f"{col_let}{r}"].number_format = "0.0000"

    for status_col in ("Classification", "Prediction", "Reputation"):
        if status_col in columns and row_count >= 1:
            col_let = get_column_letter(columns.index(status_col) + 1)
            rng = f"{col_let}2:{col_let}{last_row}"
            ws.conditional_formatting.add(
                rng, CellIsRule(operator="equal", formula=['"Safe"'], fill=SAFE_FILL, font=SAFE_FONT)
            )
            ws.conditional_formatting.add(
                rng, CellIsRule(operator="equal", formula=['"clean"'], fill=SAFE_FILL, font=SAFE_FONT)
            )
            ws.conditional_formatting.add(
                rng, CellIsRule(operator="equal", formula=['"Suspicious"'], fill=SUSPICIOUS_FILL, font=SUSPICIOUS_FONT)
            )
            ws.conditional_formatting.add(
                rng, CellIsRule(operator="equal", formula=['"suspicious"'], fill=SUSPICIOUS_FILL, font=SUSPICIOUS_FONT)
            )
            ws.conditional_formatting.add(
                rng, CellIsRule(operator="equal", formula=['"Malicious"'], fill=MALICIOUS_FILL, font=MALICIOUS_FONT)
            )
            ws.conditional_formatting.add(
                rng, CellIsRule(operator="equal", formula=['"malicious"'], fill=MALICIOUS_FILL, font=MALICIOUS_FONT)
            )

    # Auto-fit column widths safely
    for c_idx, col_name in enumerate(columns, start=1):
        max_len = len(col_name) + 4
        for r_idx in range(2, min(last_row + 1, 200)):
            val = ws.cell(row=r_idx, column=c_idx).value
            if val is not None:
                max_len = max(max_len, min(55, len(str(val)) + 3))
        ws.column_dimensions[get_column_letter(c_idx)].width = max(14, max_len)


def build_workbook(db: Session, output_path: Path) -> Path:
    """Generate formatted Digital_Scam_Prevention_Database.xlsx from live PostgreSQL queries."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    sheet_data, meta = query_all_sheets_from_postgres(db)

    wb = openpyxl.Workbook()
    default_ws = wb.active
    wb.remove(default_ws)

    for sheet_name in WORKSHEET_ORDER:
        schema = WORKSHEET_SCHEMAS[sheet_name]
        columns: List[str] = list(schema["columns"])  # type: ignore[arg-type]
        ws = wb.create_sheet(title=sheet_name)
        rows = sheet_data.get(sheet_name, [])
        ws.append(columns)
        for row in rows:
            ws.append(row)
        _style_worksheet(ws, sheet_name, columns, len(rows))

    # Hidden metadata sheet storing row versions & baseline editable snapshots
    meta_ws = wb.create_sheet(title="_SyncMeta")
    meta_ws.sheet_state = "hidden"
    meta_ws.append(["Key", "MetadataJSON"])
    for key, payload in meta.items():
        meta_ws.append([key, json.dumps(payload)])

    wb.save(output_path)
    return output_path


def read_workbook_sheet(path: Path, worksheet_name: str) -> List[Dict[str, Any]]:
    """Read rows from a local .xlsx worksheet as dicts keyed by header."""
    if not path.exists():
        return []
    wb = openpyxl.load_workbook(path, data_only=True)
    if worksheet_name not in wb.sheetnames:
        return []
    ws = wb[worksheet_name]
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(h) if h is not None else "" for h in rows[0]]
    out: List[Dict[str, Any]] = []
    for row in rows[1:]:
        if all(cell is None for cell in row):
            continue
        out.append({headers[i]: row[i] for i in range(min(len(headers), len(row)))})
    return out


def read_sync_metadata(path: Path) -> Dict[str, Dict[str, Any]]:
    if not path.exists():
        return {}
    wb = openpyxl.load_workbook(path, data_only=True)
    if "_SyncMeta" not in wb.sheetnames:
        return {}
    ws = wb["_SyncMeta"]
    result: Dict[str, Dict[str, Any]] = {}
    for idx, row in enumerate(ws.iter_rows(values_only=True)):
        if idx == 0 or not row or not row[0]:
            continue
        try:
            result[str(row[0])] = json.loads(str(row[1]))
        except Exception:
            continue
    return result
