
from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import (
    ForeignKey,
    Numeric,
    DateTime,
    String,
    CheckConstraint
)
from sqlalchemy.orm import Mapped, mapped_column

from gold_trade.database.connection import Base


class Order(Base):
    __tablename__ = "orders"

    __table_args__ = (
        CheckConstraint(
            "quantity > 0",
            name="check_order_quantity"
        ),
        CheckConstraint(
            "price_per_gram > 0",
            name="check_order_price"
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False
    )

    order_type: Mapped[str] = mapped_column(
        String(10),
        nullable=False
    )

    quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 6),
        nullable=False
    )

    price_per_gram: Mapped[Decimal] = mapped_column(
        Numeric(20, 2),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

