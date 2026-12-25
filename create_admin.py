from getpass import getpass

from sqlalchemy import select

from gold_trade.database.initialize import initialize_database
from gold_trade.database.connection import SessionLocal
from gold_trade.models.users import User
from gold_trade.models.RBAC import Role, UserRole, AuditLog
from gold_trade.services.auth_service import AuthService


def main():
    initialize_database()
    with SessionLocal() as db:
        admin_role = db.scalar(select(Role).where(Role.name == "admin"))
        existing_admin = db.scalar(select(UserRole).where(UserRole.role_id == admin_role.id))
        if existing_admin is not None:
            print("An administrator already exists. Bootstrap is disabled.")
            return

        username = input("Username: ").strip()
        email = input("Email: ").strip()
        full_name = input("Full name: ").strip()
        password = getpass("Password (minimum 8 characters): ")

        user = db.scalar(select(User).where(User.username == username))
        if user is None:
            user = AuthService.register(db, username, email, full_name, password)
        else:
            raise SystemExit("Username already exists. Use a new username for bootstrap.")

        db.add(UserRole(user_id=user.id, role_id=admin_role.id))
        db.add(AuditLog(
            actor_user_id=user.id,
            action="system.initial_admin_created",
            entity_type="user",
            entity_id=user.id,
            details="Initial administrator bootstrap"
        ))
        db.commit()
        print(f"Administrator '{username}' created.")


if __name__ == "__main__":
    main()
