from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode
import time

import httpx
import msal
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.entities import ApiIntegrationLog, SystemSetting


GRAPH_BASE = "https://graph.microsoft.com/v1.0"
GRAPH_SCOPES = ["Files.ReadWrite", "User.Read", "offline_access"]


class MicrosoftGraphExcelClient:
    """Microsoft Graph API & OAuth 2.0 client for OneDrive/SharePoint workbook sync."""

    def is_oauth_configured(self) -> bool:
        settings = get_settings()
        return bool(settings.MICROSOFT_CLIENT_ID and settings.MICROSOFT_CLIENT_SECRET)

    def _build_msal_app(self) -> msal.ConfidentialClientApplication:
        settings = get_settings()
        authority = f"https://login.microsoftonline.com/{settings.MICROSOFT_TENANT_ID}"
        return msal.ConfidentialClientApplication(
            client_id=settings.MICROSOFT_CLIENT_ID,
            client_credential=settings.MICROSOFT_CLIENT_SECRET,
            authority=authority,
        )

    def get_authorization_url(self, state: str) -> Optional[str]:
        if not self.is_oauth_configured():
            return None
        settings = get_settings()
        params = {
            "client_id": settings.MICROSOFT_CLIENT_ID,
            "response_type": "code",
            "redirect_uri": settings.MICROSOFT_REDIRECT_URI,
            "response_mode": "query",
            "scope": " ".join(GRAPH_SCOPES),
            "state": state,
        }
        return f"https://login.microsoftonline.com/{settings.MICROSOFT_TENANT_ID}/oauth2/v2.0/authorize?{urlencode(params)}"

    def exchange_code_for_token(self, db: Session, code: str) -> Dict[str, Any]:
        settings = get_settings()
        app = self._build_msal_app()
        result = app.acquire_token_by_authorization_code(
            code,
            scopes=["Files.ReadWrite", "User.Read"],
            redirect_uri=settings.MICROSOFT_REDIRECT_URI,
        )
        if "access_token" not in result:
            raise ValueError(result.get("error_description") or "Microsoft OAuth code exchange failed")

        self._save_setting(db, "ms_graph_access_token", result["access_token"], is_secret=True)
        if result.get("refresh_token"):
            self._save_setting(db, "ms_graph_refresh_token", result["refresh_token"], is_secret=True)
        expires_in = int(result.get("expires_in", 3600))
        self._save_setting(db, "ms_graph_expires_at", str(int(time.time()) + expires_in - 60), is_secret=False)
        db.commit()
        return result

    def get_valid_access_token(self, db: Session) -> Optional[str]:
        if not self.is_oauth_configured():
            return None
        access = self._get_setting(db, "ms_graph_access_token")
        expires_raw = self._get_setting(db, "ms_graph_expires_at")
        refresh = self._get_setting(db, "ms_graph_refresh_token")

        if access and expires_raw and int(expires_raw) > int(time.time()):
            return access

        if refresh:
            app = self._build_msal_app()
            res = app.acquire_token_by_refresh_token(refresh, scopes=["Files.ReadWrite", "User.Read"])
            if "access_token" in res:
                self._save_setting(db, "ms_graph_access_token", res["access_token"], is_secret=True)
                if res.get("refresh_token"):
                    self._save_setting(db, "ms_graph_refresh_token", res["refresh_token"], is_secret=True)
                expires_in = int(res.get("expires_in", 3600))
                self._save_setting(db, "ms_graph_expires_at", str(int(time.time()) + expires_in - 60), is_secret=False)
                db.commit()
                return res["access_token"]
        return None

    def upload_workbook(self, db: Session, local_path: Path) -> Dict[str, Any]:
        token = self.get_valid_access_token(db)
        if not token:
            raise RuntimeError("Microsoft Graph OAuth token unavailable")
        settings = get_settings()
        remote_path = settings.MICROSOFT_ONEDRIVE_FOLDER_PATH.strip("/")
        url = f"{GRAPH_BASE}/me/drive/root:/{remote_path}:/content"
        t0 = time.monotonic()
        with httpx.Client(timeout=20) as client:
            resp = client.put(
                url,
                content=local_path.read_bytes(),
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                },
            )
        ms = int((time.monotonic() - t0) * 1000)
        db.add(
            ApiIntegrationLog(
                provider="Microsoft Graph",
                request_type="upload_workbook",
                http_status=resp.status_code,
                response_status="SUCCESS" if resp.status_code in (200, 201) else "ERROR",
                latency_ms=ms,
                error_details=None if resp.status_code in (200, 201) else resp.text[:300],
            )
        )
        if resp.status_code not in (200, 201):
            raise RuntimeError(f"Graph workbook upload failed: HTTP {resp.status_code}")
        data = resp.json()
        if data.get("id"):
            self._save_setting(db, "ms_graph_item_id", data["id"], is_secret=False)
        if data.get("webUrl"):
            self._save_setting(db, "ms_graph_web_url", data["webUrl"], is_secret=False)
        db.commit()
        return data

    def fetch_delta_changes(self, db: Session) -> List[Dict[str, Any]]:
        token = self.get_valid_access_token(db)
        if not token:
            return []
        delta_link = self._get_setting(db, "excel_delta_token")
        url = delta_link or f"{GRAPH_BASE}/me/drive/root/delta"
        t0 = time.monotonic()
        with httpx.Client(timeout=15) as client:
            resp = client.get(url, headers={"Authorization": f"Bearer {token}"})
        ms = int((time.monotonic() - t0) * 1000)
        db.add(
            ApiIntegrationLog(
                provider="Microsoft Graph",
                request_type="drive_delta",
                http_status=resp.status_code,
                response_status="SUCCESS" if resp.status_code == 200 else "ERROR",
                latency_ms=ms,
                error_details=None if resp.status_code == 200 else resp.text[:300],
            )
        )
        if resp.status_code != 200:
            return []
        payload = resp.json()
        next_delta = payload.get("@odata.deltaLink")
        if next_delta:
            self._save_setting(db, "excel_delta_token", next_delta, is_secret=False)
        db.commit()
        return payload.get("value", [])

    def download_cloud_workbook(self, db: Session, dest_path: Path) -> bool:
        token = self.get_valid_access_token(db)
        item_id = self._get_setting(db, "ms_graph_item_id")
        if not token or not item_id:
            return False
        url = f"{GRAPH_BASE}/me/drive/items/{item_id}/content"
        with httpx.Client(timeout=20, follow_redirects=True) as client:
            resp = client.get(url, headers={"Authorization": f"Bearer {token}"})
        if resp.status_code == 200:
            dest_path.write_bytes(resp.content)
            return True
        return False

    @staticmethod
    def _get_setting(db: Session, key: str) -> str:
        row = db.query(SystemSetting).filter(SystemSetting.setting_key == key).first()
        return row.setting_value if row else ""

    @staticmethod
    def _save_setting(db: Session, key: str, value: str, *, is_secret: bool) -> None:
        row = db.query(SystemSetting).filter(SystemSetting.setting_key == key).first()
        if row:
            row.setting_value = value
            row.updated_at = datetime.now(timezone.utc)
        else:
            db.add(
                SystemSetting(
                    setting_key=key,
                    setting_value=value,
                    is_secret=is_secret,
                    description="Microsoft Graph OAuth & OneDrive synchronization state",
                )
            )


graph_client = MicrosoftGraphExcelClient()
