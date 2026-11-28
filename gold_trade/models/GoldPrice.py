from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import Numeric, String, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from gold_trade.database.connection import Base


class GoldPrice(Base):
    __tablename__ = "gold_prices"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    price_per_gram: Mapped[Decimal] = mapped_column(
        Numeric(20, 2),
        nullable=False
    )

    source: Mapped[str] = mapped_column(
        String(50),
        default="manual",
        nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )