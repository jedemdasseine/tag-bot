# Архитектура (MVT + слои)

Проект следует классической схеме Django **Model–View–Template** с явным разделением ответственности.

## Слои

| Слой | Путь | Назначение |
|------|------|------------|
| **HTTP (views)** | `teams/views/` | Только запрос/ответ: формы, редиректы, сообщения, вызов селекторов/моделей. |
| **Формы** | `teams/forms/` | Валидация входных данных (в т.ч. POST игр). |
| **Селекторы** | `teams/selectors/` | Сложные read-only запросы и сборка контекста без побочных эффектов. |
| **Домен (без ORM-обёрток)** | `teams/domain/` | Чистые правила: счёт, рейтинг. Не импортировать тяжёлые подмодули из `teams.domain` в скриптах вне Django — только `teams.domain.rating` и т.п. |
| **Модели + менеджеры** | `teams/models/` | Схема БД, `QuerySet`/`Manager`, операции записи (`create_with_teams_post`, `apply_update_from_post`). |
| **Сервисы (совместимость)** | `teams/services/` | Тонкие фасады к моделям; новый код предпочитает модели/формы/селекторы. |
| **Команды** | `teams/management/commands/` | CLI: вызывают те же функции моделей, что и веб (например `replace_game_lineups_from_balanced_teams`). |

## Поток данных (игры)

```text
URL → view → Form (валидация) → Game.objects / Game.* → шаблон
                ↓
         selectors (чтение для detail)
```

## Планировщик APScheduler

- **В процессе веб-сервера** (`runserver` / `gunicorn`): по умолчанию в `teams.apps.TeamsConfig.ready()`.
- **Отключить встроенный**: переменная окружения `TEAMS_NO_EMBEDDED_SCHEDULER=1`.
- **Отдельный процесс**: `python manage.py run_scheduler` (блокирующий процесс, среда 12:00 МСК).

## Telegram-бот (`bot.py`)

Общая формула рейтинга: `from teams.domain.rating import calculate_player_rating` (без Django ORM).

## Зависимости между слоями

- `domain` не импортирует `views` / `forms`.
- `selectors` не пишут в БД (кроме явно оговорённых случаев — лучше избегать).
- `forms` не импортируют `views`.
