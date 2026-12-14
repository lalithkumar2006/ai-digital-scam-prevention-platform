def _create_user_and_get_token(client, email: str):
    resp = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Governance Test User", "email": email, "password": "Password123!"},
    )
    if resp.status_code == 409:
        resp = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"})
    return resp.json()["access_token"], resp.json()["user"]["id"]


def test_admin_governance_models_settings_and_analytics(client, admin_headers):
    user_token, user_id = _create_user_and_get_token(client, "govuser@example.com")
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # User triggers a suspicious scan -> generates notification + analytics data
    scan_res = client.post(
        "/api/v1/scans/url",
        headers=user_headers,
        json={"url": "http://198.51.100.10/login-paypal-verify"},
    )
    assert scan_res.status_code == 200

    # Dashboard and trends
    dash = client.get("/api/v1/analytics/dashboard", headers=admin_headers)
    assert dash.status_code == 200
    assert dash.json()["total_scans"] >= 1

    trends = client.get("/api/v1/analytics/trends?days=7", headers=admin_headers)
    assert trends.status_code == 200
    assert len(trends.json()["points"]) == 7

    # Notifications mark read & mark all read
    notifs = client.get("/api/v1/notifications", headers=user_headers)
    assert notifs.status_code == 200
    if notifs.json()["items"]:
        nid = notifs.json()["items"][0]["id"]
        mr = client.patch(f"/api/v1/notifications/{nid}/read", headers=user_headers)
        assert mr.status_code == 200
        assert mr.json()["is_read"] is True
    mall = client.post("/api/v1/notifications/read-all", headers=user_headers)
    assert mall.status_code == 200

    # Admin updates user role & status
    role_upd = client.patch(
        f"/api/v1/admin/users/{user_id}/role",
        headers=admin_headers,
        json={"role_name": "analyst"},
    )
    assert role_upd.status_code == 200
    assert "analyst" in role_upd.json()["roles"]

    status_upd = client.patch(
        f"/api/v1/admin/users/{user_id}/status",
        headers=admin_headers,
        json={"account_status": "suspended"},
    )
    assert status_upd.status_code == 200
    assert status_upd.json()["account_status"] == "suspended"

    # Restore active
    client.patch(
        f"/api/v1/admin/users/{user_id}/status",
        headers=admin_headers,
        json={"account_status": "active"},
    )

    # Models benchmark listing & activation
    models = client.get("/api/v1/admin/models", headers=admin_headers)
    assert models.status_code == 200
    assert len(models.json()["models"]) >= 15
    first_model_id = models.json()["models"][0]["id"]
    act = client.post(f"/api/v1/admin/models/{first_model_id}/activate", headers=admin_headers)
    assert act.status_code == 200

    # Audit logs, API integration logs, and system settings
    audits = client.get("/api/v1/admin/audit-logs", headers=admin_headers)
    assert audits.status_code == 200
    assert audits.json()["total"] >= 1

    int_logs = client.get("/api/v1/admin/integration-logs", headers=admin_headers)
    assert int_logs.status_code == 200
    assert int_logs.json()["total"] >= 1

    settings_resp = client.get("/api/v1/admin/settings", headers=admin_headers)
    assert settings_resp.status_code == 200
    set_upd = client.put(
        "/api/v1/admin/settings",
        headers=admin_headers,
        json={"setting_key": "risk_threshold_malicious", "setting_value": "72"},
    )
    assert set_upd.status_code == 200
    assert set_upd.json()["setting_value"] == "72"

    # Microsoft Graph webhook validationToken handshake
    hook = client.post("/api/v1/excel/webhook?validationToken=abc-123-verify")
    assert hook.status_code == 200
    assert hook.text == "abc-123-verify"
