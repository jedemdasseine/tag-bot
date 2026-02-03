# Tag Bot — запись на футбол и формирование команд

Проект для организации футбольных игр: Telegram-бот собирает записи в чате («+» / «-»), веб-приложение на Django — выбор игроков, формирование равных команд (Белые / Черные), расписание игр и админка.

**Лицензия:** [MIT](LICENSE) — можно свободно использовать, изменять и распространять.

---

## Что входит в проект

- **Telegram-бот** (`bot.py`) — запись на игру в чате («+» / «-»), сбор участников, интеграция с веб-приложением.
- **Django-веб-сервис** — выбор игроков, балансировка команд по рейтингу, расписание (пятницы 20:30), записи на игры, админка. Кроссбраузерная и адаптивная вёрстка; поддержка **Telegram Mini App** — тот же сайт можно открывать из бота кнопкой меню.
- **Автогенерация составов** — каждую среду в 12:00 МСК (APScheduler): синхронизация записей из чата и формирование команд (7 полевых + 1 вратарь в каждой). Запись открывается в понедельник в 12:00 МСК.

---

## Быстрый старт

### 1. Клонирование и окружение

```bash
git clone https://github.com/jedemdasseine/tag-bot.git
cd tag-bot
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

Репозиторий: [github.com/jedemdasseine/tag-bot](https://github.com/jedemdasseine/tag-bot).

1. Создайте репозиторий на [github.com/new](https://github.com/new) (имя: `tag-bot`, пустой), если ещё не создан.
2. В папке проекта выполните:
   ```bash
   git remote set-url origin https://github.com/ВАШ_ЛОГИН/tag-bot.git
   git push -u origin main
   ```
3. Если Git запросит пароль — используйте [Personal Access Token (PAT)](https://github.com/settings/tokens) вместо пароля от аккаунта.

---

## Документация

- **[README_DJANGO.md](README_DJANGO.md)** — веб-сервис Django: структура, команды, расписание, запись через Telegram, админка, деплой.

---

## Лицензия

MIT License. Проект открытый: можно использовать, изменять и распространять с сохранением текста лицензии и указанием авторства. Подробности — в файле [LICENSE](LICENSE).
