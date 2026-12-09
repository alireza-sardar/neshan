<div align="center" dir="rtl">

<img src="docs/portfolio/cover.webp" width="920" alt="شبکهٔ خیابان‌ها و مسیر سفر بین دو نشان روی نقشه">

<h1>نقشه‌خوان و تورهای سفر</h1>
<p><strong>داده‌های پراکندهٔ وب رو جمع می‌کنه، مرتبشون می‌کنه و یه محصول قابل جست‌وجو تحویل می‌ده.</strong></p>
<p><a href="#screens">تصاویر برنامه</a> · <a href="#pipeline">معماری</a> · <a href="#highlights">رویکرد فنی</a> · <a href="#demo">امتحان کردن دمو</a> · <a href="#stack">ابزارها</a> · <a href="README.en.md">English</a></p>

</div>

<div dir="rtl">

<p>این پروژه دو تا کار انجام می‌ده. اطلاعات مکان‌ها رو از نشان و گوگل‌مپ جمع می‌کنه، پیشنهادهای تور هفت آژانس مسافرتی ایرانی رو هم درمیاره. بعد همه رو یکدست می‌کنه، توی یه کاتالوگ معتبر نگه می‌داره و توی یه مینی‌اپ فارسی تلگرام نشونشون می‌ده.</p>

</div>

<div dir="rtl">

<a name="screens"></a>
<h2>📱 داخل برنامه چه خبره؟</h2>
<p>این‌ها عکس‌های خود مینی‌اپن. جست‌وجوی مکان با دادهٔ آزمایشی گرفته شده و قیمت تورها مال همون روزیه که عکس گرفته شده.</p>

</div>

<p align="center">
  <a href="docs/portfolio/app-map-results.webp"><img src="docs/portfolio/app-map-results.webp" width="224" alt="نتیجهٔ جست‌وجوی کافه با امتیاز، فاصله، ساعت کار و نظر"></a>
  <a href="docs/portfolio/app-tour-search.webp"><img src="docs/portfolio/app-tour-search.webp" width="224" alt="صفحهٔ تورها با انتخاب مقصد، مبدأ، تاریخ و آژانس"></a>
  <a href="docs/portfolio/app-tour-options.webp"><img src="docs/portfolio/app-tour-options.webp" width="224" alt="جزئیات تور با انتخاب تاریخ و مقایسهٔ هتل و قیمت"></a>
</p>

<div dir="rtl">

<a name="pipeline"></a>
<h2>🔄 مسیر داده از سایت تا تلگرام</h2>

</div>

```mermaid
flowchart LR
    subgraph A["گردآوری"]
        obs["رصد سایت<br/>Playwright + CDP"] --> col["جمع‌آوری<br/>aiohttp با اتصال مشترک"]
    end
    subgraph B["نگه‌داری"]
        col --> raw["آرشیو خام<br/>gzip · چک‌پوینت SQLite"]
        raw --> norm["یکدست‌سازی و اعتبارسنجی<br/>Pydantic · منبع هر داده"]
    end
    subgraph C["سرویس"]
        norm --> cat["کاتالوگ<br/>SQLite WAL · FTS5"]
        cat --> api["API با aiohttp<br/>احراز هویت HMAC تلگرام"]
        api --> ui["مینی‌اپ فارسی"]
    end
    ops["تایمر systemd · تونل · پایش سلامت"] -.-> col
    ops -.-> api
```

<div dir="rtl">

<p>هر مرحله دادهٔ خودش رو داره: چک‌پوینت‌ها، آرشیو خام و کاتالوگ نهایی از هم جدان. اگه یه آژانس یا یه مرحله خطا بده، بقیه خراب نمی‌شن و هر اجرا می‌تونه از جایی که مونده ادامه بده.</p>

<a name="highlights"></a>
<h2>🛠️ رویکرد فنی</h2>
<p>این سامانه یک پایپ‌لاین دادهٔ سرتاسری است که از شناسایی منبع تا ارائهٔ نتیجه به کاربر را به‌صورت خودکار، پایدار و قابل‌پیگیری انجام می‌دهد. طراحی آن بر چهار اصل استوار است: دقت داده، تاب‌آوری در برابر خطا، مصرف کنترل‌شدهٔ منابع و توسعه‌پذیری.</p>

<h3>شناسایی منبع و گردآوری داده</h3>
<p>رفتار هر وب‌سایت پیش از پیاده‌سازی، از طریق اتصال <bdi>Playwright</bdi> به مرورگر و پروتکل <bdi>Chrome DevTools</bdi> بررسی می‌شود تا ساختار صفحات، صفحه‌بندی و APIهای داخلی آن مشخص شود. گردآوری اصلی سپس به‌جای خودکارسازی کامل مرورگر، با درخواست‌های مستقیم و ناهمگام <bdi>aiohttp</bdi> و اتصال‌های مشترک انجام می‌شود و مرورگر تنها در موارد ضروری به کار می‌رود. داده‌ها از منابع متنوعی شامل API، <bdi>JSON-LD</bdi>، نقشهٔ سایت و متن آزاد فارسی، با قواعد استخراج قطعی و آزموده استخراج می‌شوند.</p>

<h3>معماری و پایداری پایپ‌لاین</h3>
<p>همهٔ خزنده‌ها از یک کلاس پایهٔ انتزاعی مشترک و یک رجیستری مرکزی پیروی می‌کنند که مراحل کشف، گردآوری، یکدست‌سازی، اعتبارسنجی و ذخیره را تعریف می‌کند؛ بنابراین افزودن منبع جدید تنها به پیاده‌سازی منطق اختصاصی همان منبع نیاز دارد. هر اجرا دارای سقف هم‌زمانی، بودجهٔ درخواست، مهلت زمانی و سیاست تلاش مجدد است و با چک‌پوینت‌های پایدار، در صورت توقف از همان نقطه ادامه می‌یابد. پوشش جغرافیایی نیز با شبکه‌بندی تطبیقی بر پایهٔ مرزهای <bdi>Natural Earth</bdi>، سراسر ایران و جهان را در بر می‌گیرد.</p>

<h3>کیفیت و صحت داده</h3>
<p>هر منبع پیش از ساخت خزنده با معیار کیفیت مکتوب ارزیابی می‌شود. داده‌ها در مدل‌های <bdi>Pydantic</bdi> یکدست می‌شوند و هر پیشنهاد به تاریخ، مسیر، وسیلهٔ سفر، اقامتگاه و مبنای قیمت خود پیوند می‌خورد. تنها پیشنهادهایی منتشر می‌شوند که شواهد تازه و مثبتی از موجود بودنشان در دست باشد؛ موارد منقضی یا نامطمئن همراه با دلیل در آرشیو جداگانه نگه‌داری می‌شوند. اطلاعات نامعلوم حدس زده نمی‌شود و نسخهٔ هر بستهٔ داده با هش محتوایی ثبت می‌شود.</p>

<h3>ذخیره‌سازی، جست‌وجو و ارائه</h3>
<p>کاتالوگ بر پایهٔ <bdi>SQLite</bdi> در حالت <bdi>WAL</bdi> و نمایهٔ متنی <bdi>FTS5</bdi> ساخته شده و لایهٔ جست‌وجوی نسخه‌دار آن برای هر منبع به‌طور مستقل بازسازی می‌شود. سرویس وب مبتنی بر <bdi>aiohttp</bdi>، هویت کاربران تلگرام را با امضای <bdi>HMAC</bdi> تأیید می‌کند و نتایج را در یک مینی‌اپ فارسی راست‌چین، واکنش‌گرا و بدون وابستگی به فریم‌ورک ارائه می‌دهد. رتبه‌بندی مکان‌ها نیز شفاف و تنها بر پایهٔ داده‌های عمومی انجام می‌شود.</p>

<h3>استقرار، آزمون و فرایند توسعه</h3>
<p>به‌روزرسانی دوره‌ای داده‌ها با سرویس و زمان‌بند <bdi>systemd</bdi> انجام می‌شود و دسترسی عمومی امن از طریق تونل <bdi>Cloudflare</bdi> یا <bdi>Tailscale</bdi> با پایش مداوم سلامت فراهم است. صحت سامانه با بیش از ۶۰۰ آزمون خودکار روی داده‌های ضبط‌شده از منابع واقعی، آزمون‌های رابط کاربری و بنچمارک‌های کارایی تضمین می‌شود. تمام تغییرات، از قابلیت‌های جدید تا مهاجرت داده، با رویکرد توسعهٔ مبتنی بر مشخصات (<bdi>OpenSpec</bdi>) طراحی، مستند و راستی‌آزمایی می‌شوند.</p>

<a name="maps"></a>
<h2>📍 از جست‌وجو روی نقشه تا یه فهرست به‌دردبخور</h2>
<p>فرض کن برای یه قرار کاری توی تهران دنبال کافه‌ای. توی تلگرام شهر رو انتخاب کن و بنویس «کافه». نتیجه‌ها رو می‌تونی بر اساس امتیاز، تعداد نظر یا فاصله تا مرکز شهر مرتب کنی. اگه ساعت کاری و نظرها منتشر شده باشن، همون‌جا روی کارت می‌بینیشون.</p>
<img src="docs/portfolio/maps-flow.svg" width="720" alt="مسیر کشف مکان، تکمیل جزئیات و ساخت فهرست مرتب‌شده">
<p>اگه خروجی می‌خوای، ابزار خط فرمان با نشان و گوگل‌مپ کار می‌کنه و نتیجهٔ یه استان کامل رو توی فایل <bdi>JSON</bdi> ذخیره می‌کنه. <a href="docs/OPERATOR_GUIDE.md#search-one-province-english-or-persian">راهنمای نشان</a> · <a href="docs/GOOGLE_MAPS.md">راهنمای گوگل‌مپ</a> · <a href="docs/GLOBAL_GEOGRAPHY.md">پوشش جهانی</a></p>

</div>

```sh
.venv/bin/neshan-search 'داروخانه' --province Tehran --max-requests 100 > pharmacies.json
```

<div dir="rtl">

<a name="tours"></a>
<h2>✈️ تورها رو یه‌جا ببین و سبک‌سنگین کن</h2>
<p>می‌خوای از تهران بری دبی؟ مبدأ، مقصد و تاریخ رو انتخاب کن تا پیشنهاد آژانس‌ها توی یه فهرست بیاد. هر تور رو باز کنی، معلومه قیمت برای کدوم تاریخ و هتله. توی تورهای گروهی هم برنامهٔ روزها و محل حرکت رو می‌بینی، البته اگه آژانس اعلامشون کرده باشه.</p>
<img src="docs/portfolio/tours-flow.svg" width="720" alt="مسیر گردآوری پیشنهاد آژانس‌ها، بررسی شواهد و مقایسهٔ تورها">
<p>تورهای طاهاگشت، دالاهو، آرند تور، نارون اکوتور، علی‌بابا و الی گشت یه‌جا جست‌وجو می‌شن و هیپرسیا هم آرشیو شده. مبنای قیمت همیشه معلومه و پیشنهادهای قدیمی خودشون از فهرست می‌رن. قیمت نهایی و ظرفیت رو قبل از رزرو از خود آژانس بپرس. <a href="docs/UNIFIED_TOURS_SEARCH.md">راهنمای جست‌وجوی تور</a> · <a href="docs/AGENCY_SOURCE_QUALITY.md">معیار کیفیت آژانس‌ها</a></p>

<a name="demo"></a>
<h2>▶️ روی سیستم خودت امتحانش کن</h2>
<p>همین رابط فارسی با چند مکان و تور نمونه اجرا می‌شه. نه حساب تلگرام لازمه، نه کلید دسترسی.</p>
<ol>
  <li><strong>مکان‌ها:</strong> تهران و «کافه» رو امتحان کن و روی «جزئیات، ساعت کار و نظرات» یکی از کارت‌ها بزن.</li>
  <li><strong>تورهای سفر:</strong> اول دبی رو انتخاب کن و هتل‌ها رو ببین. بعد فیلتر مقصد رو بردار و برنامهٔ تور گروهی کاشان رو باز کن.</li>
</ol>
<p>با پایتون ۳٫۱۰ یا جدیدتر، این دستورها رو توی پوشهٔ پروژه اجرا کن:</p>

</div>

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e .
.venv/bin/python -m scripts.serve_portfolio_demo
```

<div dir="rtl">

<p><a href="http://localhost:8798"><strong>باز کردن دمو بعد از اجرا ↗</strong></a></p>
<p><a href="docs/OPERATOR_GUIDE.md">راهنمای نصب و اجرا</a> · <a href="docs/TELEGRAM_MINIAPP.md">مینی‌اپ تلگرام</a> · <a href="openspec/README.md">مشخصات پروژه</a> · <a href="docs/OPERATOR_GUIDE.md#add-another-agency">اضافه کردن آژانس جدید</a></p>

<a name="stack"></a>
<h2>🧰 ابزارها و فناوری‌ها</h2>

</div>

<div dir="rtl">

| دسته | فناوری‌ها |
|---|---|
| **زبان و اجرا** | ![Python](https://img.shields.io/badge/Python_3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white) ![asyncio](https://img.shields.io/badge/asyncio-3776AB?style=for-the-badge&logo=python&logoColor=FFD43B) |
| **اتوماسیون مرورگر و خزش** | ![Playwright](https://img.shields.io/badge/Playwright-2EAD33?style=for-the-badge&logo=playwright&logoColor=white) ![Chrome DevTools Protocol](https://img.shields.io/badge/Chrome_CDP-4285F4?style=for-the-badge&logo=googlechrome&logoColor=white) ![aiohttp](https://img.shields.io/badge/aiohttp-2C5BB4?style=for-the-badge&logo=aiohttp&logoColor=white) |
| **مدل داده و ذخیره‌سازی** | ![Pydantic](https://img.shields.io/badge/Pydantic-E92063?style=for-the-badge&logo=pydantic&logoColor=white) ![SQLite](https://img.shields.io/badge/SQLite_·_FTS5-003B57?style=for-the-badge&logo=sqlite&logoColor=white) ![GeoJSON](https://img.shields.io/badge/GeoJSON-1F6FEB?style=for-the-badge&logo=json&logoColor=white) |
| **بک‌اند و API** | ![aiohttp](https://img.shields.io/badge/aiohttp_web-2C5BB4?style=for-the-badge&logo=aiohttp&logoColor=white) ![Telegram](https://img.shields.io/badge/Telegram_Bot_&_Mini_App-26A5E4?style=for-the-badge&logo=telegram&logoColor=white) |
| **فرانت‌اند** | ![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black) ![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white) ![CSS3](https://img.shields.io/badge/CSS3_RTL-1572B6?style=for-the-badge&logo=css&logoColor=white) |
| **استقرار و شبکه** | ![Linux](https://img.shields.io/badge/systemd-FCC624?style=for-the-badge&logo=linux&logoColor=black) ![Cloudflare](https://img.shields.io/badge/Cloudflare_Tunnel-F38020?style=for-the-badge&logo=cloudflare&logoColor=white) ![Tailscale](https://img.shields.io/badge/Tailscale_Funnel-242424?style=for-the-badge&logo=tailscale&logoColor=white) |
| **تست و کیفیت** | ![unittest](https://img.shields.io/badge/unittest-3776AB?style=for-the-badge&logo=python&logoColor=white) ![Node.js](https://img.shields.io/badge/node:test-5FA04E?style=for-the-badge&logo=nodedotjs&logoColor=white) ![Ruff](https://img.shields.io/badge/Ruff-D7FF64?style=for-the-badge&logo=ruff&logoColor=black) |
| **فرایند و مستندسازی** | ![OpenSpec](https://img.shields.io/badge/OpenSpec-spec--driven-6E40C9?style=for-the-badge) ![Mermaid](https://img.shields.io/badge/Mermaid-FF3670?style=for-the-badge&logo=mermaid&logoColor=white) ![Git](https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white) |

</div>

---

<p align="center" dir="rtl">
  طراحی و ساخت: <b>Alireza Sardaripour</b>
</p>
