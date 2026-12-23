# اشتراک‌گذاری متن در ایتا

از داخل برنامک یا برنامه تان می‌توانید این قابلیت رو به کاربر بدهید که متن یا لینک شما را با سایر کاربران ایتا به اشتراک بگذارد .

---

## نحوه استفاده

```javascript
const text = 'سلام! این یک پیام از برنامک من است.';
const shareUrl = `https://eitaa.com/share/url?url=${encodeURIComponent(text)}`;
window.Eitaa.WebApp.openEitaaLink(shareUrl);
```

### متن همراه با لینک

```javascript
const text = 'این محصول را ببینید:';
const url = 'https://example.com/product/123';
const shareUrl = `https://eitaa.com/share/url?url=${encodeURIComponent(url)}&text=${encodeURIComponent(text)}`;
window.Eitaa.WebApp.openEitaaLink(shareUrl);
```

> **نکته:** اگر هم `url` و هم `text` ارسال شود، هر دو در پیش‌نمایش پیام نمایش داده می‌شوند.
>
> اگر فقط `url` ارسال شود، خودِ URL به عنوان متن پیام استفاده می‌شود.

---
