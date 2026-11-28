
from gold_trade.database.connection import SessionLocal
from gold_trade.services.gold_price_service import GoldPriceService

db = SessionLocal()

try:
    price, saved = GoldPriceService.sync_online_price(db)

    if saved:
        print("قیمت آنلاین در دیتابیس ذخیره شد.")
    else:
        print("قیمت تغییری نکرده؛ رکورد تکراری ذخیره نشد.")

    print("قیمت:", price.price_per_gram, "تومان")
    print("منبع:", price.source)

finally:
    db.close()
