# سامانه معاملات طلا

پروژه دسکتاپ دانشگاهی برای نمایش قیمت طلای ۱۸ عیار، کیف پول و سفارش‌های خرید و فروش با Python، PySide6، SQLAlchemy و SQLite.

## وضعیت تکلیف

مستندات طراحی در پوشه docs قرار دارند:
- [طراحی پایگاه داده](docs/DATABASE-DESIGN.md)
- [ماتریس نقش و مجوز](docs/role-permission-matrix.md)
- [مسیرهای کاربر و مدیر](docs/user-journey.md)
- [مشخصات داشبوردها](docs/dashboard-specification.md)
- [برنامه آزمون](docs/test-plan.md)
- [دستورالعمل توسعه](AGENTS.md)
- [گزارش وضعیت آزمون](TEST-REPORT.md)

## نصب

Python 3.11 یا نسخه سازگار نصب کنید:

~~~bash
python -m venv .venv
~~~

Windows:
~~~powershell
.venv\Scripts\Activate.ps1
~~~

Linux/macOS:
~~~bash
source .venv/bin/activate
~~~

وابستگی‌ها:
~~~bash
python -m pip install -r requirements.txt
~~~

## ساخت دیتابیس

~~~bash
python create_tables.py
~~~

این فرمان جدول‌های فعلی و RBAC را ایجاد می‌کند و نقش‌ها و مجوزهای پایه را seed می‌کند. این فرمان جدول‌های موجود را حذف نمی‌کند. برای تغییر schema دیتابیس موجود، پیش از اجرا نسخه پشتیبان تهیه کنید.

## ایجاد مدیر اولیه

~~~bash
python create_admin.py
~~~

این فرمان فقط زمانی مدیر اولیه ایجاد می‌کند که هنوز هیچ حسابی با نقش admin وجود نداشته باشد. رمز عبور به‌صورت مخفی دریافت و هش می‌شود.

## اجرای برنامه

~~~bash
python -m gold_trade.ui.main
~~~

## آزمون

~~~bash
python -m unittest discover -s tests -v
~~~

تست‌ها از SQLite موقت استفاده می‌کنند و نباید دیتابیس واقعی برنامه را تغییر دهند.

## معماری

- UI: `gold_trade/ui`
- Services: `gold_trade/services`
- Repositories: `gold_trade/repositories`
- Models: `gold_trade/models`
- Database: `gold_trade/database`

## نکته مهم درباره وضعیت پیاده‌سازی

این شاخه شامل مدل‌های RBAC، سرویس پایه احراز هویت/مجوزدهی، راه‌اندازی دیتابیس، Repositoryهای اولیه و تست‌های پایه است. اتصال کامل این سرویس‌ها به همه صفحات UI و تکمیل گردش مالی سفارش هنوز نیازمند توسعه و آزمون بیشتر است. داشبورد موجود پیش از این تغییرات نمونه‌هایی از موجودی و معاملات ثابت داشت؛ تا جایگزینی آن‌ها با داده واقعی، نباید این موارد به‌عنوان اطلاعات عملیاتی تلقی شوند.

## شاخه تحویل

تغییرات تکلیف روی شاخه `mohammad_hw2` نگهداری می‌شوند؛ شاخه `master` مستقل باقی می‌ماند.
