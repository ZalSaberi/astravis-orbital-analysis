# ASTRAVIS v0.10.3 — Pleiades UI polish

See [UI-POLISH-v0.10.3.md](UI-POLISH-v0.10.3.md) for the UI-only patch, checks and release commands.

# ASTRAVIS v0.10.2 — Pleiades Product Overhaul

See [UX-UPDATE-v0.10.2.md](UX-UPDATE-v0.10.2.md) for installation, font setup, independent run archives, prediction workflow, testing and known limitations. Launch `python astravis_app.py`.

# ASTRAVIS v0.9 — Experimental Machine Learning Engine

## راهنمای نسخه ۰٫۹
چهار فایل جدید `ml_engine.py`، `ml_demo.py`، `tests/test_ml_engine.py` و `tests/test_ml_orbit.py` اضافه شده‌اند. `requirements.txt` و این راهنما به‌روز شده‌اند. سایر فایل‌های نسخه ۰٫۸ بدون تغییر حفظ شده‌اند. پوشه‌های `.git`، `.venv`، `data` و فایل‌های `.gitignore` و `requirements-lock.txt` را حذف نکنید.

### طراحی علمی و دامنه
- آزمایش آموزشی آفلاین برای تخمین درصد پوشش هندسی شبیه‌سازی‌شده؛ نه پیش‌بینی موقعیت واقعی، دسترسی ارتباطی، بهینه‌سازی منظومه یا جایگزینی SGP4. معیارهای رسمی ۳۰ ثانیه و ۱۰ ثانیه به موتور فیزیکی مربوط‌اند و از این مدل نتیجه‌گیری نمی‌شوند.
- ۱۰۰ خانواده فرضی، هر کدام سه آستانه ۵، ۱۰ و ۲۰ درجه، در مجموع ۳۰۰ سناریو؛ هر خانواده یک ترکیب ثابت از ارتفاع اسمی، میل، عرض جغرافیایی، تعداد و فاز دارد. ارتفاع اسمی ۴۵۰ تا ۷۵۰ کیلومتر، میل ۴۰ تا ۷۰ درجه، عرض جغرافیایی منفی ۶۰ تا مثبت ۶۰ درجه، تعداد ۶، ۹، ۱۲، ۱۵ یا ۱۸ و فاز نسبی صفر تا یک. این مقادیر صرفاً دامنه یک آزمایش آموزشی هستند.
- طول جغرافیایی و ارتفاع ایستگاه، سه صفحه مداری، تاریخ تاریخی ISS، و بازه ۲۴ ساعت ثابت‌اند. برچسب هر ردیف درصد پوشش اجتماع پنجره‌های دسترسی از موتور `batch.analyze_batch` و عناصر فرضی `sensitivity.fictional_elements` است. نمونه واقعی ماهواره یا داده مشاهده‌ای نیست.
- تقسیم گروهی ۸۰/۲۰ با seed=42؛ همه ردیف‌های یک خانواده در یک طرف تقسیم قرار می‌گیرند. برای ۳۰۰ ردیف، ۲۴۰ ردیف آموزش و ۶۰ ردیف آزمون. برای اجرای کوچک ۳۶ ردیف، ۲۷ آموزش و ۹ آزمون. هیچ تنظیم ابرپارامتری بر اساس آزمون انجام نمی‌شود. این یک holdout ثابت است، نه اعتبارسنجی روی تاریخ‌ها یا منظومه‌های واقعی دیگر.
- سه مدل: میانگین آموزش، رگرسیون خطی، و Random Forest با ۱۰۰ درخت، حداقل دو نمونه در برگ، seed ثابت و یک پردازشگر. پیش‌بینی هر مدل به ۰ تا ۱۰۰ محدود می‌شود و تعداد موارد محدودشده ثبت می‌شود. MAE و RMSE بر حسب واحد درصد، R² بدون واحد و زمان fit و پیش‌بینی دسته‌ای گزارش می‌شوند. R² برای برچسب ثابت null است. زمان میانگین هر ردیف از زمان دسته محاسبه می‌شود، نه اندازه‌گیری مستقل تک‌درخواست.
- اگر جنگل تصادفی MAE کمتری از هر دو خط پایه داشته باشد، وضعیت `EXPERIMENTAL_RF_BETTER`، وگرنه `EXPERIMENTAL_RF_NOT_BETTER` است. هیچ‌کدام پذیرش رسمی یا تضمین تعمیم نیست. نتیجه منفی نیز نتیجه علمی معتبر آزمایش است. اجرای کوچک همیشه `SMOKE_ONLY` است. اهمیت ویژگی جنگل به معنای علیت نیست.
- فایل CSV و مشخصات داده همراه SHA-256 برای تشخیص تغییر تصادفی و بازتولید طرح نگهداری می‌شوند؛ هش اثبات منشأ مستقل برچسب نیست. مدل در حافظه آموزش داده می‌شود و پیش‌بینی داده آزمون ثبت می‌شود؛ عمداً فایل pickle/joblib و رابط پیش‌بینی عملیاتی جداگانه اضافه نشده است.

### اجرا (PowerShell)
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -c requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe ml_demo.py --mode smoke
.\.venv\Scripts\python.exe ml_demo.py --mode full
Get-Content output\ml\full\metrics.json
Get-Content output\ml\full\predictions.csv -TotalCount 6
```
اگر نصب با نسخه‌های قفل‌شده تعارض داشت، خروجی خطا را بررسی کنید؛ فایل قفل را پیش از موفقیت آزمون‌ها تغییر ندهید. برای استفاده دوباره از داده تولیدشده: `python ml_demo.py --mode full --reuse` (با مفسر محیط مجازی). فایل‌های هر حالت در `output/ml/smoke/` یا `output/ml/full/` قرار می‌گیرند: `dataset.csv`، `dataset.meta.json`، `metrics.json`، `predictions.csv`. اجرای مجدد همان حالت خروجی را بازنویسی می‌کند.

### وضعیت آزمون‌ها
۱۶۸ آزمون تعریف شده (۱۴۹ قبلی و ۱۹ جدید). ۱۴۰ آزمون مستقل (۱۲۳ قبلی و ۱۷ جدید) در محیط ساخت با Python 3.13، NumPy 2.3.5، SciPy 1.17.0 و Scikit-learn 1.8.0 موفق شدند. ۲۸ آزمون وابسته به Skyfield (۲۶ قبلی و ۲ جدید) در محیط ساخت اجرا نشده‌اند. برای بررسی خط لوله ML در تست مستقل از برچسب مصنوعی دست‌ساز استفاده شده که نتیجه علمی شبیه‌سازی نیست و داده آن منتشر نشده است. هیچ عدد عملکرد مدل روی داده فیزیکی هنوز اندازه‌گیری نشده است. اعتبارسنجی مستقل STK/Orekit نیز جداگانه در انتظار اجرای واقعی است.

### انتشار پس از موفقیت تست و دموها
```powershell
.\.venv\Scripts\python.exe -m pip freeze | Set-Content -Encoding ascii requirements-lock.txt
git status --short
git add README.md requirements.txt requirements-lock.txt ml_engine.py ml_demo.py tests/test_ml_engine.py tests/test_ml_orbit.py
git diff --cached --stat
git commit -m "feat: add experimental grouped coverage regression and ML evaluation"
git push origin main
git tag -a v0.9.0 -m "ASTRAVIS v0.9.0 - Experimental machine learning engine"
git push origin v0.9.0
git status
```
خروجی‌های محلی و محیط مجازی را به مخزن اضافه نکنید. اگر مدل جنگل از خطوط پایه بهتر نبود، وضعیت واقعی را حفظ کنید؛ انتشار ابزار ارزیابی به بهتر بودن جنگل وابسته نیست.

---
## آرشیو راهنماهای نسخه‌های قبلی (نتایج تاریخی)

# ASTRAVIS v0.7 — Constellation & Sensitivity Analysis

## راهنمای نسخه ۰٫۷
چهار فایل جدید `sensitivity.py`، `sensitivity_demo.py`، `tests/test_sensitivity.py` و `tests/test_sensitivity_orbit.py` اضافه شده‌اند. همه کدها و وابستگی‌های نسخه ۰٫۶ بدون تغییر حفظ شده‌اند. پوشه‌های `.git`، `.venv`، `data` و فایل‌های `.gitignore` و `requirements-lock.txt` را حذف نکنید.

### آزمایش علمی
آزمایش آفلاین، با داده‌های کاملاً فرضی و تاریخ مرجع نمونه تاریخی ISS، برای آموزش و تحلیل هندسی غیرعملیاتی است. ماهواره‌های فرضی به صورت رکوردهای OMM تولید می‌شوند؛ شناسه‌های محلی آنها به معنی شناسه واقعی کاتالوگ نیست و نباید وارد کاتالوگ واقعی شوند. ارتفاع اسمی با تقریب کپلری به حرکت متوسط تبدیل می‌شود؛ ارتفاع لحظه‌ای SGP4 الزاماً برابر آن نیست. مدارهای متوسط دایروی، صفحات با فاصله زاویه‌ای برابر و BSTAR صفر فرض شده‌اند. سناریوی پایه ۱۲ ماهواره، سه صفحه، ارتفاع اسمی ۶۰۰ کیلومتر، میل ۵۵ درجه، اختلاف فاز صفحات مجاور ۰٫۵ فاصله زاویه‌ای درون صفحه، آستانه ارتفاع ۱۰ درجه است.

روش OFAT هر بار تنها یک پارامتر را تغییر می‌دهد: ارتفاع ۴۵۰ و ۷۵۰ کیلومتر؛ میل ۴۰ و ۷۰ درجه؛ تعداد ۶ و ۱۸؛ اختلاف فاز ۰ و ۱؛ آستانه ارتفاع ۵ و ۲۰ درجه. تعداد صفحات ثابت است و با تغییر تعداد، فاصله زاویه‌ای ماهواره‌های درون صفحه نیز تغییر می‌کند. این آزمایش طراحی بهینه منظومه، بهینه‌سازی خودکار یا برنامه‌ریزی مانور نیست. نتایج به سناریوی پایه و زمان و مکان نمونه وابسته‌اند و تعمیم کلی به همه مدارها یا دسترسی ارتباطی واقعی ندارند. اثر متقابل عوامل اندازه‌گیری نمی‌شود.

### اجرا (PowerShell)
```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe sensitivity_demo.py --hours 6 --factor mask_deg
.\.venv\Scripts\python.exe sensitivity_demo.py --hours 24
Get-Content output\sensitivity_all_24h.csv -TotalCount 6
```
سه سناریو برای آزمون آستانه و یازده سناریو برای آزمایش کامل انتظار می‌رود. نتیجه پایه در هر فایل اختلاف صفر دارد؛ افزایش آستانه در شرایط یکسان نباید پوشش هندسی را افزایش دهد (با تلورانس عددی). تغییر درصد پوشش بر حسب واحد درصد (percentage points) گزارش می‌شود. در CLI بازه ۶، ۱۲ یا ۲۴ ساعت و عامل آزمایش قابل انتخاب است؛ ایستگاه و تاریخ نمونه ثابت‌اند. خروجی CSV و JSON در `output/` با نام شامل عامل و ساعات قرار می‌گیرند و اجرای مجدد همان سناریو آن‌ها را بازنویسی می‌کند. زمان اجرا و مقادیر واقعی پوشش تاریخی هنوز در محیط ساخت اندازه‌گیری نشده‌اند.

### وضعیت آزمون‌ها
۱۲۵ آزمون تعریف شده (۱۰۸ پیشین و ۱۷ جدید). ۱۰۰ آزمون مستقل (۸۶ پیشین و ۱۴ جدید) در محیط ساخت موفق شدند. ۲۵ آزمون وابسته به Skyfield (۲۲ پیشین و ۳ جدید) در محیط ساخت اجرا نشده‌اند، زیرا Skyfield در این محیط نصب نیست. آزمون‌های مستقل شامل اعتبار ورودی، فاصله صفحات، فاز، رابطه کپلر، بازتولیدپذیری، جداسازی عوامل، بررسی گزارش و اختلاف‌ها و جلوگیری از پذیرش دسته ناقص هستند. آزمون‌های علمی جدید شامل مقایسه با هسته قبلی، کنترل یکنواختی نسبت به آستانه و حدود خروجی آزمایش کامل هستند. این آزمون‌ها جای اعتبارسنجی مستقل STK/Orekit را نمی‌گیرند.

### انتشار پس از موفقیت آزمون‌ها و دموها
```powershell
git status --short
git add README.md sensitivity.py sensitivity_demo.py tests/test_sensitivity.py tests/test_sensitivity_orbit.py
git diff --cached --stat
git commit -m "feat: add fictional constellation sensitivity experiments"
git push origin main
git tag -a v0.7.0 -m "ASTRAVIS v0.7.0 - Constellation sensitivity analysis"
git push origin v0.7.0
git status
```
قبل از ثبت نسخه ۰٫۷، مطمئن شوید نسخه ۰٫۶ و تگ آن قبلاً منتشر شده‌اند. اگر منتشر نشده‌اند، ابتدا تغییرات نسخه ۰٫۶ را جداگانه طبق راهنمای همان نسخه ثبت کنید؛ تگ نسخه قدیمی را روی کامیت جدید نگذارید.

---

## آرشیو نسخه ۰٫۶ و قبل (گزارش‌ها تاریخی‌اند)

# ASTRAVIS v0.6 — Orbital Dynamics & J2 Engine

## راهنمای نسخه ۰٫۶
چهار فایل جدید (`dynamics.py`، `dynamics_demo.py`، `tests/test_dynamics.py`، `tests/test_dynamics_orbit.py`) اضافه شدند؛ کد نسخه‌های پیشین تغییر نکرده است. فقط `requirements.txt` و مستندات به‌روزرسانی شده‌اند. پوشه‌های `.git`، `.venv`، `data` و فایل‌های `.gitignore` و `requirements-lock.txt` را حفظ کنید.

در PowerShell از مفسر محیط مجازی پروژه استفاده کنید. برای نصب SciPy بدون تغییر نسخه‌های قبلاً آزموده‌شده، فایل قفل قبلی را به عنوان constraint بدهید. اگر نصب تعارض نسخه داشت، آن را نادیده نگیرید و خروجی خطا را بررسی کنید.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt -c requirements-lock.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe demo.py
.\.venv\Scripts\python.exe dynamics_demo.py --hours 2 --step 60
.\.venv\Scripts\python.exe dynamics_demo.py --hours 6 --step 60
Get-Content output\dynamics_comparison.csv -TotalCount 6
```

معیار نسخه حاضر: ۱۰۸ آزمون (۹۳ قبلی و ۱۵ جدید). ۸۶ آزمون مستقل (۷۴ قبلی و ۱۲ جدید) در محیط ساخت با Python 3.13، NumPy 2.3.5 و SciPy 1.17.0 موفق شدند. ۲۲ آزمون وابسته به Skyfield (۱۹ قبلی، ۳ جدید) در محیط ساخت اجرا نشده‌اند؛ سناریوهای تاریخی کامل نیز هنوز اجرا نشده‌اند. نسخه ۰٫۵ طبق گزارش کاربر ۹۳ تست موفق داشته و روی GitHub منتشر شده است. در صورت موفقیت، فایل قفل وابستگی‌ها را پس از آزمون‌ها به‌روز کنید.

### امکانات و حدود دامنه
- حل معادلات حرکت دو جسمی و مدل گرانش J2 با `scipy.integrate.solve_ivp` و روش DOP853، با گام داخلی تطبیقی، `rtol=1e-10` و `atol=1e-11` و حداکثر گام داخلی ۱۲۰ ثانیه. `--step` فاصله نمونه‌های خروجی است.
- واحدها km و s، زمان UTC، چارچوب غیرچرخان GCRS. محور تقارن J2 برای سادگی با محور ثابت z در GCRS منطبق فرض شده است؛ این تقریب مدل میدان گرانش دقیق زمین نیست.
- بردار حالت اولیه هر دو مدل مستقیماً از خروجی SGP4 در همان زمان و همان چارچوب گرفته می‌شود، نه از تبدیل مستقیم عناصر متوسط TLE به عناصر لحظه‌ای.
- مقایسه فاصله سه‌بعدی و اختلاف سرعت با SGP4 در زمان‌های یکسان؛ این مقادیر اختلاف مدل‌اند، نه خطای نسبت به واقعیت. برتری J2 نسبت به مدل دو جسمی در همه نمونه‌ها تضمین نمی‌شود.
- کنترل بقای انرژی مدل، تکانه زاویه‌ای کامل در دو جسمی و فقط مؤلفه محوری در J2. تست مدار دایروی تحلیلی، گرادیان پتانسیل، شتاب استوایی و قطبی، برخورد با کره تقریبی زمین، ورودی‌ها و خروجی CSV.
- محدودیت تحلیل ۲۴ ساعت و ۱۰۰۰۱ نمونه، بدون مانور، درگ جوی، فشار تابشی، گرانش اجرام ثالث و هارمونیک‌های بالاتر. برخورد با کره شعاع استوایی به معنی توقف محاسبه است؛ مدل برخورد دقیق با بیضوی زمین یا جو نیست.
- تبدیل نقاط به WGS84 با Skyfield. نمونه اجرای CLI صرفاً ISS تاریخی است. این آزمون‌ها اعتبارسنجی مستقل STK/Orekit یا تضمین دقت واقعی مدار و دسترسی نیستند.

### خروجی‌ها (در output/)
`two_body_track.csv`، `j2_track.csv`، `sgp4_track.csv`، `dynamics_comparison.csv`.
فایل‌های مسیر زمینی شامل زمان، عرض، طول و ارتفاع WGS84 هستند. فایل مقایسه اختلاف اندازه بردار موقعیت (km) و سرعت (km/s) هر مدل نسبت به SGP4 را دارد. در سناریوی ۲ ساعت با گام ۶۰ ثانیه، ۱۲۱ نمونه، و در سناریوی ۶ ساعت، ۳۶۱ نمونه انتظار می‌رود. اختلاف اولیه هر دو مدل باید صفر باشد. فایل‌های هم‌نام با اجرای جدید بازنویسی می‌شوند. مقادیر اختلاف پایانی تاریخی هنوز در محیط ساخت تعیین نشده‌اند.

### انتشار بعد از موفقیت همه آزمون‌ها
```powershell
.\.venv\Scripts\python.exe -m pip freeze | Set-Content -Encoding ascii requirements-lock.txt
git status --short
git add README.md requirements.txt requirements-lock.txt dynamics.py dynamics_demo.py tests/test_dynamics.py tests/test_dynamics_orbit.py
git diff --cached --stat
git commit -m "feat: add two-body and J2 numerical orbit dynamics"
git push origin main
git tag -a v0.6.0 -m "ASTRAVIS v0.6.0 - Orbital dynamics and J2 engine"
git push origin v0.6.0
git status
```

مراجع: https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html و https://rhodesmill.org/skyfield/api-position.html و https://rhodesmill.org/skyfield/coordinates.html

---

## آرشیو نسخه ۰٫۵ و نسخه‌های قبل (گزارش‌ها تاریخی‌اند)

# ASTRAVIS v0.5 — Coverage Analysis Engine

## راهنمای نسخه ۰٫۵
چهار فایل جدید (`coverage_analysis.py`، `coverage_demo.py`، `tests/test_coverage_analysis.py`، `tests/test_coverage_orbit.py`) اضافه شده‌اند. فایل‌های کد قبلی بدون تغییر باقی مانده‌اند. وابستگی جدیدی لازم نیست. پوشه‌های `.venv`، `.git`، `data` و فایل‌های محلی `.gitignore` و `requirements-lock.txt` را حفظ کنید.

```powershell
python -m unittest discover -s tests -v
python demo.py
python coverage_demo.py --count 10 --rows 4 --cols 4
```

معیار نسخه حاضر: ۹۳ تست (۷۲ قبلی و ۲۱ جدید). ۷۴ تست مستقل در محیط ساخت موفق شده‌اند. ۱۹ تست وابسته به Skyfield و اجرای واقعی نمونه جدید در محیط ساخت انجام نشده‌اند؛ لازم است روی سیستم کاربر اجرا شوند. تست‌های نسخه ۰٫۴ طبق گزارش کاربر ۷۲/۷۲ موفق بوده‌اند. بیشینه زمان پنج اجرای آزمون فرضی ۵۰ ماهواره ۰٫۴۰۰ ثانیه و زمان آزمون فرضی ۱۰۰ ماهواره در ۷ روز ۲٫۸۸۱ ثانیه بود. این اعداد پذیرش رسمی RFP نیستند.

### امکانات و حدود دامنه
- `summarize`: پوشش زمانی، وقفه‌ها، انتظار تا اولین دسترسی، تعداد ماهواره‌های یکتا در دید، پوشش با حداقل N ماهواره، میانگین مدت گذر، خط زمانی دقیق بر اساس رخدادهای ورودی. بازه‌ها نیمه‌باز [start,end) هستند. در نبود گذر، انتظار تا دسترسی `None` است و میانگین مدت گذر صفر گزارش می‌شود. در نبود وقفه، میانگین/بیشینه وقفه صفر است.
- `compare_sites`: مقایسه هندسی ایستگاه‌ها با سناریوی مشترک؛ از رتبه‌بندی کیفیت لینک خودداری می‌شود.
- `polygon_grid` و `analyze_region`: نمونه‌برداری مرکز سلول برای چندضلعی ساده، بدون حفره و بدون عبور از نصف‌النهار ۱۸۰ درجه یا قطب؛ حداکثر ۱۰۰ سلول. وزن متناسب با مساحت کروی سلول کامل است؛ مرز چندضلعی تقریب زده می‌شود و پوشش هم‌زمان تمام نقاط نمونه به معنای پوشش قطعی کل منطقه نیست. شبکه متراکم‌تر می‌تواند نتیجه را تغییر دهد. ارتفاع زمینی در سناریو ثابت است.
- نمونه اجرای آفلاین صرفاً تاریخی و فرضی است. خروجی SVG یک شبکه رنگی بدون نقشه پایه یا اینترنت است، نه نقشه عملیاتی. هیچ نتیجه‌ای تضمین ارتباط مخابراتی نیست. داده‌های واقعی، اعتبارسنجی مستقل و مدل لینک در این مرحله تأیید نشده‌اند.

### خروجی‌ها (در output/)
`coverage_sites.csv`، `coverage_region.csv`، `coverage_timeline.csv`، `coverage_gaps.csv`، `coverage_heatmap.svg`، `coverage_report.json`.
خط زمانی و وقفه‌ها مربوط به ایستگاه Reference A هستند. نام فایل‌های خروجی ثابت است و با اجرای مجدد بازنویسی می‌شوند. در مثال ۱۰ ماهواره و شبکه ۴×۴ مستطیلی، ۱۶ نقطه نمونه انتظار می‌رود. برای نمونه تاریخی ISS با آستانه ۳۰ درجه، دو گذر با مجموع حدود ۳۴۴٫۶ ثانیه وجود دارد.

### انتشار پس از موفقیت تست‌ها
```powershell
git status --short
git add README.md coverage_analysis.py coverage_demo.py tests/test_coverage_analysis.py tests/test_coverage_orbit.py
git diff --cached --stat
git commit -m "feat: add geometric coverage analysis and regional sampling"
git push origin main
git tag -a v0.5.0 -m "ASTRAVIS v0.5.0 - Coverage analysis engine"
git push origin v0.5.0
```
فایل‌های تولیدشده، محیط مجازی و دیتابیس محلی نباید منتشر شوند. هشدار سازگاری NumPy/Skyfield نسخه قبل همچنان ممکن است رخ دهد؛ وابستگی‌های آزموده‌شده محلی را تغییر نداده‌ایم.

---

## آرشیو مستندات نسخه‌های پیشین

# ASTRAVIS v0.3 — Orbital Analysis

## راهنمای اجرای نسخه ۰٫۳
فایل‌های این بسته را در پوشه Codes جایگزین کنید. پوشه‌های `.venv` و `data` را حفظ کنید. وابستگی جدیدی اضافه نشده است. در PowerShell با محیط مجازی فعال:

```powershell
python -m unittest discover -s tests -v
python demo.py
python orbit_demo.py
```

معیار پذیرش این مرحله: ۵۷ تست موفق (۴۱ قبلی + ۱۰ مستقل جدید + ۶ وابسته به Skyfield). در محیط ساخت ۴۴ تست مستقل موفق شدند؛ ۱۳ تست وابسته به Skyfield در محیط ساخت اجرا نشده‌اند. نسخه ۰٫۲ روی سیستم کاربر ۴۱ تست موفق داشته است. اجرای ۵۷ تست روی نسخه ۰٫۳ هنوز تأیید نشده است.

## خروجی مرجع نسخه ۰٫۳
برای داده تاریخی ISS در ۲۳ ژانویه ۲۰۱۴، ساعت ۱۱:۱۸:۰۷ UTC:
- Inclination: 51.6498 deg
- Eccentricity: 0.0003572
- Period: 92.914 min
- Approx. semi-major axis: 6795.403 km
- Approx. perigee/apogee (equatorial radius proxy): 414.838 / 419.693 km
- GCRS position reference (Skyfield docs): -3918.877, -1887.648, 5209.088 km
- Latitude reference: 50.24372 deg; Longitude reference: -86.38981 deg (approximately)
- CSV: output/historical_ground_track.csv (121 samples over 2 hours, inclusive endpoints)

مقادیر عناصر و روابط تقریبی در تست‌های مستقل بررسی شده‌اند. مقادیر موقعیت و مختصات جغرافیایی مرجع مستندات Skyfield هستند و هنوز خروجی اجرای این نسخه در محیط سازنده نیستند.

## فایل‌های اضافه‌شده
- orbital_analysis.py: استخراج عناصر متوسط TLE و OMM، تقریب دوره و نیم‌محور بزرگ و اوج/حضیض، بردارهای حالت GCRS/ITRS/TEME، نمونه‌برداری مسیر زمینی با مختصات WGS84، خروجی CSV.
- orbit_demo.py: فقط سناریوی تاریخی ثابت.
- tests/test_analysis.py: ده تست مستقل.
- tests/test_analysis_orbit.py: شش تست علمی و یکپارچگی (مقایسه مرجع، تبدیل چارچوب، مشتق عددی سرعت، نمونه‌برداری و تطبیق OMM).

## نکات علمی و حدود دامنه
نیم‌محور بزرگ و اوج/حضیض از حرکت متوسط و رابطه دو جسمی تخمین زده می‌شوند؛ ارتفاع تخمینی از شعاع استوایی ثابت کم می‌شود و ارتفاع ژئودتیک واقعی نیست. ارتفاع لحظه‌ای در CSV نسبت به بیضوی WGS84 است. سرعت در چارچوب چرخان ITRS با سرعت لخت GCRS یکسان نیست. مسیر زمینی شامل نمونه‌های زمانی است، نه یک مسیر پیوسته ترسیم‌شده؛ هنگام ترسیم آینده باید عبور از نصف‌النهار ۱۸۰ درجه مدیریت شود. داده ثابت تاریخی، اعتبارسنجی اولیه مشترک با Skyfield است، نه اعتبارسنجی مستقل STK/Orekit. هیچ قابلیت تحلیل گروهی، پوشش منطقه‌ای، یادگیری ماشین یا رابط گرافیکی در این نسخه اضافه نشده است.

مراجع: https://rhodesmill.org/skyfield/earth-satellites.html و https://rhodesmill.org/skyfield/coordinates.html

---

## مستند نسخه ۰٫۲ (برای مرجع تاریخی؛ شمار آزمون‌ها مربوط به همان نسخه است)

# ASTRAVIS v0.2 — Grovity / Sepehr

فاز دوم: مدیریت داده‌های مداری؛ بدون تغییر الگوریتم اصلی تشخیص گذر نسخه ۰٫۱.

## ارتقا روی Windows
از پروژه قبلی نسخه پشتیبان تهیه کنید. محتوای پوشه astravis-v0.2 را در پوشه Codes (محل core.py و demo.py) کپی کنید و فایل‌های هم‌نام را جایگزین کنید. محیط مجازی `.venv` موجود را حفظ کنید. نیازی به نصب وابستگی جدید نیست.

```powershell
python -m unittest discover -s tests -v
python demo.py
python catalog_demo.py
python catalog_demo.py --import-file samples/iss_historical.csv
python catalog_demo.py --import-file samples/iss_historical.json
```

اگر محیط مجازی فعال نیست، به جای `python` از مسیر ` .\.venv\Scripts\python.exe ` استفاده کنید (بدون فاصله‌های اطراف). از مفسر صحیح VS Code استفاده کنید.

## معیار پذیرش
۴۱ آزمون تعریف شده: ۱۴ تست مستقل قبلی + ۵ تست علمی قبلی + ۲۰ تست جدید کاتالوگ + ۲ تست تطبیق OMM و TLE. در محیط سازنده ۳۴ تست مستقل موفق شدند؛ ۷ تست وابسته به Skyfield در این محیط اجرا نشده‌اند. نسخه ۰٫۱ روی سیستم کاربر ۱۹ آزمون موفق داشته است. اجرای کامل نسخه جدید با `Ran 41 tests` و `OK` مورد انتظار است، نه نتیجه تأییدشده.

در اجرای اول `catalog_demo.py` باید دو گذر تاریخی ISS به دست آید و یک رکورد ذخیره شود (اگر پایگاه جدید است). تکرار همین دستور نباید رکورد تکراری بسازد. وارد کردن نمونه CSV و JSON، به دلیل ثبت منبع مستقل، می‌تواند تعداد رکوردهای ذخیره‌شده را افزایش دهد، ولی تعداد اشیای یکتا یک باقی می‌ماند. داده ۲۰۱۴ باید هشدار AGE_WARNING داشته باشد؛ قدیمی بودن در زمان امروز به معنای نامعتبر بودن آن برای سناریوی تاریخی نیست.

نمونه‌های OMM در پوشه samples به صورت دستی از TLE تاریخی مستند ساخته شده‌اند و فایل دانلودشده واقعی CelesTrak نیستند. تست تطبیق فرمت از یک مدل فیزیکی مشترک استفاده می‌کند و اعتبارسنجی مستقل STK/Orekit نیست.

## استفاده اختیاری از شبکه
پس از موفقیت تست‌های آفلاین، در صورت نیاز می‌توان برای یک شناسه درخواست CSV ارسال کرد:

```powershell
python catalog_demo.py --fetch 25544
```

این دستور فقط داده را وارد بانک می‌کند و محاسبه گذر جاری انجام نمی‌دهد. هیچ دانلود خودکار یا تلاش مجدد وجود ندارد. به‌ازای هر پایگاه محلی حداقل دو ساعت فاصله بین درخواست‌ها اعمال می‌شود. در صورت خطای شبکه یا HTTP، درخواست‌های بعدی عمداً متوقف می‌شوند تا علت خطا انسانی بررسی شود. پایگاه داده قبلی محفوظ می‌ماند؛ برای دور زدن محدودیت پایگاه تازه نسازید. امکان رفع قفل پس از بررسی انسانی در رابط آینده طراحی می‌شود. دریافت واقعی اینترنت در محیط سازنده آزموده نشده است؛ فقط پاسخ شبکه شبیه‌سازی شده است.

## ساختار فایل‌ها
- core.py: هسته قبلی و مسیر جدید ایجاد موتور از OMM.
- catalog.py: خواندن TLE و OMM CSV/JSON، اعتبارسنجی پایه، تاریخچه، SQLite، جست‌وجو، سن داده.
- celestrak.py: دریافت دستی CSV برای یک شناسه، ثبت وضعیت درخواست، محدودیت زمانی و توقف پس از خطا.
- demo.py: آزمون نمایشی تاریخی قبلی.
- catalog_demo.py: اجرای نمایشی مدیریت داده.
- samples/: نمونه‌های ثابت برای آزمون محلی.
- tests/: چهار فایل آزمون مستقل و علمی.
- data/catalog.sqlite3: در نخستین اجرا ایجاد می‌شود؛ در بسته توزیع نیست.

## محدودیت‌ها
OMM در این نسخه به زیرمجموعه داده GP زمین، TEME، UTC، SGP4 در قالب CSV/JSON محدود است؛ XML/KVN پشتیبانی نمی‌شود. فرض پیش‌فرض فیلدهای مرجع غایب مطابق فرمت فشرده CelesTrak است. اعتبارسنجی فیلدها پایه است، نه تأیید فیزیکی کامل. TLE فقط شناسه‌های عددی پنج‌رقمی را می‌پذیرد. پشتیبانی ذخیره شناسه‌های بزرگ OMM تضمین پشتیبانی انتشار مدار با نسخه نصب‌شده sgp4 نیست. هشدار فاصله زمانی هفت روز سیاست آزمایشی است نه تضمین دقت. تاریخ دریافت، زمان اولین ورود همان محتوا از همان منبع است و دریافت تکراری آن را بازنویسی نمی‌کند. تاریخچه شامل رکوردهای متمایز بر اساس محتوا، فرمت و منبع است؛ آخرین رکورد بر اساس epoch انتخاب می‌شود، نه تاریخ ورود. بانک داده محلی برای یک کاربر طراحی شده است. این فاز هنوز تحلیل گروهی، پوشش منطقه‌ای، UI، TCA، معیار کارایی ده ثانیه و اعتبارسنجی STK/Orekit را پیاده‌سازی نمی‌کند.

## منابع
- https://rhodesmill.org/skyfield/earth-satellites.html
- https://celestrak.org/NORAD/documentation/gp-data-formats.php
- https://celestrak.org/usage-policy.php

## نسخه ۰٫۴ — تحلیل دسته‌ای و آزمون کارایی

فایل‌های جدید: `batch.py`، `batch_demo.py`، `tests/test_batch.py` و `tests/test_batch_orbit.py`.
در `core.py` فقط امکان تزریق اختیاری مقیاس زمانی مشترک اضافه شده است؛ API قبلی همچنان معتبر است. الگوریتم تشخیص گذر همان روش آزموده‌شده قبلی است. اجرای دسته‌ای در این نسخه ترتیبی است، نه موازی؛ اگر معیار کارایی محقق نشود، بر اساس اندازه‌گیری بهینه‌سازی بیشتری انجام می‌شود.

در محیط مجازی موجود، پس از جایگزینی فایل‌ها:

```powershell
python -m unittest discover -s tests -v
python demo.py
python batch_demo.py --count 50 --days 1 --runs 5
python batch_demo.py --count 100 --days 7 --runs 1
```

انتظار می‌رود ۷۲ آزمون موفق باشند. در محیط تولید فایل، ۵۶ آزمون مستقل موفق شده‌اند؛ ۱۶ آزمون وابسته به Skyfield هنوز اجرا نشده‌اند (نصب بسته در محیط تولید ممکن نبود). زمان واقعی تحلیل نیز اندازه‌گیری نشده است.

آزمون سرعت اول شامل پنج اجرای مستقل محاسبات با ۵۰ ماهواره فرضی و متمایز، یک ایستگاه، ۲۴ ساعت و زاویه ارتفاع ۱۰ درجه است. بیشینه زمان باید کمتر یا مساوی ۱۰ ثانیه باشد تا `PASS` ثبت شود. ساخت موتور، انتشار مدار، تشخیص رخدادها و محاسبه اجتماع پنجره‌ها در زمان‌سنجی لحاظ می‌شود؛ خواندن فایل اولیه و نوشتن گزارش و رندر نقشه خارج از اندازه‌گیری‌اند. وضعیت `FAIL` کد خروج ۲ دارد، ولی گزارش را ذخیره می‌کند. آزمون دوم سقف زمانی مشخص ندارد و وضعیت `NOT_APPLICABLE` برای معیار ۱۰ ثانیه طبیعی است.

داده پیش‌فرض کاملاً فرضی و با شناسه‌های آزمایشی است و نباید به‌عنوان اطلاعات واقعی ماهواره یا پیش‌بینی جاری استفاده شود. زمان شروع پیش‌فرض برابر زمان مرجع داده تاریخی است. این آزمون، ظرفیت و کارایی اولیه را بررسی می‌کند و جایگزین پذیرش رسمی روی داده واقعی تثبیت‌شده و رایانه مرجع نیست. برای داده محلی واقعی، فایل حاوی دقیقاً تعداد درخواستی رکورد با شناسه‌های یکتا و بازه زمانی دارای منطقه زمانی ارائه شود؛ سامانه هیچ درخواست شبکه‌ای نمی‌فرستد. نمونه کاربرد برای فایل موجود در سیستم:

```powershell
python batch_demo.py --file YOUR_LOCAL_FILE.tle --count 50 --days 1 --runs 5 --start YOUR_ISO_UTC_TIME
```

عبارت‌های `YOUR_LOCAL_FILE.tle` و `YOUR_ISO_UTC_TIME` جای‌نگهدار هستند و باید جایگزین شوند. زمان مرجع هر داده و زمان تحلیل باید سازگار باشند. داده‌های قدیمی هشدار دارند. گزارش JSON شامل زمان‌های اجرا، نسخه کتابخانه‌ها، اطلاعات سیستم، اثر انگشت داده و پارامترهای سناریو است. CSV شامل پنجره‌های دسترسی هر ماهواره است. فایل‌های هم‌نام خروجی در اجرای بعدی بازنویسی می‌شوند. پوشش زمانی، اجتماع بازه‌هاست؛ پوشش هندسی تضمین ارتباط مخابراتی نیست. اندازه‌گیری حافظه و اعتبارسنجی مستقل در مراحل بعدی باقی مانده‌اند.

مرجع API: https://rhodesmill.org/skyfield/api-satellites.html

---

# ASTRAVIS v0.8 — Scientific Validation Engine

این نسخه ابزار اعتبارسنجی پنجره‌های دسترسی هندسی را اضافه می‌کند: سناریوی ثابت و قابل بازتولید، مقایسه یک‌به‌یک بر اساس شناسه و همپوشانی، MAE/RMSE/Max/Bias خطای AOS و LOS، شمارش گذر گم‌شده و اضافی، کنترل مرزها، کنترل کف حجم نمونه، ثبت هش فایل‌های مرجع و خروجی CSV/JSON. کدهای نسخه ۰٫۷ بدون تغییر باقی مانده‌اند.

## اجرای سریع (PowerShell)

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe validation_demo.py self-check
.\.venv\Scripts\python.exe validation_demo.py prepare
.\.venv\Scripts\python.exe validation_demo.py compute
```

انتظار: 149 آزمون Python؛ در محیط ساخت 123 آزمون مستقل موفق شده‌اند. 26 آزمون وابسته به Skyfield هنوز در این نسخه اجرا نشده‌اند. Self-check: SELF_CHECK_OK و اختلاف ۲ و ۳ ثانیه در پنجره‌های دست‌ساز؛ این آزمون، اعتبارسنجی علمی مستقل نیست. `prepare` بیست پرونده فرضی (۱۰ ماهواره × دو ماسک) ایجاد می‌کند. نتیجه واقعی `compute` باید روی محیط کاربر سنجیده شود.

راهنمای مفصل STK، رابط اختیاری Orekit مبتنی بر Java/Maven و فرمت CSV مرجع: [`validation_tools/README.md`](validation_tools/README.md). STK به نصب و مجوز مناسب نیاز دارد. رابط Orekit در محیط ساخت کامپایل یا اجرا نشده است. اعتبارسنجی مستقل تا دریافت نتایج واقعی هر مرجع باز باقی می‌ماند. هیچ مرجع ساختگی به عنوان STK یا Orekit معرفی نشده است.

فایل‌های جدید: `validation.py`، `validation_demo.py`، `tests/test_validation.py`، `tests/test_validation_orbit.py` و پوشه `validation_tools/`. هیچ وابستگی جدید Python لازم نیست. خروجی‌ها در `output/validation/` ذخیره می‌شوند؛ فایل‌های خام و گزارش‌ها را بیرون از Git نگهداری کنید و شواهد منتخب را پس از بررسی در مستندات پروژه ثبت کنید.

## v0.10 — Pleiades Desktop Workspace

Launch `python astravis_app.py` using the project virtual environment. Install the updated requirements first. See [UI-GUIDE.md](UI-GUIDE.md) for Windows setup, the full test procedure, design system, module capabilities and known limitations. The v0.9 UTC boundary hotfix is included. The native UI wraps the existing offline scientific CLI workflows using asynchronous QProcess jobs. External validation and advanced scientific visualization remain separate tasks.

## v0.10.1 — Pleiades Visual Workspace
Fixed viewport with scenario/results split, saved-report SVG charts, ML progress and separate execution log. See [UI update guide](UI-UPDATE-v0.10.1.md). Scientific engine files are unchanged. External validation and live 3D visualization remain separate milestones.

## v0.11.0 — Satellite visualization

New workspace: `Satellite visualization`. Interactive 2D ground tracks, CPU-rendered rotatable 3D Earth, skyplot, UTC playback, explicit public GP catalog sync and CSV/JSON export. See [TRACKING-v0.11.md](TRACKING-v0.11.md) for setup, limits and tests. Current-time estimates are not direct telemetry. Previous engines and dependencies remain unchanged.

## v0.11.1 — Blue Marble & online tracking

Photographic NASA Blue Marble texture, smoother CPU globe rendering, optional date-labelled NASA GIBS daily imagery and one-click public catalog sync followed by current-time propagation. See [TRACKING-v0.11.1.md](TRACKING-v0.11.1.md). Scientific engines unchanged; historical imagery and current SGP4 predictions are independent and are not live spacecraft telemetry.

## v0.12.0 — Online Data Center

Explicit public GP group or ID sync; persistent global cooldown and manual review of failed/interrupted requests; offline inventory and approximate LEO filter; selected OMM snapshots feed point and regional analyses. See [DATA-CENTER-v0.12.md](DATA-CENTER-v0.12.md) for recovery, Windows testing and usage. No new dependencies. External network/Qt/SGP4 integration and formal scientific acceptance require separate verification.

## v0.13.0 — Civil Emergency Communication Planner

Adds a hypothetical civil disaster geometric-access workspace, explicit synthetic/local-file input modes, three sample sites and sampled regional grid, seven visual views, detailed offline reports, and a clearer local catalog search summary. Does not provide a communication service, actual rescue instructions, or independent acceptance. See [EMERGENCY-v0.13.md](EMERGENCY-v0.13.md) for limitations and Windows tests.

## v0.14.0 — Scientific acceptance evidence
Offline audit of frozen archival evidence with supplementary duration and peak-elevation errors, reference integrity checks, submitted benchmark review and a validation dashboard. No formal certification or independent reference results included. See [SCIENTIFIC-ACCEPTANCE-v0.14.md](SCIENTIFIC-ACCEPTANCE-v0.14.md).
