/* Eitaa Mini-App integration for the shop frontend. */
(function () {
    'use strict';

    var body = document.body;
    var authUrl = body.getAttribute('data-auth-url');
    var meUrl = body.getAttribute('data-me-url');
    var webApp = window.Eitaa && window.Eitaa.WebApp ? window.Eitaa.WebApp : null;

    function getCsrfToken() {
        var meta = document.querySelector('meta[name="csrf-token"]');
        return meta ? meta.getAttribute('content') : '';
    }

    function setUserBadge(fullName) {
        var badge = document.getElementById('user-badge');
        var text = document.getElementById('user-badge-text');
        if (!badge || !text) {
            return;
        }
        if (fullName) {
            text.textContent = fullName;
            badge.classList.add('is-authenticated');
        } else {
            text.textContent = 'کاربر مهمان';
            badge.classList.remove('is-authenticated');
        }
    }

    function authenticate(initData) {
        if (!authUrl || !initData) {
            return Promise.resolve(null);
        }
        return fetch(authUrl, {
            method: 'POST',
            credentials: 'same-origin',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({ initData: initData })
        })
            .then(function (response) {
                return response.json().catch(function () {
                    return { ok: false };
                });
            })
            .then(function (payload) {
                if (payload && payload.ok && payload.user) {
                    setUserBadge(payload.user.full_name || payload.user.username || 'کاربر ایتا');
                    return payload.user;
                }
                return null;
            })
            .catch(function () {
                return null;
            });
    }

    function restoreSession() {
        if (!meUrl) {
            return Promise.resolve(null);
        }
        return fetch(meUrl, { credentials: 'same-origin' })
            .then(function (response) {
                return response.ok ? response.json() : { ok: false };
            })
            .then(function (payload) {
                if (payload && payload.ok && payload.user) {
                    setUserBadge(payload.user.full_name || payload.user.username || 'کاربر ایتا');
                    return payload.user;
                }
                return null;
            })
            .catch(function () {
                return null;
            });
    }

    function initEitaa() {
        if (!webApp) {
            restoreSession();
            return;
        }

        if (typeof webApp.ready === 'function') {
            webApp.ready();
        }
        if (typeof webApp.expand === 'function') {
            webApp.expand();
        }
        if (typeof webApp.setHeaderColor === 'function') {
            webApp.setHeaderColor('#ffffff');
        }

        var initData = webApp.initData || '';
        if (initData) {
            authenticate(initData).then(function (user) {
                if (!user) {
                    restoreSession();
                }
            });
        } else {
            restoreSession();
        }
    }

    // Open Eitaa post links inside the Eitaa app when available.
    document.addEventListener('click', function (event) {
        var link = event.target.closest ? event.target.closest('[data-eitaa-link]') : null;
        if (!link || !webApp) {
            return;
        }
        var url = link.getAttribute('data-eitaa-link');
        if (!url) {
            return;
        }
        if (typeof webApp.openEitaaLink === 'function') {
            event.preventDefault();
            webApp.openEitaaLink(url);
        } else if (typeof webApp.openLink === 'function') {
            event.preventDefault();
            webApp.openLink(url);
        }
    });

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initEitaa);
    } else {
        initEitaa();
    }
})();
