import unittest
from decimal import Decimal

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from gold_trade.database.connection import Base
from gold_trade.models.users import User
from gold_trade.models.Wallet import Wallet
from gold_trade.models.Order import Order
from gold_trade.models.RBAC import Role, Permission, UserRole, RolePermission
from gold_trade.services.auth_service import AuthService, AuthError, RBACService


class CoreTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _):
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine, expire_on_commit=False)
        self.db = self.Session()
        self.customer = Role(name="customer", title="کاربر")
        self.admin = Role(name="admin", title="مدیر")
        self.db.add_all([self.customer, self.admin])
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.engine.dispose()

    def test_registration_hashes_password_and_creates_wallet(self):
        user = AuthService.register(
            self.db, "tester", "tester@example.com", "کاربر آزمایشی", "StrongPass123"
        )
        self.assertNotEqual(user.password_hash, "StrongPass123")
        self.assertTrue(AuthService.verify_password("StrongPass123", user.password_hash))
        self.assertIsNotNone(self.db.query(Wallet).filter_by(user_id=user.id).one())
        self.assertIsNotNone(self.db.get(UserRole, (user.id, self.customer.id)))

    def test_duplicate_registration_rejected(self):
        AuthService.register(self.db, "tester", "tester@example.com", "Tester", "StrongPass123")
        with self.assertRaises(AuthError):
            AuthService.register(self.db, "tester", "other@example.com", "Tester", "StrongPass123")

    def test_login_rejects_wrong_password(self):
        AuthService.register(self.db, "tester", "tester@example.com", "Tester", "StrongPass123")
        with self.assertRaises(AuthError):
            AuthService.login(self.db, "tester", "WrongPass123")

    def test_login_rejects_inactive_user(self):
        user = AuthService.register(self.db, "tester", "tester@example.com", "Tester", "StrongPass123")
        user.is_active = False
        self.db.commit()
        with self.assertRaises(AuthError):
            AuthService.login(self.db, "tester", "StrongPass123")

    def test_customer_permission_and_denial(self):
        user = AuthService.register(self.db, "tester", "tester@example.com", "Tester", "StrongPass123")
        permission = Permission(code="orders.read_own", title="سفارش‌های خود")
        self.db.add(permission)
        self.db.flush()
        self.db.add(RolePermission(role_id=self.customer.id, permission_id=permission.id))
        self.db.commit()
        self.assertTrue(RBACService.has_permission(self.db, user.id, "orders.read_own"))
        self.assertFalse(RBACService.has_permission(self.db, user.id, "roles.assign"))

    def test_order_quantity_constraint(self):
        user = AuthService.register(self.db, "tester", "tester@example.com", "Tester", "StrongPass123")
        self.db.add(Order(
            user_id=user.id, order_type="buy",
            quantity=Decimal("0"), price_per_gram=Decimal("100")
        ))
        with self.assertRaises(Exception):
            self.db.commit()
        self.db.rollback()


if __name__ == "__main__":
    unittest.main()
