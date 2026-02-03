# Telegram бот для периодического тегания пользователя

Бот тегает пользователя @SlakeEC каждые 30 минут в указанном чате.

## 🚀 Быстрый старт

### 1. Создание бота в Telegram

1. Откройте Telegram и найдите [@BotFather](https://t.me/BotFather)
2. Отправьте команду `/newbot`
3. Следуйте инструкциям: придумайте имя и username для бота
4. Сохраните полученный **токен бота** (выглядит как `123456789:ABCdefGHIjklMNOpqrsTUVwxyz`)

### 2. Получение ID чата

**Для группы:**
1. Добавьте бота [@userinfobot](https://t.me/userinfobot) в вашу группу
2. Отправьте любое сообщение в группу
3. Бот ответит с ID группы (выглядит как `-1001234567890`)

**Для личных сообщений:**
1. Добавьте бота [@userinfobot](https://t.me/userinfobot)
2. Отправьте `/start`
3. Бот покажет ваш user_id

### 3. Установка зависимостей

```bash
# Установите Python 3.8+ если еще не установлен

# Установите зависимости
pip install -r requirements.txt
```

### 4. Настройка переменных окружения

1. Скопируйте файл `.env.example` в `.env`:
```bash
cp .env.example .env
```

2. Откройте `.env` и заполните:
```
BOT_TOKEN=ваш_токен_от_BotFather
CHAT_ID=id_чата_где_тегать
```

### 5. Запуск бота

```bash
python bot.py
```

### 6. Управление ботом

После запуска отправьте боту команды:
- `/start` - начать тегать пользователя каждые 30 минут
- `/stop` - остановить тегание
- `/status` - проверить статус работы

## 📦 Развертывание на сервере

### Вариант 1: Локальный сервер / VPS

1. **Установите Python и зависимости:**
```bash
sudo apt update
sudo apt install python3 python3-pip
pip3 install -r requirements.txt
```

2. **Создайте systemd сервис** (для автозапуска):

Создайте файл `/etc/systemd/system/telegram-tag-bot.service`:
```ini
[Unit]
Description=Telegram Tag Bot
After=network.target

[Service]
Type=simple
User=ваш_пользователь
WorkingDirectory=/путь/к/проекту
Environment="PATH=/usr/bin:/usr/local/bin"
ExecStart=/usr/bin/python3 /путь/к/проекту/bot.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

3. **Запустите сервис:**
```bash
sudo systemctl daemon-reload
sudo systemctl enable telegram-tag-bot
sudo systemctl start telegram-tag-bot
sudo systemctl status telegram-tag-bot
```

### Вариант 2: Docker

Создайте `Dockerfile`:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY bot.py .
COPY .env .

CMD ["python", "bot.py"]
```

Запуск:
```bash
docker build -t telegram-tag-bot .
docker run -d --name tag-bot --restart unless-stopped telegram-tag-bot
```

### Вариант 3: Облачные платформы

**Heroku:**
```bash
heroku create your-bot-name
heroku config:set BOT_TOKEN=your_token
heroku config:set CHAT_ID=your_chat_id
git push heroku main
```

**Railway / Render:**
- Загрузите код через Git
- Установите переменные окружения в настройках проекта
- Запустите `python bot.py`

## ⚙️ Настройки

Чтобы изменить интервал тегания, отредактируйте значение в функции `tag_user_periodically()`:
```python
await asyncio.sleep(1800)  # 1800 секунд = 30 минут
```

Чтобы изменить имя пользователя, отредактируйте переменную:
```python
TARGET_USERNAME = '@SlakeEC'
```

## 📝 Логи

Бот логирует все действия в консоль. Для сохранения логов в файл можно использовать:

```bash
python bot.py >> bot.log 2>&1
```

## 📤 Выложить проект на GitHub

1. **Создайте репозиторий** на [github.com/new](https://github.com/new): имя `telegram-tag-bot`, пустой (без README).
2. **Запустите скрипт** в папке проекта:
   ```powershell
   .\publish_to_github.ps1
   ```
3. Если появится запрос авторизации:
   - Установите GitHub CLI: `winget install GitHub.cli`
   - Закройте и откройте терминал
   - Выполните: `gh auth login` → выберите «Login with a web browser» и войдите в GitHub
   - Снова запустите: `.\publish_to_github.ps1`

Готово: проект будет на https://github.com/jedemdasseine/telegram-tag-bot

## 🔧 Устранение проблем

**Бот не отвечает:**
- Проверьте, что токен правильный
- Убедитесь, что бот добавлен в группу (если используется группа)
- Проверьте права бота в группе (может отправлять сообщения)

**Ошибка "Chat not found":**
- Проверьте правильность CHAT_ID
- Убедитесь, что бот добавлен в чат

**Бот не тегает:**
- Убедитесь, что отправили команду `/start`
- Проверьте логи на наличие ошибок

## 📄 Лицензия

MIT
