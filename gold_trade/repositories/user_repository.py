from sqlalchemy import select
from sqlalchemy.orm import Session

from gold_trade.models.users import User


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int):
        return self.db.get(User, user_id)

    def get_by_username(self, username: str):
        return self.db.scalar(select(User).where(User.username == username))

    def search(self, text: str = "", active_only: bool = False, limit: int = 100):
        statement = select(User).order_by(User.created_at.desc()).limit(max(1, min(limit, 500)))
        if active_only:
            statement = statement.where(User.is_active.is_(True))
        if text.strip():
            term = f"%{text.strip()}%"
            statement = statement.where(
                User.username.ilike(term)
                | User.email.ilike(term)
                | User.full_name.ilike(term)
            )
        return self.db.scalars(statement).all()
