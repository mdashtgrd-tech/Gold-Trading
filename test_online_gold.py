
import json
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError

API_URL = "https://nerkhara.com/api/v1/latest/gold-18k.json"


def get_gold_price():

    request = Request(
        API_URL,
        headers={"User-Agent": "GoldTradingApp/1.0"}
    )

    with urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode("utf-8"))

    item = data["item"]

    if item["unit"] != "IRT":
        raise ValueError("واحد قیمت تومان نیست!")

    if item.get("stale"):
        raise ValueError("قیمت دریافتی قدیمی است!")

    price = item["price"]
    updated_at = item["updated_utc"]

    return price, updated_at


if __name__ == "__main__":

    try:
        price, updated_at = get_gold_price()

        print("اتصال به منبع قیمت موفق بود!")
        print("قیمت هر گرم طلای ۱۸ عیار:")

        print(f"{price:,.0f} تومان")

        print("زمان آخرین به‌روزرسانی:")
        print(updated_at)

    except HTTPError as error:
        print("خطای سرور:", error.code)

    except URLError as error:
        print("خطای اتصال اینترنت:", error.reason)

    except Exception as error:
        print("خطا:", error)

