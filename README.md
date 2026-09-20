# Tag Bot — запись на футбол и формирование команд

Проект для организации футбольных игр: Telegram-бот собирает записи в чате («+» / «−»), веб-приложение на Django — игроки, равные составы (Белые / Черные), расписание, оплата, админка.

**Текущая версия в git:** `v0.1` (см. [ARCHITECTURE.md](ARCHITECTURE.md)).

**Лицензия:** [MIT](LICENSE).

---

## Что уже есть

- **Telegram-бот** (`bot.py`) — запись «+»/«−» в окне **пн 12:00 – ср 20:00 МСК**, `/join` в список участников.
- **Django-сайт** — выбор игроков, балансировка, игры, расписание (пятницы), аватарки, отметка **«Оплатил»**, отправка составов в чат, Mini App.
- **Недельный цикл:**
  - пн 12:00 — `sync_signups` (список записавшихся в Django);
  - ср 20:00 — `generate_teams` (финальные составы с приоритетом оплативших + сообщение в Telegram);
  - пт — игра (время на UI: 20:30 МСК).
- **Формат матча:** 18 игроков (2 вратаря + 16 полевых/запасных), **одна игра на дату**.

Подробности слоёв и правил: **[ARCHITECTURE.md](ARCHITECTURE.md)**.  
Запуск Django, команды, деплой: **[README_DJANGO.md](README_DJANGO.md)**.

---

## Быстрый старт

### 1. Окружение

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
```

### 2. Переменные

Скопируйте `.env.example` → `.env`:

```
BOT_TOKEN=токен_от_@BotFather
CHAT_ID=id_чата_группы_или_канала
```

ID чата: бот [@userinfobot](https://t.me/userinfobot).

### 3. Django

```bash
python manage.py migrate
python manage.py load_players
python manage.py create_admin_user
python manage.py runserver
```

Сайт: http://127.0.0.1:8000  
Админка: http://127.0.0.1:8000/admin (после `create_admin_user`).

### 4. Бот (отдельный терминал)

```bash
python bot.py
```

---

## Документация

| Файл | Содержание |
|------|------------|
| [ARCHITECTURE.md](ARCHITECTURE.md) | Канон: цикл, формат 18, слои MVT, планировщик |
| [README_DJANGO.md](README_DJANGO.md) | Команды, запись через Telegram, деплой, Mini App |
| [AUDIT.md](AUDIT.md) | Исторический аудит (не канон) |
| [ANALYSIS.md](ANALYSIS.md) | Исторические заметки (не канон) |

---

## Лицензия

MIT License — см. [LICENSE](LICENSE).
