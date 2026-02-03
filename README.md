# Telegram Tag Bot + Django — запись на футбол и формирование команд

Проект для организации футбольных игр: Telegram-бот собирает записи в чате («+» / «-»), веб-приложение на Django — выбор игроков, формирование равных команд, расписание игр и админка.

**Лицензия:** [MIT](LICENSE) — можно свободно использовать, изменять и распространять.

---

## Что входит в проект

- **Telegram-бот** (`bot.py`) — запись на игру в чате («+» / «-»), сбор участников, интеграция с веб-приложением.
- **Django-приложение** — выбор игроков, балансировка команд по рейтингу, расписание, записи на игры, админка.
- **Автогенерация составов** — каждую среду в 12:00 МСК (APScheduler) синхронизация записей из чата и формирование команд.

---

## Быстрый старт

### 1. Клонирование и окружение

```bash
git clone https://github.com/jedemdasseine/telegram-tag-bot.git
cd telegram-tag-bot
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
```

### 2. Переменные окружения

Скопируйте `.env.example` в `.env` и заполните:

```
BOT_TOKEN=токен_от_@BotFather
CHAT_ID=id_чата_группы
```

**Как получить ID чата:** добавьте в группу бота [@userinfobot](https://t.me/userinfobot) — он покажет ID.

### 3. Django: миграции и данные

```bash
python manage.py migrate
python manage.py load_players
python manage.py create_admin_user
```

### 4. Запуск

**Веб-приложение:**

```bash
python manage.py runserver
```

Откройте: http://localhost:8000

**Telegram-бот** (в отдельном терминале):

```bash
python bot.py
```

---

## Публикация на GitHub

1. Создайте репозиторий на [github.com/new](https://github.com/new) (имя: `telegram-tag-bot`, пустой).
2. В папке проекта выполните:
   ```powershell
   .\publish_to_github.ps1
   ```
3. Если нужна авторизация: установите GitHub CLI (`winget install GitHub.cli`), выполните `gh auth login` (вход через браузер), затем снова запустите скрипт.

---

## Документация

- **[README_DJANGO.md](README_DJANGO.md)** — веб-сервис Django: структура, команды, расписание, запись через Telegram, админка, деплой.

---

## Лицензия

MIT License. Проект открытый: можно использовать, изменять и распространять с сохранением текста лицензии и указанием авторства. Подробности — в файле [LICENSE](LICENSE).
