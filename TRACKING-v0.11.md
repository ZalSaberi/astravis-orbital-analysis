# ASTRAVIS v0.11.0 — Pleiades Satellite Visualization

بسته افزایشی برای نسخه ۰٫۱۰٫۳. پوشه‌های `.git`، `.venv`، `data`، `output`، فونت‌های نصب‌شده و فایل قفل وابستگی‌ها را حفظ کنید. این بسته هیچ فونتی توزیع نمی‌کند و کتابخانه جدیدی نیاز ندارد. بنر و هسته قبلی تغییر نکرده‌اند.

## Run (Windows PowerShell)

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -p "test_tracking*.py" -v
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe tracking_demo.py --mode historical --hours 2
.\.venv\Scripts\python.exe astravis_app.py --smoke
.\.venv\Scripts\python.exe astravis_app.py --layout-audit
.\.venv\Scripts\python.exe astravis_app.py
```

در سناریوی تاریخی انتظار `TRACK_OK | 1 objects | 721 samples each | historical | SGP4 estimates` می‌رود. این مقدار تعداد نمونه است و نتیجه اجرای مستقل محاسبات در محیط ساخت نیست. فایل‌ها در `output/tracking/demo` ذخیره می‌شوند. هر اجرای GUI مسیر UUID جدا دارد.

## Workspace

در منوی **Satellite visualization**، ابتدا Historical ISS را انتخاب کرده و Build tracks را بزنید. 2D map و 3D globe از همان نمونه‌های محاسباتی استفاده می‌کنند. با Drag، نقشه را جابه‌جا یا کره را بچرخانید؛ با Wheel بزرگ‌نمایی و با Double click بازنشانی کنید. Skyplot جهت و ارتفاع هندسی نسبت به ایستگاه را نشان می‌دهد. Ground station… مختصات و حداقل زاویه ارتفاع را تغییر می‌دهد؛ پس از تغییر مجدداً Build tracks لازم است. Footprint حلقه هندسی تقریبی ماهواره انتخابی (یا اولین ماهواره) است، نه پوشش رادیویی. Play، سرعت پخش، Start و نوار زمان برای بازپخش هستند. Data مقادیر WGS84، سرعت GCRS، سمت و ارتفاع هندسی، فاصله مایل و epoch را نمایش می‌دهد.

### Online data / current UTC

در Satellite catalog فایل OMM/TLE عمومی را وارد کنید یا در صفحه جدید، Sync public catalog ID را برای یک شناسه عمومی (مثلاً ISS = 25544) اجرا کنید. هیچ درخواست خودکار یا retry وجود ندارد؛ همان fetch_log و محدودیت سراسری دو ساعته نسخه قبلی حفظ شده است. خطای دریافت را بررسی کنید و از تلاش پی‌درپی خودداری کنید. به‌روزرسانی کاتالوگ با Reload local catalog ممکن است. سپس Current UTC، رکوردها (۱ تا ۸)، و Build tracks را انتخاب کنید. Follow UTC از ساعت سیستم استفاده می‌کند؛ با پایان پنجره محاسبه، بازسازی لازم است. داده‌های دورتر از هفت روز نسبت به epoch برای این صفحه رد می‌شوند. حد هفت روز یک کنترل نرم‌افزاری است نه تضمین دقت؛ عناصر مداری جدیدتر و داده مرجع مستقل برای اعتبارسنجی لازم هستند.

Catalog replay از آخرین رکورد هر شناسه در تاریخ UTC واردشده استفاده می‌کند. برای بازپخش عناصر قدیمی دیگر، فایل مربوط را جداگانه مدیریت کنید؛ انتخاب تاریخچه رکوردها در این صفحه فعلاً وجود ندارد. Historical ISS از fixture مستند ۲۰۱۴ استفاده می‌کند و داده زنده نیست.

## Scientific limits

- 1–8 objects, 1/2/4/6 hours, 10 s samples; UI refresh 250 ms, no new propagation between samples. Current UTC is not telemetry; cached samples can be up to 10 seconds old within the window.
- 2D equirectangular map uses Natural Earth 1:110m. 3D is a CPU-rendered orthographic sphere with a rotating camera and surface occlusion, not a photorealistic globe or a full OpenGL renderer. Its track is Earth-fixed ITRS, not an inertial orbit. Surface and footprint use a spherical approximation. Lighting is decorative, not a physical day/night terminator.
- Skyplot uses SGP4 topocentric geometric angles (no atmosphere, terrain or link budget). Above-mask count refers to the current sample, not event-refined AOS/LOS. Exact pass windows remain in Pass Explorer.
- External STK/Orekit validation, network reachability, actual GUI/DPI and performance must be confirmed on the target PC.

## Tests

239 defined tests: 224 previous + 15 new. 202 dependency-independent tests passed in build environment, including 12 new. 31 Skyfield-dependent and 6 Qt-dependent tests require target environment. A full discovery attempt before final test additions failed due to missing Skyfield and skipped Qt; the filtered run did not silently count those as successes. No actual current-satellite fetch was attempted.

References: https://rhodesmill.org/skyfield/earth-satellites.html ; https://celestrak.org/usage-policy.php ; https://www.naturalearthdata.com/about/terms-of-use/
