# MovieNight 🎬

<div dir="rtl">

**Movie & TV Series Explorer**: سامانه‌ی تحت وب برای جست‌وجو و مدیریت فیلم و سریال با Python و Flask. رابط کاربری فارسی و راست‌به‌چپ است.

## امکانات

- دریافت اطلاعات فیلم و سریال از OMDb
- فیلتر بر اساس نوع، ژانر، بازه‌ی سال و حداقل امتیاز
- مرتب‌سازی بر اساس امتیاز، سال و عنوان
- ثبت‌نام و ورود، با رمز هش‌شده و محافظت CSRF
- سه فهرست شخصی: علاقه‌مندی‌ها، برای تماشای بعدی و تماشا‌شده‌ها
- گزارش تعداد عنوان‌های هر فهرست
- طراحی واکنش‌گرا برای موبایل و دسکتاپ

## نصب و اجرا

</div>

```powershell
git clone https://github.com/athenasali/movie-explorer.git
cd movie-explorer
python -m pip install -r requirements.txt
copy .env.example .env
python preview.py
```

<div dir="rtl">

کلید رایگان را از [OMDb](https://www.omdbapi.com/apikey.aspx) بگیر و در فایل `.env` جلوی `OMDB_API_KEY=` بنویس. بدون کلید، سایت با چند عنوان نمونه کار می‌کند.

آدرس سایت: <http://127.0.0.1:5000>

## تست‌ها

</div>

```powershell
python -m unittest
```

<div dir="rtl">

## صفحات

| صفحه | آدرس |
|---|---|
| خانه | `/` |
| کشف فیلم و سریال | `/movies/search` |
| جزئیات | `/movies/<id>` |
| پیشنهادها | `/movies/recommendations` |
| فهرست‌ها | `/lists/favorites` ، `/lists/watchlist` ، `/lists/watched` |
| گزارش‌ها | `/dashboard/reports` |
| حساب کاربری | `/account/profile` ، `/account/register` ، `/account/login` |

## ساختار پروژه

</div>

```text
preview.py                 اجرای برنامه و مسیرها
app/
  accounts.py              حساب کاربری و فهرست‌های شخصی
  db.py                    جدول‌های SQLite
  services/
    omdb_service.py        ارتباط با OMDb
    filters.py             فیلتر و مرتب‌سازی
  templates/               قالب‌های صفحه‌ها
  static/                  CSS و JavaScript
tests/                     تست‌ها
```

<div dir="rtl">

## منطق فیلتر و مرتب‌سازی

- **ورودی:** فهرست عنوان‌ها و پارامترهای آدرس
- **خروجی:** فهرست فیلترشده و مرتب‌شده
- **فیلتر:** هر عنوان باید همه‌ی شرط‌های انتخاب‌شده را داشته باشد
- **مرتب‌سازی:** با `sorted` پایتون (پایدار، O(n log n))؛ عنوان بدون سال یا امتیاز آخر می‌آید
- **محدودیت:** وقتی نتایج OMDb چند صفحه است، فیلتر روی همان صفحه اعمال می‌شود

## هنوز پیاده نشده

- امتیاز شخصی
- الگوریتم پیشنهاددهی (صفحه‌ی پیشنهادها فعلاً فهرست ویترین را نشان می‌دهد)
- نمودارهای گزارش

</div>
