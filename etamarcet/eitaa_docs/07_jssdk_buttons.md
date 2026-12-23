# دکمه‌ها (Buttons)

در این صفحه سه شیء کنترل دکمه در برنامک ایتا معرفی می‌شوند: دکمه اصلی/ثانویه (`BottomButton`)، دکمه بازگشت (`BackButton`) و دکمه تنظیمات (`SettingsButton`).

---

## BottomButton

| مقدار | نوع | توضیحات |
| --- | --- | --- |
| type | String | نوع دکمه. می‌تواند main (برای دکمه اصلی) یا secondary (برای دکمه ثانویه) باشد. |
| text | String | متن فعلی دکمه. به طور پیش‌فرض برای دکمه اصلی Continue و برای دکمه ثانویه Cancel است. |
| color | String | رنگ فعلی دکمه. برای دکمه اصلی از themeParams.button\_color و برای دکمه ثانویه از themeParams.bottom\_bar\_bg\_color استفاده می‌شود. |
| textColor | String | رنگ فعلی متن دکمه. برای دکمه اصلی از themeParams.button\_text\_color و برای دکمه ثانویه از themeParams.button\_color استفاده می‌شود. |
| isVisible | Boolean | نشان می‌دهد که آیا دکمه قابل مشاهده است یا خیر. پیش‌فرض: false. |
| isActive | Boolean | نشان می‌دهد که آیا دکمه فعال است یا خیر. پیش‌فرض: true. |
| hasShineEffect | Boolean | نشان می‌دهد که دکمه افکت درخشش دارد یا نه. پیش‌فرض: false. فقط برای دکمه ثانویه زمانی که هر دو دکمه فعال باشند. |
| position | String | موقعیت دکمه ثانویه. فقط زمانی که هر دو دکمه فعال باشند. مقادیر: left (سمت چپ دکمه اصلی)، right (سمت راست دکمه اصلی)، top (بالای دکمه اصلی)، bottom (پایین دکمه اصلی). پیش‌فرض: left. |
| isProgressVisible | Boolean | فقط خواندنی. نشان می‌دهد که آیا دکمه نشانگر بارگذاری را نمایش می‌دهد یا خیر. |
| setText(text) | Function | متدی برای تنظیم متن دکمه. |
| onClick(callback) | Function | متدی برای ثبت handler رویداد کلیک روی دکمه. معادل: window.Eitaa.WebApp.onEvent('mainButtonClicked', callback) |
| offClick(callback) | Function | متدی برای حذف handler رویداد کلیک روی دکمه. معادل: window.Eitaa.WebApp.offEvent('mainButtonClicked', callback) |
| ()show | Function | متدی برای نمایش دکمه. توجه: نمایش دکمه اصلی باعث مخفی شدن دکمه از منوی پیوست می‌شود. |
| ()hide | Function | متدی برای مخفی کردن دکمه. |
| ()enable | Function | متدی برای فعال کردن دکمه. |
| ()disable | Function | متدی برای غیرفعال کردن دکمه. |
| showProgress(leaveActive) | Function | متدی برای نمایش نشانگر بارگذاری روی دکمه. اگر پارامتر leaveActive مقدار true داشته باشد، دکمه فعال باقی می‌ماند. در غیر این صورت، دکمه غیرفعال می‌شود. |
| ()hideProgress | Function | متدی برای مخفی کردن نشانگر بارگذاری. |
| setParams(params) | Function | متدی برای تنظیم پارامترهای دکمه. پارامتر params یک شیء شامل هر یک از موارد زیر است: text (متن)، color (رنگ دکمه)، text\_color (رنگ متن)، is\_active (فعال بودن)، is\_visible (نمایش)، position (موقعیت دکمه ثانویه)، has\_shine\_effect (افکت درخشش). |

- برای دسترسی به اطلاعات بیشتر و نمونه کد های پیاده سازی BottomButton وارد [اینجا](https://github.com/eitaa/front-samples/tree/main/Bottom-Button) شوید .

---

## BackButton

برای انتشار در مرکز برنامک‌ها، در صفحات داخلی `BackButton.show()` و در صفحه اصلی `BackButton.hide()` را فراخوانی کنید تا دکمه بازگشت دستگاه موبایل پیمایش درست داشته باشد.

| مقدار | نوع | توضیحات |
| --- | --- | --- |
| isVisible | Boolean | نشان می‌دهد که آیا دکمه قابل مشاهده است یا خیر. به طور پیش‌فرض روی *false* تنظیم کنید. |
| onClick(callback) | Function | روشی که کنترل کننده رویداد فشار دکمه را تنظیم می‌کند. نام مستعار `Eitaa.WebApp.onEvent ('backButtonClicked', callback)` |
| offClick(callback) | Function | روشی که کنترل کننده رویداد فشار دکمه را حذف می‌کند. نام مستعار `Eitaa.WebApp.offEvent ('backButtonClicked', callback)` |
| ()show | Function | روشی برای فعال و قابل مشاهده کردن دکمه. |
| ()hide | Function | روشی برای مخفی کردن دکمه. |

- برای دسترسی به اطلاعات بیشتر و نمونه کد های پیاده سازی BackButton وارد [اینجا](https://github.com/eitaa/front-samples/tree/main/Back-Button) شوید .

---

## SettingsButton

| مقدار | نوع | توضیحات |
| --- | --- | --- |
| isVisible | Boolean | نشان می‌دهد که آیا آیتم منوی زمینه قابل مشاهده است یا خیر. به طور پیش فرض روی *false* تنظیم می‌شود. |
| onClick(callback) | Function | روشی که کنترل کننده رویداد مطبوعاتی را برای آیتم تنظیمات در منوی زمینه تنظیم می‌کند. نام مستعار `ٍEitaa.WebApp.onEvent ('settingsButtonClicked', callback)` |
| offClick(callback) | Function | روشی که کنترل کننده رویداد مطبوعاتی را از آیتم تنظیمات در منوی زمینه حذف می‌کند. نام مستعار `Eitaa.WebApp.offEvent ('settingsButtonClicked', callback)` |
| ()show | Function | روشی برای قابل مشاهده کردن مورد تنظیمات در منوی زمینه. |
| ()hide | Function | روشی برای پنهان کردن مورد تنظیمات در منوی زمینه. |

- برای دسترسی به اطلاعات بیشتر و نمونه کد های پیاده سازی SettingsButton وارد [اینجا](https://github.com/eitaa/front-samples/tree/main/Setting-Button) شوید .

---
