# ارسال داده به برنامک

---

## مقدمه

برای ارسال مقداری به برنامک خود میتوانید از قابلیت `start_param` استفاده کنید.

> **هشدار**
>
> این قابلیت فقط در برنامک ها وجود دارد و در **برنامه** ممکن نیست .

---

## راهنمای ارسال داده از طریق start\_param

### نحوه ارسال :

- فقط کافیست داده خود را با کلید start\_param به صورت کوئری پارامتر به آدرس برنامک خود اضافه نمایید . مانند آدرس زیر :

```http
https://eitaa.com/app/miniapp?startapp=data
```

### نحوه دریافت :

به دو روش میتوان داده را دریافت کرد .

- از طریق initData و initDataUnsafe :

```
window.Eitaa.WebApp.initDataUnsafe.start_param
```

- از طریق GET با کلید `tgWebAppStartParam` :

```
data = get_data["tgWebAppStartParam"]
```
