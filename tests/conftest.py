import os
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT_DIR / "backend"
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Configure isolated test environment BEFORE importing app modules
TEST_DB_PATH = ROOT_DIR / "tests" / "test_suite.db"
TEST_EXCEL_DIR = ROOT_DIR / "tests" / "test_exports"
TEST_EXCEL_DIR.mkdir(parents=True, exist_ok=True)
TEST_MPL_DIR = ROOT_DIR / "tests" / ".mplconfig"
TEST_MPL_DIR.mkdir(parents=True, exist_ok=True)

os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DB_PATH}"
os.environ["USE_IN_MEMORY_CACHE_FALLBACK"] = "true"
os.environ["SECRET_KEY"] = "pytest-super-secret-key-at-least-32-characters-long"
os.environ["EXCEL_LOCAL_EXPORT_DIR"] = str(TEST_EXCEL_DIR)
os.environ["MPLCONFIGDIR"] = str(TEST_MPL_DIR)

import pytest
from fastapi.testclient import TestClient

from app.core.security import hash_password
from app.db.base import Base
from app.db.init_db import seed_reference_data
from app.db.session import SessionLocal, engine
from app.main import app
from app.models.entities import Role, User, UserRole


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_reference_data(db)
    yield
    engine.dispose()
    if TEST_DB_PATH.exists():
        TEST_DB_PATH.unlink()


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture()
def db_session():
    with SessionLocal() as db:
        yield db


@pytest.fixture()
def admin_headers(client, db_session):
    email = "admin-test@aegisscam.com"
    user = db_session.query(User).filter(User.email == email).first()
    if not user:
        user = User(
            full_name="Test Admin",
            email=email,
            password_hash=hash_password("AdminPass123!"),
            account_status="active",
            is_verified=True,
        )
        db_session.add(user)
        db_session.flush()
        admin_role = db_session.query(Role).filter(Role.name == "admin").first()
        db_session.add(UserRole(user_id=user.id, role_id=admin_role.id))
        db_session.commit()

    resp = client.post("/api/v1/auth/login", json={"email": email, "password": "AdminPass123!"})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
