# ⚡ دکمه‌های اصلی و ثانویه

🔹 React — هوک useBottomButton

### 📁 ساختار پروژه

#### 🔹هوک useBottomButton.js

#### 🔹 در root پروژه یک پوشه به نام hooks بسازید و هوک useBottomButton.js را در آن ذخیره کنید.

#### useBottomButton.js

```jsx
import {useEffect, useRef} from "react";

const useBottomButton = ({show = false, options = {}}) => {
    const {
        method = "MainButton",
        text,
        onClick,
        position = "left",
        disable = false,
        backgroundColor,
        color,
        shineEffect,
    } = options;

    const lastCallback = useRef(onClick);
    const getButton = window.Eitaa?.WebApp?.[method];

    useEffect(() => {
        if (!getButton || !show) return;

        if (!getButton.isVisible && show) {
            getButton.show();
            if (backgroundColor) getButton.color = backgroundColor;
            if (color) getButton.textColor = color;
            if (text) getButton.text = text;
            if (shineEffect !== undefined) getButton.setParams({has_shine_effect: shineEffect});
            if (onClick && lastCallback.current) getButton.onClick(lastCallback.current);

            if (method === "SecondaryButton") {
                getButton.setParams({position});
            }

            if (disable && getButton.isActive) {
                getButton.disable();
            }
        }

        return () => {
            if (!getButton) return;
            getButton.hide();
            if (onClick && lastCallback.current) getButton.offClick(lastCallback.current);
        };
    }, []);

    if (getButton) {
        return {
            toggleVisibility: (show) => (show ? getButton.show() : getButton.hide()),
            toggleEnabled: (enable) => (enable ? getButton.enable() : getButton.disable()),
            setButtonText: (text) => {getButton.text = text},
            setButtonBackgroundColor: (color) => {getButton.color = color},
            setButtonCallback: (newCallback) => {
                getButton.offClick(lastCallback.current);
                getButton.offClick(newCallback);
                getButton.onClick(newCallback);
                lastCallback.current = newCallback;
            },
            toggleProgress: (show) => (show ? getButton.showProgress() : getButton.hideProgress()),
            setButtonTextColor: (color) => {getButton.textColor = color;},
            setParamsButton: (params) => {getButton.setParams(params)},
            setShineEffectButton: (enabled) => {getButton.setParams({has_shine_effect: enabled})},
            hasShineEffectButton: (enabled) => {getButton.setParams({has_shine_effect: enabled})},
            checkVisibleButton: () => getButton.isVisible,
            checkActiveButton: () => getButton.isActive,
            checkVisibleProgressButton: () => getButton.isProgressVisible,
        };
    } else return {};
}
export default useBottomButton;
```

## 🔹استفاده ساده

#### 🔹در کامپوننتی که میخواهید دکمه را نمایش دهید از تکه کد زیر استفاده کنید.

#### MyPage.js

```jsx
import useBottomButton from './hooks/useBottomButton';

function MyComponent() {
    
  useBottomButton({
    show: true,
    options: {
        // method = "MainButton" به صورت پیشفرض
        text: "ادامه",
        onClick: () => alert("کلیک شد!"),
    }
  });

  return <div>صفحه من</div>;
};
```

## 🔹 پارامترهای options

| نام | نوع | توضیح |
| --- | --- | --- |
| method | string | `MainButton` یا `SecondaryButton` (پیش‌فرض: MainButton) |
| text | string | متن دکمه |
| onClick | function | هندلر کلیک دکمه |
| position | string | فقط برای دکمه ثانویه (`bottom`،`top`،`left`،`right`) |
| disable | boolean | اگر true باشد دکمه غیرفعال می‌شود |
| backgroundColor | string | رنگ پس‌زمینه دکمه |
| color | string | رنگ متن |

## 🔹 امکانات بازگشتی

| تابع | توضیح |
| --- | --- |
| toggleVisibility(show) | نمایش یا مخفی‌سازی دکمه |
| toggleEnabled(enable) | فعال/غیرفعال کردن دکمه |
| setButtonText(text) | تغییر متن دکمه |
| setButtonBackgroundColor(color) | تغییر رنگ پس‌زمینه |
| setButtonTextColor(color) | تغییر رنگ متن |
| toggleProgress(show) | نمایش/مخفی کردن لودر دکمه |
| setButtonCallback(cb) | تغییر callback دکمه در زمان اجرا |
| ()checkVisibleButton | آیا دکمه قابل مشاهده است؟ |
| ()checkActiveButton | آیا دکمه فعال است؟ |
| ()checkVisibleProgressButton | آیا لودر فعال است؟ |
| ()hasShineEffectButton | آیا افکت دکمه فعال است؟ |
| setShineEffectButton(bool) | فعال/غیرفعال کردن افکت دکمه |
| setParamsButton(params) | اعمال پارامترها |

## 🔹 مثال کاربردی

#### MyPage.js

```jsx
import React, { useState } from 'react';
import useBottomButton from "@/hooks/useBottomButtons.js";

export default function Demo() {
    const [count, setCount] = useState(0);
    const [action, setAction] = useState(true);
    
    const {
        setButtonText,
        toggleProgress,
        setButtonCallback
    } = useBottomButton({
        show: true,
        options: {
            text: "بشمار",
            onClick: () => setCount(prev => prev + 1)
        }
    });

    useBottomButton({
        show: true,
        options: {
            method: "SecondaryButton",
            text: "دکمه ثانویه",
            onClick: () => alert("من دکمه ثانویه هستم"),
            position: "top",
            backgroundColor: "#e87700",
            color: "#fff",
            shineEffect: true
        }
    });
    
    const changeBehavior = () => {
        setAction(prev => {
            const newBehavior = !prev
            if (newBehavior) {
                setButtonText("بشمار")
                setButtonCallback(() => setCount(prev => prev + 1))
            } else {
                setButtonText("نمایش اعلان")
                setButtonCallback(() => alert("من یک عملیات جدید هستم!"));
            }
            return newBehavior
        })
    };
    const showLoader = () => {
        toggleProgress(true);
        setTimeout(() => toggleProgress(false), 1500);
    };

    return (
        <div
            style={{
                padding: "20px",
                fontSize: "18px",
                display: "flex",
                flexDirection: "column",
                gap: "16px"
            }}
        >
            <h2 style={{color: "#6b7280", margin: 0}}>شمارنده: {count}</h2>

            <button
                onClick={()=> changeBehavior()}
                style={{
                    padding: "12px 16px",
                    borderRadius: "8px",
                    border: "none",
                    background: "#0a84ff",
                    color: "white",
                    fontSize: "16px",
                    cursor: "pointer"
                }}
            >
                تغییر رفتار دکمه
            </button>

            <button
                onClick={showLoader}
                style={{
                    padding: "12px 16px",
                    borderRadius: "8px",
                    border: "none",
                    background: "#e5e7eb",
                    color: "#111827",
                    fontSize: "16px",
                    cursor: "pointer"
                }}
            >
                نمایش لودر
            </button>
        </div>

    );
}
```

# 🔹 Vanilla JS

```javascript
window.Eitaa?.WebApp.MainButton.show()

const notification = () => {
    alert("من دکمه اصلی هستم!")
}

if (window.location.pathname === "/") {
    window.Eitaa?.WebApp.MainButton.hide();
}

window.Eitaa?.WebApp.MainButton.onClick(notification)
window.Eitaa?.WebApp.MainButton.offClick(notification)
```

# 🔹 Vue (Composition API)

```javascript
<script setup>
    import { onMounted, onUnmounted } from "vue";

    const onClick = () => console.log("کلیک شد!");

    onMounted(() => {
    window.Eitaa?.WebApp.MainButton.setParams({
        text: "ادامه",
        backgroundColor: "#0a84ff",
        color: "#ffffff",
    });

    window.Eitaa?.WebApp.MainButton.onClick(onClick);
    window.Eitaa?.WebApp.MainButton.show();
});

    onUnmounted(() => {
    window.Eitaa?.WebApp.MainButton.offClick(onClick);
    window.Eitaa?.WebApp.MainButton.hide();
});
</script>

<template>
    <div>صفحه من</div>
</template>
```

# 🔹 Angular

```typescript
import { Component, OnInit, OnDestroy } from '@angular/core';

@Component({
    selector: 'app-bottom-button',
    template: ''
})
export class BottomButtonComponent implements OnInit, OnDestroy {

    onClick = () => console.log("کلیک شد!");

    ngOnInit() {
        window.Eitaa?.WebApp.MainButton.setParams({
            text: "ادامه",
            backgroundColor: "#0a84ff",
            color: "#ffffff"
        });

        window.Eitaa?.WebApp.MainButton.onClick(this.onClick);
        window.Eitaa?.WebApp.MainButton.show();
    }

    ngOnDestroy() {
        window.Eitaa?.WebApp.MainButton.offClick(this.onClick);
        window.Eitaa?.WebApp.MainButton.hide();
    }
}
```

# 🔹 Svelte

```svelte
<script>
  import { onMount, onDestroy } from "svelte";

  const onClick = () => console.log("کلیک شد!");

  onMount(() => {
    window.Eitaa?.WebApp.MainButton.setParams({
      text: "ادامه",
      color: "#fff",
      backgroundColor: "#0a84ff"
    });

    window.Eitaa?.WebApp.MainButton.show();
    window.Eitaa?.WebApp.MainButton.onClick(onClick);
  });

  onDestroy(() => {
    window.Eitaa?.WebApp.MainButton.offClick(onClick);
    window.Eitaa?.WebApp.MainButton.hide();
  });
</script>

<div>صفحه من</div>
```
