# راهنمای اعتبارسنجی مستقل ASTRAVIS v0.8

## حدود این نسخه

این نسخه ابزار اعتبارسنجی، آماده‌سازی سناریو، گزارش مقایسه و کد منبع یک رابط مستقل Orekit را ارائه می‌کند. هیچ نتیجه واقعی از STK یا Orekit به بسته ضمیمه نشده است. ابزار Java هنوز در محیط ساخت کامپایل یا اجرا نشده است؛ Maven و داده‌های Orekit در آن محیط در دسترس نبودند. STK نیز باید روی رایانه دارای نرم‌افزار و مجوز مناسب اجرا شود. هیچ‌یک از آزمون‌های Python جایگزین مقایسه مستقل نیستند.

### ۱. اجرای آفلاین

از پوشه Codes، در PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe validation_demo.py self-check
.\.venv\Scripts\python.exe validation_demo.py prepare
.\.venv\Scripts\python.exe validation_demo.py compute
```

خودآزمایی از دو پنجره دست‌ساز استفاده می‌کند و انتظار می‌رود SELF_CHECK_OK، خطای ۲ ثانیه AOS و ۳ ثانیه LOS را گزارش کند. این داده‌ها نه داده مداری واقعی‌اند و نه خروجی نرم‌افزار مرجع. `prepare` ده ماهواره کاملاً فرضی از fixture نسخه ۰٫۴، دو ماسک ۱۰ و ۳۰ درجه، یک ایستگاه و ۲۴ ساعت تاریخی (۲۳ ژانویه ۲۰۱۴ UTC) را در ۲۰ پرونده آماده می‌کند. `compute` به Skyfield نیاز دارد. قبل از بازنویسی سناریو، خروجی‌های ارزشمند را در پوشه جداگانه نگه دارید.

### ۲. سناریوی تاریخی واقعی برای پذیرش

یک فایل TLE آرشیوی و مجاز با دست‌کم ۱۰ ماهواره LEO یکتا و بازه مشترک نزدیک به epoch همه آن‌ها تهیه کنید. با کارفرما مجموعه داده، ایستگاه، بازه، نسخه نرم‌افزارها و معیارها را از قبل ثبت کنید. نمونه زیر فقط ساختار فرمان است؛ مسیر و تاریخ‌ها را به داده واقعی خود تغییر دهید. نمونه‌های فرضی به‌عنوان داده واقعی پذیرفته نمی‌شوند.

```powershell
.\.venv\Scripts\python.exe validation_demo.py --folder output/validation_real prepare --tle-file historical.tle --start 2014-01-23T00:00:00Z --end 2014-01-24T00:00:00Z
.\.venv\Scripts\python.exe validation_demo.py --folder output/validation_real compute
```

با `--lat`، `--lon` و `--height-m` می‌توان ایستگاه مرجع را تغییر داد. ارتفاع نسبت به بیضوی WGS84، بر حسب متر است. ماسک‌ها در این نسخه ثابت ۱۰ و ۳۰ درجه‌اند. قالب‌های OMM و Alpha-5 در مقایسه مستقل فعلی پشتیبانی نمی‌شوند. این محدودیت مربوط به ماژول اعتبارسنجی است؛ هسته قبلی OMM را همچنان پشتیبانی می‌کند. بازه دارای ثانیه کبیسه را در این نسخه انتخاب نکنید؛ Python datetime آن را به‌طور مستقیم نمایش نمی‌دهد.

### ۳. STK (مرجع اصلی؛ مسیر دستی)

1. `manifest.json` و `reference_elements.tle` را از پوشه سناریو باز کنید. تاریخ و ساعت آغاز و پایان دقیقاً مطابق manifest، بر حسب UTC باشد.
2. یک Facility با مختصات ژئودتیک و ارتفاع بیضوی WGS84 درج کنید. حالت استفاده از terrain و ارتفاع نسبت به terrain غیرفعال باشد. فایل TLE ثابت را برای هر ماهواره با SGP4 وارد کنید؛ به‌روزرسانی خودکار TLE و جایگزینی داده‌های آنلاین را غیرفعال کنید. تمام اشیا در بازه کامل سناریو معتبر باشند.
3. برای هر ماهواره Access از Facility به Satellite را محاسبه کنید. تنها دید هندسی و حداقل elevation مربوط به ایستگاه را در نظر بگیرید (۱۰ و ۳۰ درجه، در دو اجرای جدا). تنظیمات refraction، terrain، az/el mask اضافی، روشنایی، محدوده، FOV، light-time delay و aberration را غیرفعال کنید. تنظیمات EOP، مدل SGP4، نسخه نرم‌افزار و گام/تلورانس تشخیص رخداد را ثبت کنید. برای گام تشخیص رخداد سقف اولیه ۳۰ ثانیه و تلورانس زمانی حدود ۰٫۰۰۱ تا ۰٫۱ ثانیه پیشنهاد می‌شود؛ با کاهش گام، پایداری نتایج را بررسی کنید.
4. Access Report حاوی زمان Start/Stop هر گذر را در قالب CSV ذخیره کنید. تاریخ را روی ISO-YMD (UTC) و دقت دست‌کم میلی‌ثانیه تنظیم کنید. اگر ISO-YMD بدون Z است، فقط پس از اطمینان از UTC بودن، Z اضافه کنید. گزارش خام، فایل پروژه و تصاویر تنظیمات را حفظ کنید. نام و نسخه واقعی STK را یادداشت کنید.
5. `reference_template.csv` را کپی و به `stk.csv` تغییر نام دهید. برای هر case_id، تمامی گذرها را به فرمت زیر وارد کنید. برای حالت بدون گذر، دقیقاً یک سطر با دو زمان خالی درج شود (نه حذف case). **مقادیر زیر صرفاً نمونه قالب و دست‌ساز هستند؛ به‌جای خروجی واقعی وارد نشوند.**

```csv
case_id,start_utc,end_utc
90000-M01,2014-01-23T01:00:00.000Z,2014-01-23T01:05:00.000Z
90000-M01,2014-01-23T02:00:00.000Z,2014-01-23T02:05:00.000Z
90001-M01,,
```

فرمت UTC، ترتیب ستون‌ها و همه case_idها الزامی‌اند. هر پنجره باید در محدوده سناریو باشد؛ پنجره‌های تکراری، همپوشان، متصل یا ناقص رد می‌شوند. در STK اگر پنجره تا مرز سناریو ادامه دارد، زمان مرز را عیناً در خروجی حفظ کنید. پس از بررسی تنظیمات، فرمان‌های ثبت منبع و مقایسه را اجرا کنید. نسخه و توضیح داخل فرمان باید با اطلاعات واقعی جایگزین شوند:

```powershell
.\.venv\Scripts\python.exe validation_demo.py seal --reference output/validation/stk.csv --provider STK --version "YOUR_STK_VERSION" --note "Original report location; fixed TLE; EOP and event settings" --confirmed-settings
.\.venv\Scripts\python.exe validation_demo.py compare --reference output/validation/stk.csv
```

برای سناریوی واقعی، `--folder output/validation_real` را قبل از `seal` و `compare` اضافه کنید و مسیر reference را نیز تغییر دهید. `seal` فقط اعلام اپراتور و هش SHA-256 فایل‌ها را ثبت می‌کند؛ امضای دیجیتال یا اثبات اصالت خارجی نیست. گزینه `--confirmed-settings` فقط پس از بررسی واقعی استفاده شود. از CSV تولیدشده توسط ASTRAVIS به عنوان مرجع مستقل استفاده نکنید.

منابع رسمی STK:
- https://help.agi.com/stk/content/training/TLE_Almanac_Files.htm
- https://help.agi.com/stk/Content/training/L1_AccessReports.htm
- https://help.agi.com/stk/Content/stk/tools-01a.htm
- https://help.agi.com/stk/content/stk/ReportStyleUnits.htm

### ۴. Orekit (مرجع دوم؛ ابزار Java اختیاری)

پیش‌نیازها: JDK 17 یا جدیدتر سازگار با Maven، Maven 3.x، دسترسی به Maven Central برای دریافت وابستگی‌ها، و یک نسخه از Orekit data شامل UTC و اطلاعات EOP مناسب بازه تاریخی. نسخه کتابخانه در `pom.xml` روی 13.1.4 تثبیت شده است. این یک انتخاب نسخه ثابت است، نه ادعای جدیدترین نسخه. داده Orekit را از https://gitlab.orekit.org/orekit/orekit-data دریافت و استخراج کنید؛ تاریخ/نسخه داده و EOP را در گزارش ثبت کنید. اگر داده تاریخی لازم وجود ندارد، ابتدا آن را تأمین کنید. کد Java در محیط ساخت آزمایش نشده و نصب/اجرای مستقل هنوز لازم است.

پوشه داده را در `data/orekit-data` (مسیر محلی و خارج از Git) بگذارید، به گونه‌ای که پوشه‌های اصلی داده مستقیماً زیر آن قرار بگیرند. از پوشه Codes:

```powershell
java -version
mvn -version
Push-Location validation_tools\orekit
mvn compile exec:java "-Dexec.args=../../output/validation/orekit_cases.tsv ../../data/orekit-data ../../output/validation/orekit.csv"
Pop-Location
```

در صورت موفقیت، فایل `orekit.csv` ایجاد می‌شود. از کد Skyfield در این ابزار استفاده نشده است. این رابط از TLEPropagator، WGS84، ITRF/IERS 2010 و ElevationDetector (گام بررسی ۳۰ ثانیه، تلورانس ۰٫۰۰۱ ثانیه) استفاده می‌کند. تفاوت داده‌های EOP و تبدیل چارچوب‌های مرجع می‌تواند اختلاف واقعی ایجاد کند. داده EOP و خروجی کامل Maven را حفظ کنید و اگر پیام خطا داشتید ابتدا آن را رفع کنید. سپس:

```powershell
.\.venv\Scripts\python.exe validation_demo.py seal --reference output/validation/orekit.csv --provider Orekit --version "13.1.4" --note "Actual Orekit-data snapshot identifier; Java version; EOP settings" --confirmed-settings
.\.venv\Scripts\python.exe validation_demo.py compare --reference output/validation/orekit.csv
```

برای سناریوی واقعی مسیرها را به `validation_real` تغییر دهید. مستقل بودن محاسبات به معنی تأیید دقیق مدار حقیقی نیست؛ هر دو مرجع از مدل SGP4 و داده اولیه مشترک استفاده می‌کنند. حتی نتیجه Orekit موفق نیز جایگزین STK به‌عنوان مرجع اصلی در پروپوزال نیست.

منابع:
- https://test.orekit.org/site-orekit-13.1.4/apidocs/org/orekit/propagation/analytical/tle/TLEPropagator.html
- https://test.orekit.org/site-orekit-tutorials-13.1/tutorials/propagation.html
- https://test.orekit.org/site-orekit-tutorials-13.0/tutorials/data-context.html
- https://maven.apache.org/install.html

### ۵. تفسیر گزارش‌ها

- مقایسه بر اساس case_id (ماهواره و ماسک) و همپوشانی مثبت پنجره‌ها است. هر تطبیق باید یک‌به‌یک باشد. در صورت split/merge مبهم، نتیجه رد می‌شود؛ تطبیق به زور با نزدیک‌ترین زمان انجام نمی‌گیرد.
- اختلاف علامت‌دار برابر ASTRAVIS منهای مرجع است. MAE، بیشینه قدر مطلق، RMSE و میانگین علامت‌دار به تفکیک AOS/LOS محاسبه می‌شوند.
- اگر ابتدا یا انتهای پنجره روی مرز سناریو باشد، آن endpoint سانسورشده است. گذر محدودشده در شمارش حداقل ۳۰ گذر کامل وارد نمی‌شود. عدم توافق درباره مرز با عنوان BOUNDARY_MISMATCH ثبت می‌شود. معیار ۳۰ ثانیه برای تمام endpointهای قابل مشاهده محاسبه می‌شود، از جمله endpoint غیرمحدود گذرهای ناقص.
- معیار نمونه: حداقل ۳۰ گذر کامل منطبق، ۱۰ شناسه ماهواره و ۲ ماسک دارای گذر کامل. هیچ گذر گم‌شده/اضافی/مبهم یا ناسازگاری مرزی مجاز نیست.
- SELF_CHECK_OK: فقط آزمون داخلی مصنوعی. SYNTHETIC_COMPARISON_PASS: عبور آزمون بر داده فرضی، حتی با مرجع مستقل. INSUFFICIENT_SAMPLE: معیار نمونه کامل نیست. FAIL: خطا یا عدم تطابق یا نبود داده قابل اندازه‌گیری. PASS_ON_SUBMITTED_REFERENCE: معیارهای فوق روی داده و مرجع تسلیم‌شده عبور کرده‌اند، مشروط به صحت منبع و تنظیمات. این آخرین وضعیت به تنهایی پذیرش رسمی RFP نیست.
- گزارش‌های STK و Orekit جداگانه هستند. گزارش کامل شامل هش فایل‌ها و اعلام اپراتور است. فایل‌های خام، پروژه STK، نسخه وابستگی‌ها، تنظیمات و شناسه داده EOP را جداگانه نگه دارید.
- آزمون سرعت ۵۰ ماهواره نسخه ۰٫۴ هنوز نیازمند مجموعه داده واقعی و رایانه مرجع توافق‌شده است؛ در این فاز ادعای پذیرش رسمی آن نمی‌کنیم.
- این فاز فقط آغاز/پایان دسترسی را برای معیار اصلی اعتبارسنجی می‌کند؛ اعتبارسنجی مستقل بیشینه ارتفاع، مدت، TCA، مناطق و مدل‌های دینامیکی بعداً می‌تواند با داده مرجع تکمیل شود. مدت گذر از تفاضل آغاز/پایان قابل محاسبه است.
