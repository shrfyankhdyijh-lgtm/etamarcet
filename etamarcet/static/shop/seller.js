/* Eitaa native integrations for the seller panel (MainButton, HapticFeedback, BackButton). */
(function () {
    'use strict';

    var webApp = window.Eitaa && window.Eitaa.WebApp ? window.Eitaa.WebApp : null;
    var form = document.getElementById('product-form');
    var page = document.getElementById('seller-page');
    var catalogUrl = (form && form.getAttribute('data-catalog-url')) ||
        (page && page.getAttribute('data-catalog-url')) || '/';

    function haptic(type) {
        if (webApp && webApp.HapticFeedback && webApp.HapticFeedback.notificationOccurred) {
            webApp.HapticFeedback.notificationOccurred(type);
        }
    }

    if (webApp && webApp.BackButton) {
        webApp.BackButton.show();
        webApp.BackButton.onClick(function () {
            window.location.href = catalogUrl;
        });
    }

    if (!form) {
        return;
    }

    var submitButton = document.getElementById('submit-button');
    var submitting = false;

    function submitForm() {
        if (submitting) {
            return;
        }
        if (typeof form.reportValidity === 'function' && !form.reportValidity()) {
            haptic('warning');
            return;
        }
        submitting = true;
        haptic('success');
        if (webApp && webApp.MainButton) {
            webApp.MainButton.showProgress();
        }
        form.submit();
    }

    form.addEventListener('submit', function (event) {
        event.preventDefault();
        submitForm();
    });

    if (webApp && webApp.MainButton) {
        // Native button replaces the in-page one inside Eitaa.
        webApp.MainButton.setText(form.getAttribute('data-main-button-text') || 'ثبت نهایی محصول');
        webApp.MainButton.onClick(submitForm);
        webApp.MainButton.show();
        if (submitButton) {
            submitButton.hidden = true;
        }
    }

    if (form.getAttribute('data-has-errors') === '1') {
        haptic('error');
    }
})();
