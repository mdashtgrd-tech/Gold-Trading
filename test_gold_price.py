
from gold_trade.database.connection import SessionLocal
from gold_trade.services.gold_price_service import GoldPriceService


db = SessionLocal()

try:
    # ثبت یک قیمت آزمایشی
    new_price = GoldPriceService.add_price(
        db=db,
        price=7850000,
        source="manual"
    )

    print("قیمت با موفقیت ثبت شد:")
    print(new_price.price_per_gram)

    # دریافت آخرین قیمت
    latest = GoldPriceService.get_latest_price(db)

    print("آخرین قیمت:")
    print(latest.price_per_gram)

    # دریافت تاریخچه
    history = GoldPriceService.get_price_history(db)

    print("تعداد رکوردهای تاریخچه:", len(history))

finally:
    db.close()
