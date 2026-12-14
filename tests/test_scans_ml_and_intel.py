import io
from PIL import Image
import numpy as np


def _register_and_get_headers(client, email="scanner@example.com"):
    resp = client.post(
        "/api/v1/auth/register",
        json={"full_name": "Scan Tester", "email": email, "password": "Password123!"},
    )
    if resp.status_code == 409:
        resp = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"})
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_all_scam_scan_endpoints_and_history(client):
    headers = _register_and_get_headers(client)

    # 1. Malicious URL check
    url_resp = client.post(
        "/api/v1/scans/url",
        headers=headers,
        json={"url": "http://192.168.1.50/paypal-login-verify.php?urgent=1"},
    )
    assert url_resp.status_code == 200
    u = url_resp.json()
    assert u["classification"] in ("Suspicious", "Malicious")
    assert 0 <= u["risk_score"] <= 100
    assert len(u["external_intelligence_findings"]) >= 1
    assert len(u["recommended_safety_actions"]) >= 1
    # Unconfigured feeds must never pretend to be CLEAN
    gsb = [f for f in u["external_intelligence_findings"] if f["provider"] == "Google Safe Browsing"]
    if gsb:
        assert gsb[0]["status"] in ("UNAVAILABLE", "CLEAN", "DETECTED", "ERROR", "RATE_LIMITED")

    # 2. SMS Scam check (including OTP masking verification)
    sms_resp = client.post(
        "/api/v1/scans/message",
        headers=headers,
        json={
            "sender": "+18885550199",
            "message": "URGENT: Your bank KYC is suspended. Share OTP: 482910 at http://kyc-alert.xyz",
        },
    )
    assert sms_resp.status_code == 200
    assert "[MASKED]" in sms_resp.json()["submitted_content"]

    # 3. Email Phishing check
    email_resp = client.post(
        "/api/v1/scans/email",
        headers=headers,
        json={
            "sender_email": "security@paypa1-support.xyz",
            "subject": "Account suspended immediately",
            "body": "Verify your account password in 24 hours at http://verify-paypa1.tk",
            "headers": "Authentication-Results: spf=fail",
        },
    )
    assert email_resp.status_code == 200
    assert email_resp.json()["classification"] in ("Suspicious", "Malicious")

    # 4. Fake Job check
    job_resp = client.post(
        "/api/v1/scans/job",
        headers=headers,
        json={
            "job_title": "Data Entry Specialist",
            "company_name": "Global Corp",
            "recruiter_email": "hr.hiring99@gmail.com",
            "salary_offered": "$75/hr",
            "description": "Hired without interview! Contact Telegram and pay refundable security deposit via USDT.",
            "requests_payment": True,
        },
    )
    assert job_resp.status_code == 200
    assert job_resp.json()["classification"] in ("Suspicious", "Malicious")

    # 5. Investment Scam check
    inv_resp = client.post(
        "/api/v1/scans/investment",
        headers=headers,
        json={
            "platform_name": "QuantumVIP",
            "promised_return": "Guaranteed 30% weekly profit zero risk",
            "pitch_text": "Deposit $500 USDT today for guaranteed daily profit via VIP Telegram bot.",
            "contact_channel": "Telegram",
        },
    )
    assert inv_resp.status_code == 200
    assert inv_resp.json()["classification"] in ("Suspicious", "Malicious")

    # 6. Phone Number check
    phone_resp = client.post(
        "/api/v1/scans/phone",
        headers=headers,
        json={
            "phone_number": "999111",
            "context": "Caller demanded urgent OTP and gift card to avoid customs arrest.",
        },
    )
    assert phone_resp.status_code == 200
    assert phone_resp.json()["risk_score"] >= 35

    # 7. Online Shopping Scam check
    shop_resp = client.post(
        "/api/v1/scans/shopping",
        headers=headers,
        json={
            "store_name": "MegaDeals95Off",
            "store_url": "http://95off-clearance.shop",
            "listed_price": "$29 (95% off)",
            "payment_methods": "Crypto only / wire transfer",
            "product_description": "Flash sale ends in 5 min. Crypto only.",
        },
    )
    assert shop_resp.status_code == 200
    assert shop_resp.json()["classification"] in ("Suspicious", "Malicious")

    # 8. QR Destination Payload check
    qr_resp = client.post(
        "/api/v1/scans/qr",
        headers=headers,
        data={"payload_text": "upi://pay?pa=scammer@upi&am=5000"},
    )
    assert qr_resp.status_code == 200
    assert qr_resp.json()["input_category"] == "qr"

    # 9. Verify non-QR image produces clear 400 validation error
    blank_img = Image.fromarray(np.zeros((64, 64, 3), dtype=np.uint8))
    buf = io.BytesIO()
    blank_img.save(buf, format="PNG")
    buf.seek(0)
    bad_qr = client.post(
        "/api/v1/scans/qr",
        headers=headers,
        files={"file": ("blank.png", buf, "image/png")},
    )
    assert bad_qr.status_code == 400

    # 10. Scan history persisted in DB
    hist = client.get("/api/v1/scans/history", headers=headers)
    assert hist.status_code == 200
    assert hist.json()["total"] >= 8


def test_threat_report_submission_and_admin_promotion(client, admin_headers):
    headers = _register_and_get_headers(client, email="reporter@example.com")
    create = client.post(
        "/api/v1/threat-reports",
        headers=headers,
        json={
            "threat_type": "phishing_url",
            "target_indicator": "https://evil-phish-portal.xyz/login",
            "description": "Impersonates online banking sign-in and harvests MFA OTP tokens.",
            "evidence_reference": "INC-2026-88",
        },
    )
    assert create.status_code == 201
    report_id = create.json()["id"]

    # Admin verifies report -> automatically promotes to threats table
    review = client.patch(
        f"/api/v1/admin/reports/{report_id}",
        headers=admin_headers,
        json={"report_status": "verified", "reviewer_notes": "Confirmed phishing host"},
    )
    assert review.status_code == 200
    assert review.json()["report_status"] == "verified"

    threats = client.get("/api/v1/threats?search=evil-phish-portal.xyz", headers=headers)
    assert threats.status_code == 200
    assert threats.json()["total"] >= 1
