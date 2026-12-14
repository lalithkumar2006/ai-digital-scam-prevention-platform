def test_register_login_refresh_and_rbac(client):
    reg_resp = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Standard Analyst",
            "email": "user1@example.com",
            "password": "Password123!",
        },
    )
    assert reg_resp.status_code == 201
    reg_data = reg_resp.json()
    assert reg_data["user"]["email"] == "user1@example.com"
    assert "user" in reg_data["user"]["roles"]

    user_headers = {"Authorization": f"Bearer {reg_data['access_token']}"}

    # Standard user cannot access admin endpoints
    admin_check = client.get("/api/v1/admin/users", headers=user_headers)
    assert admin_check.status_code == 403

    # Refresh token rotation works and old refresh token is revoked
    ref_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": reg_data["refresh_token"]},
    )
    assert ref_resp.status_code == 200
    new_refresh = ref_resp.json()["refresh_token"]
    assert new_refresh != reg_data["refresh_token"]

    reuse_resp = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": reg_data["refresh_token"]},
    )
    assert reuse_resp.status_code == 401

    # Profile update succeeds
    upd = client.put(
        "/api/v1/auth/me",
        headers=user_headers,
        json={"full_name": "Updated Analyst Name"},
    )
    assert upd.status_code == 200
    assert upd.json()["full_name"] == "Updated Analyst Name"


def test_admin_can_list_users_and_health(client, admin_headers):
    health = client.get("/api/v1/admin/health", headers=admin_headers)
    assert health.status_code == 200
    assert health.json()["status"] == "operational"

    users = client.get("/api/v1/admin/users", headers=admin_headers)
    assert users.status_code == 200
    assert users.json()["total"] >= 1
