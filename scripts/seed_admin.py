"""Bootstrap an administrator account cleanly without hardcoding credentials in source."""
import getpass
import os
from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.core.security import hash_password
from app.db.base import Base
from app.db.init_db import seed_reference_data
from app.db.session import SessionLocal, engine
from app.models.entities import Role, User, UserRole


def main() -> None:
    Base.metadata.create_all(bind=engine)
    email = (os.environ.get("ADMIN_EMAIL") or input("Admin email: ")).strip().lower()
    full_name = (os.environ.get("ADMIN_NAME") or input("Admin full name: ")).strip()
    password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Admin password (min 8 chars): ")

    if len(password) < 8:
        raise ValueError("Admin password must be at least 8 characters.")

    with SessionLocal() as db:
        seed_reference_data(db)
        admin_role = db.query(Role).filter(Role.name == "admin").first()
        user = db.query(User).filter(User.email == email).first()
        if not user:
            user = User(
                full_name=full_name,
                email=email,
                password_hash=hash_password(password),
                account_status="active",
                is_verified=True,
            )
            db.add(user)
            db.flush()
        else:
            user.full_name = full_name
            user.password_hash = hash_password(password)

        existing = (
            db.query(UserRole)
            .filter(UserRole.user_id == user.id, UserRole.role_id == admin_role.id)
            .first()
        )
        if not existing:
            db.add(UserRole(user_id=user.id, role_id=admin_role.id))
        db.commit()
        print(f"Administrator account ready: {email}")


if __name__ == "__main__":
    main()
