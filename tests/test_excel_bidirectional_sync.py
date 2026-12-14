import io

import openpyxl

from app.models.entities import ExcelSyncConflict, ExcelSyncLog, ThreatReport, User
from excel_integration.schema_rules import WORKSHEET_ORDER
from excel_integration.sync_engine import get_local_workbook_path, reconcile_workbook_inbound


def test_excel_workbook_generation_and_download_has_all_11_worksheets(client, admin_headers):
    gen = client.post("/api/v1/excel/generate", headers=admin_headers)
    assert gen.status_code == 200

    dl = client.get("/api/v1/excel/download", headers=admin_headers)
    assert dl.status_code == 200

    wb = openpyxl.load_workbook(io.BytesIO(dl.content))
    for sheet in WORKSHEET_ORDER:
        assert sheet in wb.sheetnames

    users_ws = wb["Users"]
    headers = [cell.value for cell in users_ws[1]]
    assert headers == [
        "User ID",
        "Full Name",
        "Email",
        "Role",
        "Account Status",
        "Created Date",
        "Last Updated",
    ]

    summary_ws = wb["System Summary"]
    metrics = [summary_ws.cell(row=r, column=1).value for r in range(2, summary_ws.max_row + 1)]
    assert "Total Registered Users" in metrics
    assert "Total Scans" in metrics


def test_bidirectional_excel_sync_and_conflict_resolution(client, admin_headers, db_session):
    # Create target user whose status we will edit via Excel -> PostgreSQL sync
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Excel Sync Target",
            "email": "excelsync@example.com",
            "password": "Password123!",
        },
    )
    assert reg.status_code == 201
    target_uid = reg.json()["user"]["id"]

    # Force outbox drain (PG -> Excel)
    sync_pg = client.post("/api/v1/excel/sync", headers=admin_headers, json={"direction": "pg_to_excel"})
    assert sync_pg.status_code == 200

    # Reject protected/read-only field edits (e.g. Email or Password)
    bad_edit = client.post(
        "/api/v1/excel/inbound-edit",
        headers=admin_headers,
        json={
            "worksheet": "Users",
            "record_id": target_uid,
            "changes": {"Email": "hacked@evil.com"},
        },
    )
    assert bad_edit.status_code == 400

    # Valid Excel -> PG edit on editable column (Account Status -> suspended)
    ok_edit = client.post(
        "/api/v1/excel/inbound-edit",
        headers=admin_headers,
        json={
            "worksheet": "Users",
            "record_id": target_uid,
            "expected_version": 1,
            "changes": {"Account Status": "suspended"},
        },
    )
    assert ok_edit.status_code == 200
    assert ok_edit.json()["sync_status"] == "SUCCESS"

    db_session.expire_all()
    user_obj = db_session.query(User).filter(User.email == "excelsync@example.com").first()
    assert user_obj.account_status == "suspended"
    assert user_obj.row_version == 2

    # Simulate stale Excel edit (expected_version=1 while PG is at v2) -> creates Conflict!
    conflict_edit = client.post(
        "/api/v1/excel/inbound-edit",
        headers=admin_headers,
        json={
            "worksheet": "Users",
            "record_id": target_uid,
            "expected_version": 1,
            "changes": {"Account Status": "active"},
        },
    )
    assert conflict_edit.status_code == 200
    assert conflict_edit.json()["sync_status"] == "CONFLICT"

    conflicts = client.get("/api/v1/excel/conflicts?status=OPEN", headers=admin_headers)
    assert conflicts.status_code == 200
    assert conflicts.json()["total"] >= 1
    conflict_id = conflicts.json()["items"][0]["id"]

    # Resolve conflict by applying Excel value
    resolved = client.post(
        f"/api/v1/excel/conflicts/{conflict_id}/resolve",
        headers=admin_headers,
        json={"strategy": "apply_excel", "note": "Admin approved Excel reactivation"},
    )
    assert resolved.status_code == 200
    assert resolved.json()["resolution_status"] == "RESOLVED_EXCEL"

    db_session.expire_all()
    user_obj = db_session.query(User).filter(User.email == "excelsync@example.com").first()
    assert user_obj.account_status == "active"

    # Also test workbook file modification reconciliation directly on .xlsx
    wb_path = get_local_workbook_path()
    wb = openpyxl.load_workbook(wb_path)
    ws = wb["Users"]
    for row_idx in range(2, ws.max_row + 1):
        if ws.cell(row=row_idx, column=1).value == target_uid:
            ws.cell(row=row_idx, column=5).value = "locked"
    wb.save(wb_path)

    admin_user = db_session.query(User).filter(User.email == "admin-test@aegisscam.com").first()
    applied, _ = reconcile_workbook_inbound(db_session, workbook_path=wb_path, actor=admin_user)
    assert applied >= 1

    db_session.expire_all()
    user_obj = db_session.query(User).filter(User.email == "excelsync@example.com").first()
    assert user_obj.account_status == "locked"

    logs = client.get("/api/v1/excel/sync-logs", headers=admin_headers)
    assert logs.status_code == 200
    assert logs.json()["total"] >= 3
