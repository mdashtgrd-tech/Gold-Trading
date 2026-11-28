
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    ForeignKey,
    Numeric,
    DateTime,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from gold_trade.database.connection import Base


class Wallet(Base):
    __tablename__ = "wallets"

    __table_args__ = (
        CheckConstraint(
            "gold_balance >= 0",
            name="check_gold_balance"
        ),
        CheckConstraint(
            "toman_balance >= 0",
            name="check_toman_balance"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        unique=True,
        nullable=False
    )

    gold_balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 6),
        default=Decimal("0"),
        nullable=False
    )

    toman_balance: Mapped[Decimal] = mapped_column(
        Numeric(20, 2),
        default=Decimal("0"),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

