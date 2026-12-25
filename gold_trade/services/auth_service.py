import re
import bcrypt
from sqlalchemy import select
from sqlalchemy.orm import Session

from gold_trade.models.users import User
from gold_trade.models.Wallet import Wallet
from gold_trade.models.RBAC import Role, Permission, UserRole, RolePermission, AuditLog


class AuthError(ValueError):
    pass


class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        if not isinstance(password, str) or len(password) < 8:
            raise AuthError("رمز عبور باید حداقل ۸ نویسه باشد.")
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def verify_password(password: str, password_hash: str) -> bool:
        try:
            return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
        except (ValueError, TypeError):
            return False

    @staticmethod
    def register(db: Session, username: str, email: str, full_name: str, password: str) -> User:
        username, email = username.strip(), email.strip().lower()
        if not username or not full_name.strip():
            raise AuthError("نام کاربری و نام کامل الزامی است.")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            raise AuthError("ایمیل معتبر نیست.")
        if db.scalar(select(User).where((User.username == username) | (User.email == email))):
            raise AuthError("نام کاربری یا ایمیل قبلاً ثبت شده است.")
        role = db.scalar(select(Role).where(Role.name == "customer"))
        if role is None:
            raise AuthError("نقش پایه customer در دیتابیس تعریف نشده است.")
        user = User(
            username=username, email=email, full_name=full_name.strip(),
            password_hash=AuthService.hash_password(password), role="customer", is_active=True
        )
        try:
            db.add(user)
            db.flush()
            db.add(UserRole(user_id=user.id, role_id=role.id))
            db.add(Wallet(user_id=user.id))
            db.commit()
            db.refresh(user)
            return user
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def login(db: Session, username: str, password: str) -> User:
        user = db.scalar(select(User).where(User.username == username.strip()))
        if user is None or not user.is_active or not AuthService.verify_password(password, user.password_hash):
            raise AuthError("نام کاربری یا رمز عبور نادرست است.")
        return user


class RBACService:
    @staticmethod
    def has_permission(db: Session, user_id: int, permission_code: str) -> bool:
        user = db.get(User, user_id)
        if user is None or not user.is_active:
            return False
        statement = (
            select(Permission.id)
            .join(RolePermission, RolePermission.permission_id == Permission.id)
            .join(UserRole, UserRole.role_id == RolePermission.role_id)
            .where(UserRole.user_id == user_id, Permission.code == permission_code)
            .limit(1)
        )
        return db.scalar(statement) is not None

    @staticmethod
    def require_permission(db: Session, user_id: int, permission_code: str) -> None:
        if not RBACService.has_permission(db, user_id, permission_code):
            raise PermissionError("اجازه انجام این عملیات را ندارید.")

    @staticmethod
    def assign_role(db: Session, actor_id: int, target_user_id: int, role_id: int) -> None:
        RBACService.require_permission(db, actor_id, "roles.assign")
        if db.get(User, target_user_id) is None or db.get(Role, role_id) is None:
            raise AuthError("کاربر یا نقش موردنظر وجود ندارد.")
        existing = db.get(UserRole, (target_user_id, role_id))
        if existing:
            return
        db.add(UserRole(user_id=target_user_id, role_id=role_id, assigned_by=actor_id))
        db.add(AuditLog(
            actor_user_id=actor_id, action="user.role_assigned",
            entity_type="user", entity_id=target_user_id,
            details=f"role_id={role_id}"
        ))
        db.commit()

    @staticmethod
    def revoke_role(db: Session, actor_id: int, target_user_id: int, role_id: int) -> None:
        RBACService.require_permission(db, actor_id, "roles.assign")
        roles = db.scalars(select(UserRole).where(UserRole.user_id == target_user_id)).all()
        target = next((item for item in roles if item.role_id == role_id), None)
        if target is None:
            return
        if len(roles) <= 1:
            raise AuthError("کاربر باید حداقل یک نقش داشته باشد.")
        db.delete(target)
        db.add(AuditLog(
            actor_user_id=actor_id, action="user.role_revoked",
            entity_type="user", entity_id=target_user_id,
            details=f"role_id={role_id}"
        ))
        db.commit()
