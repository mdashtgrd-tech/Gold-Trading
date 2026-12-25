import unittest
from sqlalchemy import create_engine, event, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from gold_trade.database.connection import Base
from gold_trade.models.users import User
from gold_trade.models.Wallet import Wallet
from gold_trade.models.Order import Order
from gold_trade.models.RBAC import Role, Permission, UserRole, RolePermission, AuditLog
from gold_trade.services.auth_service import AuthService, AuthError, RBACService
from gold_trade.services.trading_service import OrderService, AccountService, AuditService, UserService


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        @event.listens_for(self.engine, "connect")
        def fk(conn, _):
            conn.execute("PRAGMA foreign_keys=ON")
        Base.metadata.create_all(self.engine)
        self.db = sessionmaker(bind=self.engine, expire_on_commit=False)()
        self.customer = Role(name="customer", title="کاربر")
        self.admin = Role(name="admin", title="مدیر")
        self.db.add_all([self.customer, self.admin])
        self.db.flush()
        self.perms = {}
        codes = ["orders.create", "orders.read_own", "orders.cancel_own", "orders.read_all",
                 "orders.manage_all", "profile.update_own", "users.deactivate", "users.read", "users.create", "roles.assign", "audit_logs.read"]
        for code in codes:
            p = Permission(code=code, title=code)
            self.db.add(p); self.db.flush(); self.perms[code] = p
        for code in ["orders.create", "orders.read_own", "orders.cancel_own", "profile.update_own"]:
            self.db.add(RolePermission(role_id=self.customer.id, permission_id=self.perms[code].id))
        for code in codes:
            self.db.add(RolePermission(role_id=self.admin.id, permission_id=self.perms[code].id))
        self.db.commit()
        self.admin_user = self.make_user("admin1", "admin@example.com", self.admin)
        self.a = self.make_user("usera", "a@example.com", self.customer)
        self.b = self.make_user("userb", "b@example.com", self.customer)

    def make_user(self, username, email, role):
        u = User(username=username, email=email, full_name=username,
                 password_hash=AuthService.hash_password("StrongPass123"), role=role.name, is_active=True)
        self.db.add(u); self.db.flush()
        self.db.add(UserRole(user_id=u.id, role_id=role.id)); self.db.add(Wallet(user_id=u.id)); self.db.commit()
        return u

    def tearDown(self):
        self.db.close(); self.engine.dispose()

    def test_create_order_and_audit_without_wallet_movement(self):
        o = OrderService.create_order(self.db, self.a.id, "buy", "1.25", "7000000")
        self.assertEqual(o.status, "pending")
        self.assertEqual(self.db.get(Wallet, self.a.id).gold_balance, 0)
        self.assertTrue(self.db.scalar(select(AuditLog).where(AuditLog.action == "order.created")))

    def test_reject_invalid_order_values_and_type(self):
        for kind, qty, price in [("bad", 1, 10), ("buy", 0, 10), ("sell", 1, -1)]:
            with self.assertRaises(ValueError):
                OrderService.create_order(self.db, self.a.id, kind, qty, price)

    def test_customer_cannot_list_all_orders(self):
        with self.assertRaises(PermissionError):
            OrderService.list_all(self.db, self.a.id)

    def test_cross_user_cancel_is_denied(self):
        o = OrderService.create_order(self.db, self.b.id, "buy", 1, 100)
        with self.assertRaises(PermissionError):
            OrderService.cancel_own(self.db, self.a.id, o.id)
        self.assertEqual(self.db.get(Order, o.id).status, "pending")

    def test_owner_can_cancel_pending_order(self):
        o = OrderService.create_order(self.db, self.a.id, "sell", 1, 100)
        OrderService.cancel_own(self.db, self.a.id, o.id)
        self.assertEqual(self.db.get(Order, o.id).status, "cancelled")

    def test_completed_requires_atomic_settlement_and_is_blocked(self):
        o = OrderService.create_order(self.db, self.a.id, "buy", 1, 100)
        with self.assertRaises(ValueError):
            OrderService.set_admin_status(self.db, self.admin_user.id, o.id, "completed")

    def test_admin_can_reject_and_audit_order(self):
        o = OrderService.create_order(self.db, self.a.id, "buy", 1, 100)
        OrderService.set_admin_status(self.db, self.admin_user.id, o.id, "rejected")
        self.assertEqual(self.db.get(Order, o.id).status, "rejected")
        self.assertTrue(self.db.scalar(select(AuditLog).where(AuditLog.action == "order.rejected")))

    def test_profile_update_and_duplicate_email(self):
        AccountService.update_profile(self.db, self.a.id, "نام تازه", "new@example.com")
        self.assertEqual(self.db.get(User, self.a.id).full_name, "نام تازه")
        with self.assertRaises(ValueError):
            AccountService.update_profile(self.db, self.a.id, "نام", self.b.email)

    def test_customer_cannot_deactivate_other_user(self):
        with self.assertRaises(PermissionError):
            AccountService.set_active(self.db, self.a.id, self.b.id, False)

    def test_admin_cannot_deactivate_self(self):
        with self.assertRaises(ValueError):
            AccountService.set_active(self.db, self.admin_user.id, self.admin_user.id, False)

    def test_admin_deactivation_is_audited(self):
        AccountService.set_active(self.db, self.admin_user.id, self.b.id, False)
        self.assertFalse(RBACService.has_permission(self.db, self.b.id, "orders.create"))
        self.assertTrue(self.db.scalar(select(AuditLog).where(AuditLog.action == "user.activation_changed")))

    def test_audit_requires_permission(self):
        with self.assertRaises(PermissionError):
            AuditService.list_for_admin(self.db, self.a.id)
        AuditService.list_for_admin(self.db, self.admin_user.id)

    def test_user_listing_search_requires_admin_and_filters(self):
        found = UserService.list_for_admin(self.db, self.admin_user.id, search_text="usera")
        self.assertEqual([u.id for u in found], [self.a.id])
        with self.assertRaises(PermissionError):
            UserService.list_for_admin(self.db, self.a.id)

    def test_admin_can_create_customer_and_audit_event(self):
        created = UserService.create_by_admin(
            self.db, self.admin_user.id, "newcustomer", "newcustomer@example.com",
            "کاربر جدید", "StrongPass123"
        )
        self.assertEqual(created.role, "customer")
        self.assertIsNotNone(self.db.scalar(select(Wallet).where(Wallet.user_id == created.id)))
        self.assertTrue(self.db.scalar(select(AuditLog).where(
            AuditLog.action == "user.created", AuditLog.entity_id == created.id
        )))

    def test_admin_role_assignment_and_revocation_are_audited(self):
        support = Role(name="support", title="پشتیبان")
        self.db.add(support)
        self.db.commit()
        RBACService.assign_role(self.db, self.admin_user.id, self.a.id, support.id)
        self.assertIsNotNone(self.db.get(UserRole, (self.a.id, support.id)))
        RBACService.revoke_role(self.db, self.admin_user.id, self.a.id, support.id)
        self.assertIsNone(self.db.get(UserRole, (self.a.id, support.id)))
        actions = self.db.scalars(select(AuditLog.action)).all()
        self.assertIn("user.role_assigned", actions)
        self.assertIn("user.role_revoked", actions)

    def test_last_role_cannot_be_revoked(self):
        with self.assertRaises(AuthError):
            RBACService.revoke_role(self.db, self.admin_user.id, self.a.id, self.customer.id)


if __name__ == "__main__":
    unittest.main()
