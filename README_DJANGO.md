# Django: запуск, команды, Telegram

Практическое руководство по веб-приложению. Правила продукта и слои кода — в **[ARCHITECTURE.md](ARCHITECTURE.md)** (канон v0.1). Краткий обзор — в [README.md](README.md).

---

## Быстрый старт

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py load_players
python manage.py create_admin_user   # опционально: admin / admin
python manage.py runserver 0.0.0.0:8000
```

Сайт: http://localhost:8000  
Админка: http://localhost:8000/admin

На Windows удобно: `.\run.ps1` (меню: Django, бот, ngrok, команды).

---

## Telegram Mini App

Тот же URL работает в браузере и в WebView Telegram. При открытии из Telegram: `expand`, цвета темы, BackButton, подтверждение закрытия.

**Локально через ngrok:**

1. `winget install ngrok.ngrok`, authtoken с [dashboard.ngrok.com](https://dashboard.ngrok.com).
2. `.\run.ps1 4` — Django + HTTPS-туннель.
3. В [@BotFather](https://t.me/BotFather) → Mini Apps → Menu Button → URL вида `https://xxxx.ngrok-free.app/`.

На бесплатном ngrok при первом заходе может быть страница «Visit Site». Данные пользователя: `window.Telegram.WebApp.initData` ([валидация](https://core.telegram.org/bots/webapps#validating-data-received-via-the-mini-app)).

---

## Недельный цикл (как в коде)

| Когда (МСК) | Действие |
|-------------|----------|
| **пн 12:00** | Открывается запись в чате; планировщик: `sync_signups` |
| **пн 12:00 – ср 20:00** | «+» / «−» в чате → `signups_next.json`; на сайте — отметка «Оплатил» |
| **ср 20:00** | `generate_teams` → составы (приоритет оплатившим) + сообщение в Telegram |
| **пт ~20:30** | Игра (время на UI) |

Формат финального состава: **18 игроков** (2 вратаря + 16 полевых/запасных), **одна игра на дату**.

Записи из чата появляются в Django после `sync_signups` или `generate_teams` (не мгновенно).

---

## Планировщик

При старте Django (`runserver` / gunicorn) в `teams.apps` поднимается APScheduler:

1. понедельник 12:00 МСК → `sync_signups`
2. среда 20:00 МСК → `generate_teams`

Отключить встроенный: `TEAMS_NO_EMBEDDED_SCHEDULER=1`.

Отдельный процесс:

```bash
python manage.py run_scheduler
```

Вручную:

```bash
python manage.py sync_signups
python manage.py generate_teams
python manage.py generate_teams --dry-run
python manage.py generate_teams --date 2026-02-07
```

После успешной генерации составы уходят в чат (`BOT_TOKEN` + `CHAT_ID`). С сайта — кнопка «Отправить в Telegram» на карточке игры.

---

## Запись через Telegram

В групповом чате (`CHAT_ID` в `.env`):

- **+** — записаться, **−** — снять запись (только в окне пн 12:00 – ср 20:00 МСК);
- **/join** — попасть в общий список участников (в любое время).

Данные пишутся в `signups_next.json`.

### Наполнить базу участников

1. Люди пишут `/join` или `+` в окне записи.
2. `python manage.py create_players_from_signups` — создать/обновить игроков с Telegram ID.
3. Либо `python manage.py show_signups` → правка файла → `import_telegram_players`.

### Привязка Telegram → Player

Порядок при синхронизации:

1. `Player.telegram_id` в БД  
2. `telegram_players.json` (если есть)  
3. Имя из профиля Telegram  

В админке: Игроки → поле **Telegram ID**. Пример JSON: `telegram_players.json.example`.

---

## Команды manage.py

| Команда | Назначение |
|---------|------------|
| `load_players` | Загрузка из `players_db.json` |
| `create_schedule` | Расписание пятниц 20:30 до конца года |
| `sync_signups` | Перенос записей из JSON в `GameSignup` |
| `generate_teams` | Синхронизация + финальные составы (+ Telegram) |
| `show_signups` | Список из `signups_next.json` |
| `create_players_from_signups` | Игроки из записей чата |
| `import_telegram_players файл.txt` | Импорт «Telegram ID — ник» |
| `import_channel_list файл.txt` | Импорт списка канала |
| `create_admin_user` | Суперпользователь admin/admin |
| `health_check` | Проверка БД (`--quiet` — только код выхода) |
| `run_scheduler` | Блокирующий APScheduler |
| `recalculate_player_ratings` | Пересчёт рейтинга 1–5 из навыков |
| `fill_random_lineup YYYY-MM-DD` | Случайные составы на дату (тест) |
| `resize_avatars` | Ресайз аватаров |
| `collectstatic` | Статика для production |

---

## Составы и рейтинг

- На команду: **1 вратарь + 7 полевых + 1 запасной** (итого 9 × 2 = 18).
- Отбор из записей: сначала **оплатившие** (`GameSignup.is_paid`), затем остальные; внутри — по времени записи.
- Балансировка: эффективный рейтинг (базовый `rating` 1–5 + дробь из навыков) — `teams/services/team_balance.py`.
- Рейтинг игрока в БД считается из среднего навыков (`teams/domain/rating.py`), в админке readonly.

Ручной сценарий на сайте: выбрать игроков на главной → «Сформировать команды» → при создании игры отметить «Играл» / «Оплатил».

---

## Структура проекта

```
telegram-tag-bot/
├── football_teams/           # settings/, urls.py, wsgi.py
├── teams/
│   ├── models/               # Player, Game, GamePlayerStats, GameSignup
│   ├── forms/, selectors/, domain/
│   ├── views/                # core, players, games, team_picker
│   ├── services/             # balance, telegram_notify, фасады
│   └── management/commands/
├── templates/teams/
├── static/teams/
├── bot.py
├── players_db.json
└── manage.py
```

Подробнее о слоях: [ARCHITECTURE.md](ARCHITECTURE.md).

---

## Отказоустойчивость

- `GET /health/` — `200` при рабочей БД, иначе `503`; CLI: `health_check`.
- Кэш страниц «Расписание», «Игры», «Статус», «Ролевая модель» — 60 с.
- Повтор записи при блокировке SQLite (до 3 раз); таймаут ожидания блокировки 15 с.
- При `DEBUG=False` и папке `logs/` — лог в `logs/django.log`; шаблон `500.html`.

---

## Production (кратко)

1. `DEBUG=False`, корректный `ALLOWED_HOSTS` (см. `football_teams/settings/production.py`).
2. `python manage.py collectstatic`
3. Суперпользователь: `createsuperuser` или `create_admin_user`
4. Планировщик: отдельный `run_scheduler` **или** cron с `TEAMS_NO_EMBEDDED_SCHEDULER=1`
5. В `.env`: `BOT_TOKEN`, `CHAT_ID`

Варианты: PythonAnywhere, Heroku (`gunicorn football_teams.wsgi`), VPS (Nginx + Gunicorn + systemd).

---

## Роли

- Участники: Выбор игроков, Статус, Расписание, Игры, Вход.
- Staff: вкладка «Администратор» → `/admin/`.

Страница «Ролевая модель» — в подвале сайта.

---

## Лицензия

[MIT](LICENSE).
