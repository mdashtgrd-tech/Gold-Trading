"""Account and order workflows. Financial settlement is deliberately separate."""
import re
from decimal import Decimal, InvalidOperation
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from gold_trade.models.Order import Order
from gold_trade.models.users import User
from gold_trade.models.RBAC import AuditLog
from gold_trade.services.auth_service import RBACService, AuthService


class OrderService:
    TYPES = {"buy", "sell"}

    @staticmethod
    def create_order(db: Session, user_id: int, order_type: str, quantity, price_per_gram):
        RBACService.require_permission(db, user_id, "orders.create")
        if order_type not in OrderService.TYPES:
            raise ValueError("نوع سفارش معتبر نیست.")
        try:
            amount, price = Decimal(str(quantity)), Decimal(str(price_per_gram))
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError("مقدار و قیمت باید عددی باشند.")
        if not amount.is_finite() or amount <= 0 or not price.is_finite() or price <= 0:
            raise ValueError("مقدار و قیمت باید مثبت و معتبر باشند.")
        order = Order(user_id=user_id, order_type=order_type, quantity=amount,
                      price_per_gram=price, status="pending")
        try:
            db.add(order)
            db.flush()
            db.add(AuditLog(actor_user_id=user_id, action="order.created",
                            entity_type="order", entity_id=order.id,
                            details=f"type={order_type}; quantity={amount}"))
            db.commit()
            db.refresh(order)
            return order
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def list_own(db: Session, user_id: int, limit: int = 100):
        RBACService.require_permission(db, user_id, "orders.read_own")
        return db.scalars(select(Order).where(Order.user_id == user_id)
                          .order_by(Order.created_at.desc()).limit(max(1, min(int(limit), 500)))).all()

    @staticmethod
    def list_all(db: Session, actor_id: int, limit: int = 500):
        RBACService.require_permission(db, actor_id, "orders.read_all")
        return db.scalars(select(Order).order_by(Order.created_at.desc())
                          .limit(max(1, min(int(limit), 500)))).all()

    @staticmethod
    def cancel_own(db: Session, user_id: int, order_id: int):
        RBACService.require_permission(db, user_id, "orders.cancel_own")
        order = db.get(Order, order_id)
        if order is None or order.user_id != user_id:
            raise PermissionError("سفارش موردنظر در دسترس نیست.")
        if order.status != "pending":
            raise ValueError("فقط سفارش در انتظار قابل لغو است.")
        order.status = "cancelled"
        db.add(AuditLog(actor_user_id=user_id, action="order.cancelled",
                        entity_type="order", entity_id=order.id))
        db.commit()
        return order

    @staticmethod
    def set_admin_status(db: Session, actor_id: int, order_id: int, status: str):
        RBACService.require_permission(db, actor_id, "orders.manage_all")
        if status not in {"cancelled", "rejected"}:
            raise ValueError("تکمیل سفارش نیازمند سرویس تسویه مالی اتمیک است.")
        order = db.get(Order, order_id)
        if order is None:
            raise ValueError("سفارش پیدا نشد.")
        if order.status != "pending":
            raise ValueError("فقط سفارش در انتظار قابل تغییر است.")
        order.status = status
        db.add(AuditLog(actor_user_id=actor_id, action=f"order.{status}",
                        entity_type="order", entity_id=order.id))
        db.commit()
        return order


class AccountService:
    @staticmethod
    def update_profile(db: Session, user_id: int, full_name: str, email: str):
        RBACService.require_permission(db, user_id, "profile.update_own")
        name, address = (full_name or "").strip(), (email or "").strip().lower()
        if not name:
            raise ValueError("نام کامل الزامی است.")
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", address):
            raise ValueError("ایمیل معتبر نیست.")
        if db.scalar(select(User).where(User.email == address, User.id != user_id)):
            raise ValueError("این ایمیل قبلاً استفاده شده است.")
        user = db.get(User, user_id)
        if user is None:
            raise ValueError("حساب پیدا نشد.")
        user.full_name, user.email = name, address
        db.add(AuditLog(actor_user_id=user_id, action="profile.updated",
                        entity_type="user", entity_id=user_id))
        db.commit()
        return user

    @staticmethod
    def set_active(db: Session, actor_id: int, target_user_id: int, is_active: bool):
        RBACService.require_permission(db, actor_id, "users.deactivate")
        if actor_id == target_user_id and not is_active:
            raise ValueError("مدیر واردشده نمی‌تواند حساب خودش را غیرفعال کند.")
        target = db.get(User, target_user_id)
        if target is None:
            raise ValueError("کاربر پیدا نشد.")
        target.is_active = bool(is_active)
        db.add(AuditLog(actor_user_id=actor_id, action="user.activation_changed",
                        entity_type="user", entity_id=target_user_id,
                        details=f"active={bool(is_active)}"))
        db.commit()
        return target


class AuditService:
    @staticmethod
    def list_for_admin(db: Session, actor_id: int, limit: int = 200):
        RBACService.require_permission(db, actor_id, "audit_logs.read")
        return db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc())
                          .limit(max(1, min(int(limit), 500)))).all()


class UserService:
    @staticmethod
    def list_for_admin(db: Session, actor_id: int, limit: int = 500, search_text: str = ""):
        RBACService.require_permission(db, actor_id, "users.read")
        statement = select(User).order_by(User.created_at.desc())
        term = (search_text or "").strip()
        if term:
            pattern = f"%{term}%"
            statement = statement.where(or_(User.username.ilike(pattern),
                                            User.email.ilike(pattern),
                                            User.full_name.ilike(pattern)))
        return db.scalars(statement.limit(max(1, min(int(limit), 500)))).all()

    @staticmethod
    def create_by_admin(db: Session, actor_id: int, username: str, email: str,
                        full_name: str, password: str):
        RBACService.require_permission(db, actor_id, "users.create")
        user = AuthService.register(db, username, email, full_name, password)
        db.add(AuditLog(actor_user_id=actor_id, action="user.created",
                        entity_type="user", entity_id=user.id))
        db.commit()
        return user
