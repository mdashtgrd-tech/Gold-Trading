from sqlalchemy import select
from sqlalchemy.orm import Session

from gold_trade.database.connection import Base, engine, SessionLocal
from gold_trade.models import users, Wallet, Order, GoldPrice  # noqa: F401
from gold_trade.models.RBAC import Role, Permission, RolePermission


DEFAULT_PERMISSIONS = {
    "dashboard.user.read": "مشاهده داشبورد کاربر",
    "dashboard.admin.read": "مشاهده داشبورد مدیریت",
    "profile.read_own": "مشاهده پروفایل خود",
    "profile.update_own": "ویرایش پروفایل خود",
    "wallet.read_own": "مشاهده کیف پول خود",
    "orders.create": "ثبت سفارش",
    "orders.read_own": "مشاهده سفارش‌های خود",
    "orders.cancel_own": "لغو سفارش خود",
    "users.read": "مشاهده کاربران",
    "users.create": "ایجاد کاربر",
    "users.update": "ویرایش کاربران",
    "users.deactivate": "غیرفعال‌سازی کاربران",
    "orders.read_all": "مشاهده همه سفارش‌ها",
    "orders.manage_all": "مدیریت همه سفارش‌ها",
    "wallets.read_all": "مشاهده کیف پول‌ها",
    "roles.assign": "تخصیص نقش",
    "roles.manage": "مدیریت نقش‌ها",
    "permissions.manage": "مدیریت مجوزها",
    "gold_prices.read": "مشاهده قیمت طلا",
    "gold_prices.update": "به‌روزرسانی قیمت طلا",
    "reports.read": "مشاهده گزارش‌ها",
    "audit_logs.read": "مشاهده گزارش رویدادها",
}


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        customer = _get_or_create_role(db, "customer", "کاربر عادی")
        admin = _get_or_create_role(db, "admin", "مدیر")
        permission_rows = {}
        for code, title in DEFAULT_PERMISSIONS.items():
            item = db.scalar(select(Permission).where(Permission.code == code))
            if item is None:
                item = Permission(code=code, title=title)
                db.add(item)
                db.flush()
            permission_rows[code] = item
        db.flush()
        customer_codes = {
            "dashboard.user.read", "profile.read_own", "profile.update_own",
            "wallet.read_own", "orders.create", "orders.read_own",
            "orders.cancel_own", "gold_prices.read",
        }
        admin_codes = set(DEFAULT_PERMISSIONS) - {"orders.create", "orders.cancel_own"}
        for role, codes in ((customer, customer_codes), (admin, admin_codes)):
            for code in codes:
                permission = permission_rows[code]
                link = db.get(RolePermission, (role.id, permission.id))
                if link is None:
                    db.add(RolePermission(role_id=role.id, permission_id=permission.id))
        db.commit()


def _get_or_create_role(db: Session, name: str, title: str) -> Role:
    role = db.scalar(select(Role).where(Role.name == name))
    if role is None:
        role = Role(name=name, title=title, is_system=True)
        db.add(role)
        db.flush()
    return role
