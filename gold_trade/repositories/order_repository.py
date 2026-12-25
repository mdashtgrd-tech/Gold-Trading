from sqlalchemy import select
from sqlalchemy.orm import Session

from gold_trade.models.Order import Order


class OrderRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_for_user(self, order_id: int, user_id: int):
        return self.db.scalar(
            select(Order).where(Order.id == order_id, Order.user_id == user_id)
        )

    def list_for_user(self, user_id: int, limit: int = 100):
        statement = (
            select(Order)
            .where(Order.user_id == user_id)
            .order_by(Order.created_at.desc())
            .limit(max(1, min(limit, 500)))
        )
        return self.db.scalars(statement).all()

    def list_all(self, limit: int = 100):
        statement = select(Order).order_by(Order.created_at.desc()).limit(max(1, min(limit, 500)))
        return self.db.scalars(statement).all()
