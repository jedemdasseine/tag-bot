/**
 * Поддержка Telegram Mini App (Web App).
 * При открытии сайта из Telegram: разворачиваем на весь экран, подставляем тему, включаем BackButton.
 * В обычном браузере код не выполняется (window.Telegram?.WebApp отсутствует).
 */
(function () {
    'use strict';

    function initTelegramWebApp() {
        var WebApp = window.Telegram && window.Telegram.WebApp;
        if (!WebApp) return;

        WebApp.ready();
        WebApp.expand();

        document.body.classList.add('telegram-mini-app');
        document.body.setAttribute('data-telegram-mini-app', 'true');

        if (WebApp.themeParams) {
            var bg = WebApp.themeParams.bg_color;
            var text = WebApp.themeParams.text_color;
            var hint = WebApp.themeParams.hint_color;
            var link = WebApp.themeParams.link_color;
            var button = WebApp.themeParams.button_color;
            var buttonText = WebApp.themeParams.button_text_color;
            if (bg) document.documentElement.style.setProperty('--tg-theme-bg-color', bg);
            if (text) document.documentElement.style.setProperty('--tg-theme-text-color', text);
            if (hint) document.documentElement.style.setProperty('--tg-theme-hint-color', hint);
            if (link) document.documentElement.style.setProperty('--tg-theme-link-color', link);
            if (button) document.documentElement.style.setProperty('--tg-theme-button-color', button);
            if (buttonText) document.documentElement.style.setProperty('--tg-theme-button-text-color', buttonText);
        }

        if (WebApp.BackButton) {
            var path = window.location.pathname || '/';
            var isHome = path === '/' || path === '/index/' || path.match(/^\/?\s*$/);
            if (!isHome) {
                WebApp.BackButton.show();
                WebApp.BackButton.onClick(function () {
                    if (window.history.length > 1) {
                        window.history.back();
                    } else {
                        WebApp.close();
                    }
                });
            } else {
                WebApp.BackButton.hide();
            }
        }

        if (WebApp.enableClosingConfirmation) {
            WebApp.enableClosingConfirmation();
        }

        if (WebApp.initData) {
            var apiUrl = '/api/auth/telegram/';
            var csrfToken = document.cookie.replace(/(?:(?:^|.*;\s*)csrftoken\s*=\s*([^;]*).*$)|^.*$/, '$1');
            fetch(apiUrl, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                credentials: 'same-origin',
                body: JSON.stringify({ init_data: WebApp.initData })
            }).then(function (r) { return r.json(); }).then(function (data) {
                if (data.ok && data.player_id) {
                    document.body.setAttribute('data-telegram-player-id', data.player_id);
                }
            }).catch(function () {});
        }
    }

    function runWhenReady() {
        if (window.Telegram && window.Telegram.WebApp) {
            initTelegramWebApp();
        } else if (document.readyState === 'loading') {
            document.addEventListener('DOMContentLoaded', runWhenReady);
        } else {
            setTimeout(runWhenReady, 50);
        }
    }
    runWhenReady();
})();
