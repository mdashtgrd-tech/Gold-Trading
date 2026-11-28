
import json
from decimal import Decimal
from urllib.request import Request, urlopen

from sqlalchemy import select, desc
from sqlalchemy.orm import Session

from gold_trade.models.GoldPrice import GoldPrice


API_URL = "https://nerkhara.com/api/v1/latest/gold-18k.json"


class GoldPriceService:

    @staticmethod
    def get_latest_price(db: Session):
        statement = (
            select(GoldPrice)
            .where(GoldPrice.is_active == True)
            .order_by(desc(GoldPrice.created_at))
            .limit(1)
        )

        return db.execute(statement).scalar_one_or_none()

    @staticmethod
    def get_price_history(db: Session, limit: int = 30):
        statement = (
            select(GoldPrice)
            .order_by(desc(GoldPrice.created_at))
            .limit(limit)
        )

        return db.execute(statement).scalars().all()

    @staticmethod
    def add_price(
        db: Session,
        price,
        source: str = "manual"
    ):
        new_price = GoldPrice(
            price_per_gram=Decimal(str(price)),
            source=source,
            is_active=True
        )

        db.add(new_price)
        db.commit()
        db.refresh(new_price)

        return new_price

    @staticmethod
    def get_online_price():

        request = Request(
            API_URL,
            headers={"User-Agent": "GoldTradingApp/1.0"}
        )

        with urlopen(request, timeout=20) as response:
            data = json.loads(
                response.read().decode("utf-8")
            )

        item = data["item"]

        if item["unit"] != "IRT":
            raise ValueError("واحد قیمت تومان نیست!")

        if item.get("stale"):
            raise ValueError("قیمت دریافتی قدیمی است!")

        price = Decimal(str(item["price"]))

        if price <= 0:
            raise ValueError("قیمت دریافتی معتبر نیست!")

        return price

    @staticmethod
    def sync_online_price(db: Session):

        online_price = GoldPriceService.get_online_price()

        latest = GoldPriceService.get_latest_price(db)

        if (
            latest is not None
            and latest.source == "nerkhara"
            and Decimal(str(latest.price_per_gram)) == online_price
        ):
            return latest, False

        saved_price = GoldPriceService.add_price(
            db=db,
            price=online_price,
            source="nerkhara"
        )

        return saved_price, True
