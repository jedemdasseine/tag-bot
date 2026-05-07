import asyncio
import logging
import json
import os
import re
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, ErrorEvent
from aiogram.filters import Command
from dotenv import load_dotenv
from typing import Dict, List, Tuple, Any
from zoneinfo import ZoneInfo

# Загружаем переменные окружения
load_dotenv()

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Получаем токен бота из переменных окружения
BOT_TOKEN = os.getenv('BOT_TOKEN')
CHAT_ID = (os.getenv('CHAT_ID') or '').strip() or None

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


@dp.error()
async def global_error_handler(event: ErrorEvent):
    """Перехват необработанных ошибок — бот не падает при сбое в обработчике."""
    logger.error('Ошибка в обработчике: %s', event.exception, exc_info=True)

# Путь к файлу БД
DB_FILE = "players_db.json"
SIGNUPS_FILE = "signups_next.json"
MOSCOW = ZoneInfo("Europe/Moscow")

# База данных игроков (загружается из JSON)
PLAYERS_DB: Dict[str, Dict] = {}

# Список отмеченных игроков для текущей игры
selected_players: List[str] = []

# Настройки пагинации
PLAYERS_PER_PAGE = 12  # Игроков на странице (по 2 в ряд, 6 рядов)
STATUS_PER_PAGE = 15  # Игроков на странице статуса


def load_db() -> Dict[str, Dict]:
    """Загружает базу данных из JSON файла"""
    global PLAYERS_DB
    try:
        if os.path.exists(DB_FILE):
            with open(DB_FILE, 'r', encoding='utf-8') as f:
                PLAYERS_DB = json.load(f)
            logger.info(f'База данных загружена: {len(PLAYERS_DB)} игроков')
        else:
            logger.warning(f'Файл {DB_FILE} не найден, создаю пустую БД')
            PLAYERS_DB = {}
            save_db()
    except Exception as e:
        logger.error(f'Ошибка загрузки БД: {e}')
        PLAYERS_DB = {}
    return PLAYERS_DB


def save_db():
    """Сохраняет базу данных в JSON файл"""
    try:
        with open(DB_FILE, 'w', encoding='utf-8') as f:
            json.dump(PLAYERS_DB, f, ensure_ascii=False, indent=2)
        logger.info('База данных сохранена')
    except Exception as e:
        logger.error(f'Ошибка сохранения БД: {e}')


def _moscow_now() -> datetime:
    return datetime.now(MOSCOW)


def is_signup_open() -> bool:
    """Запись открыта: понедельник 12:00 — среда 12:00 по Москве."""
    now = _moscow_now()
    wd, h = now.weekday(), now.hour
    if wd == 0:
        return h >= 12
    if wd == 1:
        return True
    if wd == 2:
        return h < 12
    return False


def _signup_game_date() -> str:
    """Дата ближайшей пятницы (для окна записи) в формате YYYY-MM-DD."""
    today = _moscow_now().date()
    days = (4 - today.weekday()) % 7
    return (today + timedelta(days=days)).isoformat()


def load_signups() -> Dict[str, Any]:
    """Читает signups_next.json: { game_date, signups: [{ telegram_id, first_name, last_name, username }] }."""
    if not os.path.exists(SIGNUPS_FILE):
        return {"game_date": None, "signups": []}
    try:
        with open(SIGNUPS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f'Ошибка чтения {SIGNUPS_FILE}: {e}')
        return {"game_date": None, "signups": []}


def save_signups(data: Dict[str, Any]) -> None:
    try:
        with open(SIGNUPS_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.error(f'Ошибка записи {SIGNUPS_FILE}: {e}')
        raise


def calculate_player_rating(trophies: int, goals: int) -> int:
    """Вычисляет рейтинг игрока на основе трофеев и голов"""
    return min(1 + (trophies * 2) + goals, 5)


def _resolve_player_from_callback(payload: str) -> str | None:
    """Декодирует callback payload в имя игрока (поддержка индекса и legacy-имени)."""
    players_list = sorted(PLAYERS_DB.keys())
    if re.fullmatch(r"\d+", payload or ""):
        idx = int(payload)
        if 0 <= idx < len(players_list):
            return players_list[idx]
        return None
    return payload if payload in PLAYERS_DB else None


def get_player_emoji(player_name: str) -> str:
    """Возвращает эмодзи для игрока на основе его достижений"""
    player_data = PLAYERS_DB.get(player_name, {})
    emoji = ""
    if player_data.get("trophies", 0) > 0:
        emoji += "🏆" * player_data["trophies"]
    if player_data.get("goals", 0) > 0:
        emoji += "⚽️" * player_data["goals"]
    return emoji if emoji else ""


def create_players_keyboard(page: int = 0) -> InlineKeyboardMarkup:
    """Создает клавиатуру с игроками для выбора"""
    players_list = sorted(PLAYERS_DB.keys())
    total_pages = max(1, (len(players_list) + PLAYERS_PER_PAGE - 1) // PLAYERS_PER_PAGE)
    
    start_idx = page * PLAYERS_PER_PAGE
    end_idx = min(start_idx + PLAYERS_PER_PAGE, len(players_list))
    page_players = players_list[start_idx:end_idx]
    
    keyboard = []
    
    # Создаем кнопки по 2 игрока в ряд
    for i in range(0, len(page_players), 2):
        row = []
        for j in range(2):
            if i + j < len(page_players):
                player = page_players[i + j]
                is_selected = player in selected_players
                emoji = get_player_emoji(player)
                rating = PLAYERS_DB[player].get("rating", 1)
                
                # Формируем текст кнопки
                prefix = "✅ " if is_selected else ""
                button_text = f"{prefix}{player} ⭐{rating}"
                if emoji:
                    button_text += f" {emoji}"
                
                # Обрезаем текст если слишком длинный
                if len(button_text) > 60:
                    button_text = button_text[:57] + "..."
                
                player_idx = players_list.index(player)
                row.append(InlineKeyboardButton(
                    text=button_text,
                    callback_data=f"toggle_{player_idx}"
                ))
        keyboard.append(row)
    
    # Кнопки навигации
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"page_{page-1}"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="Вперед ▶️", callback_data=f"page_{page+1}"))
    if nav_row:
        keyboard.append(nav_row)
    
    # Информационная строка
    info_row = []
    info_row.append(InlineKeyboardButton(
        text=f"📄 Страница {page+1}/{total_pages}",
        callback_data="info"
    ))
    keyboard.append(info_row)
    
    # Кнопки управления
    action_row = []
    if selected_players:
        action_row.append(InlineKeyboardButton(
            text=f"⚽️ Составы ({len(selected_players)})",
            callback_data="make_teams"
        ))
        action_row.append(InlineKeyboardButton(
            text="🗑️ Очистить",
            callback_data="clear_all"
        ))
    if action_row:
        keyboard.append(action_row)
    
    # Кнопка статуса и обновления
    keyboard.append([
        InlineKeyboardButton(
            text="📊 Статус всех",
            callback_data="status_page_0"
        ),
        InlineKeyboardButton(
            text="🔄 Обновить",
            callback_data=f"refresh_{page}"
        )
    ])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def create_status_keyboard(page: int = 0) -> InlineKeyboardMarkup:
    """Создает клавиатуру для страницы статуса игроков"""
    players_list = sorted(PLAYERS_DB.items(), key=lambda x: x[1].get("rating", 1), reverse=True)
    total_pages = max(1, (len(players_list) + STATUS_PER_PAGE - 1) // STATUS_PER_PAGE)
    
    start_idx = page * STATUS_PER_PAGE
    end_idx = min(start_idx + STATUS_PER_PAGE, len(players_list))
    page_players = players_list[start_idx:end_idx]
    
    keyboard = []
    
    # Кнопки навигации
    nav_row = []
    if page > 0:
        nav_row.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"status_page_{page-1}"))
    if page < total_pages - 1:
        nav_row.append(InlineKeyboardButton(text="Вперед ▶️", callback_data=f"status_page_{page+1}"))
    if nav_row:
        keyboard.append(nav_row)
    
    # Информационная строка
    keyboard.append([InlineKeyboardButton(
        text=f"📄 Страница {page+1}/{total_pages}",
        callback_data="info"
    )])
    
    # Кнопка возврата к выбору игроков
    keyboard.append([InlineKeyboardButton(
        text="⚽️ Выбор игроков",
        callback_data="back_to_players_0"
    )])
    
    return InlineKeyboardMarkup(inline_keyboard=keyboard)


def format_players_list_message(page: int = 0) -> str:
    """Форматирует сообщение со списком игроков"""
    players_list = sorted(PLAYERS_DB.keys())
    total_pages = max(1, (len(players_list) + PLAYERS_PER_PAGE - 1) // PLAYERS_PER_PAGE)
    
    message = "⚽️ <b>ВЫБОР ИГРОКОВ ДЛЯ ИГРЫ</b> ⚽️\n\n"
    
    if selected_players:
        message += f"✅ <b>Отмечено: {len(selected_players)}</b>\n"
        total_rating = sum(PLAYERS_DB.get(p, {}).get("rating", 1) for p in selected_players)
        message += f"📊 Общий рейтинг: {total_rating}\n\n"
    
    message += f"👥 Всего игроков: {len(players_list)}\n"
    message += f"📄 Страница {page+1} из {total_pages}\n\n"
    message += "💡 Нажмите на игрока, чтобы отметить/снять отметку"
    
    return message


def format_status_message(page: int = 0) -> str:
    """Форматирует сообщение со статусом всех игроков"""
    players_list = sorted(PLAYERS_DB.items(), key=lambda x: x[1].get("rating", 1), reverse=True)
    total_pages = max(1, (len(players_list) + STATUS_PER_PAGE - 1) // STATUS_PER_PAGE)
    
    start_idx = page * STATUS_PER_PAGE
    end_idx = min(start_idx + STATUS_PER_PAGE, len(players_list))
    page_players = players_list[start_idx:end_idx]
    
    message = "📊 <b>СТАТУС ВСЕХ ИГРОКОВ</b> 📊\n\n"
    message += f"👥 Всего игроков: {len(players_list)}\n"
    message += f"📄 Страница {page+1} из {total_pages}\n\n"
    
    # Группируем по рейтингу
    for player_name, player_data in page_players:
        rating = player_data.get("rating", 1)
        trophies = player_data.get("trophies", 0)
        goals = player_data.get("goals", 0)
        emoji = get_player_emoji(player_name)
        
        # Формируем строку статуса
        status_line = f"<b>{player_name}</b> ⭐{rating}"
        if trophies > 0 or goals > 0:
            status_line += f" | 🏆{trophies} ⚽️{goals}"
        if emoji:
            status_line += f" {emoji}"
        
        message += status_line + "\n"
    
    message += "\n💡 Сортировка по рейтингу (от большего к меньшему)"
    
    return message


# В каждой команде: 8 полевых + 1 вратарь (если есть) — 18 игроков
FIELD_PLAYERS_PER_TEAM = 8
GOALKEEPERS_PER_TEAM = 1


def balance_teams(players: List[str]) -> Tuple[List[str], List[str], int]:
    """
    Балансировка команд: по 8 полевых и до 1 вратаря в каждой команде (18 игроков).
    Вратарь в JSON: "goalkeeper": true у игрока.
    """
    if len(players) < 2:
        return players, [], 0

    def rating(p):
        return PLAYERS_DB.get(p, {}).get("rating", 1)

    def is_goalkeeper(p):
        return PLAYERS_DB.get(p, {}).get("goalkeeper", False)

    goalkeepers = sorted([p for p in players if is_goalkeeper(p)], key=rating, reverse=True)
    field_players = sorted([p for p in players if not is_goalkeeper(p)], key=rating, reverse=True)
    field_players = field_players[: FIELD_PLAYERS_PER_TEAM * 2]

    team1_field: List[str] = []
    team2_field: List[str] = []
    team1_rating = 0
    team2_rating = 0

    for player in field_players:
        r = rating(player)
        if len(team1_field) >= FIELD_PLAYERS_PER_TEAM:
            team2_field.append(player)
            team2_rating += r
        elif len(team2_field) >= FIELD_PLAYERS_PER_TEAM:
            team1_field.append(player)
            team1_rating += r
        elif team1_rating <= team2_rating:
            team1_field.append(player)
            team1_rating += r
        else:
            team2_field.append(player)
            team2_rating += r

    team1 = list(team1_field)
    team2 = list(team2_field)
    if len(goalkeepers) >= 2:
        team1.append(goalkeepers[0])
        team2.append(goalkeepers[1])
        team1_rating += rating(goalkeepers[0])
        team2_rating += rating(goalkeepers[1])
    elif len(goalkeepers) == 1:
        if team1_rating <= team2_rating:
            team1.append(goalkeepers[0])
            team1_rating += rating(goalkeepers[0])
        else:
            team2.append(goalkeepers[0])
            team2_rating += rating(goalkeepers[0])

    difference = abs(team1_rating - team2_rating)
    return team1, team2, difference


def format_team_message(team1: List[str], team2: List[str], difference: int) -> str:
    """Форматирует сообщение с составами команд"""
    team1_rating = sum(PLAYERS_DB.get(p, {}).get("rating", 1) for p in team1)
    team2_rating = sum(PLAYERS_DB.get(p, {}).get("rating", 1) for p in team2)
    
    message = "⚽️ <b>СОСТАВЫ КОМАНД</b> ⚽️\n\n"
    message += f"🔵 <b>Белые</b> (Рейтинг: {team1_rating})\n"
    for i, player in enumerate(team1, 1):
        rating = PLAYERS_DB.get(player, {}).get("rating", 1)
        emoji = get_player_emoji(player)
        message += f"{i}. {player} ⭐{rating} {emoji}\n"
    
    message += f"\n🔴 <b>Черные</b> (Рейтинг: {team2_rating})\n"
    for i, player in enumerate(team2, 1):
        rating = PLAYERS_DB.get(player, {}).get("rating", 1)
        emoji = get_player_emoji(player)
        message += f"{i}. {player} ⭐{rating} {emoji}\n"
    
    message += f"\n📊 Разница в рейтинге: {difference} очков"
    
    if difference == 0:
        message += " ✅ ИДЕАЛЬНЫЙ БАЛАНС!"
    elif difference <= 2:
        message += " ✅ Отличный баланс!"
    elif difference <= 5:
        message += " ✅ Хороший баланс"
    else:
        message += " ⚠️ Можно улучшить"
    
    return message


@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Команда для начала работы с ботом"""
    await show_players_list(message, page=0)


@dp.message(Command("players"))
async def cmd_players(message: Message):
    """Показать список игроков с кнопками"""
    await show_players_list(message, page=0)


async def show_players_list(message: Message, page: int = 0):
    """Показать список игроков с кнопками"""
    msg_text = format_players_list_message(page)
    keyboard = create_players_keyboard(page)
    
    await message.answer(msg_text, reply_markup=keyboard, parse_mode='HTML')


@dp.callback_query(lambda c: c.data.startswith("toggle_"))
async def toggle_player(callback: CallbackQuery):
    """Переключить отметку игрока"""
    global selected_players
    
    payload = callback.data.replace("toggle_", "", 1)
    player_name = _resolve_player_from_callback(payload)

    if not player_name:
        await callback.answer("❌ Игрок не найден!", show_alert=True)
        return
    
    if player_name in selected_players:
        selected_players.remove(player_name)
        action = "удален"
    else:
        selected_players.append(player_name)
        action = "добавлен"
    
    rating = PLAYERS_DB[player_name].get("rating", 1)
    await callback.answer(f"✅ {player_name} {action} ⭐{rating}")
    
    # Определяем текущую страницу
    current_page = 0
    if callback.message and callback.message.reply_markup:
        for row in callback.message.reply_markup.inline_keyboard:
            for button in row:
                if button.callback_data and button.callback_data.startswith("refresh_"):
                    try:
                        current_page = int(button.callback_data.replace("refresh_", ""))
                    except ValueError:
                        pass
    
    msg_text = format_players_list_message(current_page)
    keyboard = create_players_keyboard(current_page)
    
    try:
        await callback.message.edit_text(msg_text, reply_markup=keyboard, parse_mode='HTML')
    except Exception as e:
        logger.error("Ошибка обновления сообщения: %s", e)


@dp.callback_query(lambda c: c.data.startswith("page_"))
async def change_page(callback: CallbackQuery):
    """Переключение страницы выбора игроков"""
    try:
        page = int(callback.data.replace("page_", ""))
    except ValueError:
        page = 0
    
    msg_text = format_players_list_message(page)
    keyboard = create_players_keyboard(page)
    
    await callback.message.edit_text(msg_text, reply_markup=keyboard, parse_mode='HTML')
    await callback.answer()


@dp.callback_query(lambda c: c.data.startswith("status_page_"))
async def show_status_page(callback: CallbackQuery):
    """Показать страницу статуса игроков"""
    try:
        page = int(callback.data.replace("status_page_", ""))
    except ValueError:
        page = 0
    
    msg_text = format_status_message(page)
    keyboard = create_status_keyboard(page)
    
    await callback.message.edit_text(msg_text, reply_markup=keyboard, parse_mode='HTML')
    await callback.answer()


@dp.callback_query(lambda c: c.data.startswith("back_to_players_"))
async def back_to_players(callback: CallbackQuery):
    """Вернуться к выбору игроков"""
    try:
        page = int(callback.data.replace("back_to_players_", ""))
    except ValueError:
        page = 0
    
    msg_text = format_players_list_message(page)
    keyboard = create_players_keyboard(page)
    
    await callback.message.edit_text(msg_text, reply_markup=keyboard, parse_mode='HTML')
    await callback.answer()


@dp.callback_query(lambda c: c.data.startswith("refresh_"))
async def refresh_list(callback: CallbackQuery):
    """Обновить список игроков"""
    try:
        page = int(callback.data.replace("refresh_", ""))
    except ValueError:
        page = 0
    
    msg_text = format_players_list_message(page)
    keyboard = create_players_keyboard(page)
    
    await callback.message.edit_text(msg_text, reply_markup=keyboard, parse_mode='HTML')
    await callback.answer("🔄 Список обновлен")


@dp.callback_query(lambda c: c.data == "make_teams")
async def make_teams_callback(callback: CallbackQuery):
    """Сформировать команды из отмеченных игроков"""
    global selected_players
    
    if len(selected_players) < 2:
        await callback.answer("❌ Нужно минимум 2 игрока!", show_alert=True)
        return
    
    if len(selected_players) % 2 != 0:
        await callback.answer(
            f"⚠️ Нечетное количество игроков ({len(selected_players)})",
            show_alert=True
        )
        return
    
    team1, team2, difference = balance_teams(selected_players)
    teams_message = format_team_message(team1, team2, difference)
    
    await callback.message.answer(teams_message, parse_mode='HTML')
    await callback.answer("✅ Команды сформированы!")


@dp.callback_query(lambda c: c.data == "clear_all")
async def clear_all_callback(callback: CallbackQuery):
    """Очистить список отмеченных игроков"""
    global selected_players
    
    count = len(selected_players)
    selected_players.clear()
    
    await callback.answer(f"🗑️ Удалено {count} игроков")
    
    # Обновляем сообщение
    current_page = 0
    if callback.message and callback.message.reply_markup:
        for row in callback.message.reply_markup.inline_keyboard:
            for button in row:
                if button.callback_data and button.callback_data.startswith("refresh_"):
                    try:
                        current_page = int(button.callback_data.replace("refresh_", ""))
                    except ValueError:
                        pass
    
    msg_text = format_players_list_message(current_page)
    keyboard = create_players_keyboard(current_page)
    
    try:
        await callback.message.edit_text(msg_text, reply_markup=keyboard, parse_mode='HTML')
    except Exception as e:
        logger.error("Ошибка обновления сообщения: %s", e)


@dp.callback_query(lambda c: c.data == "info")
async def info_callback(callback: CallbackQuery):
    """Информация о текущем состоянии"""
    await callback.answer(f"Отмечено: {len(selected_players)} игроков")


@dp.message(Command("status"))
async def cmd_status(message: Message):
    """Показать статус всех игроков"""
    msg_text = format_status_message(0)
    keyboard = create_status_keyboard(0)
    
    await message.answer(msg_text, reply_markup=keyboard, parse_mode='HTML')


@dp.message(Command("list"))
async def cmd_list(message: Message):
    """Показать список отмеченных игроков"""
    global selected_players
    
    if not selected_players:
        await message.reply("📋 Список пуст. Используйте /players для выбора игроков")
        return
    
    message_text = f"📋 <b>Отмеченные игроки ({len(selected_players)}):</b>\n\n"
    total_rating = 0
    
    for i, player in enumerate(selected_players, 1):
        rating = PLAYERS_DB.get(player, {}).get("rating", 1)
        emoji = get_player_emoji(player)
        total_rating += rating
        message_text += f"{i}. {player} ⭐{rating} {emoji}\n"
    
    message_text += f"\n📊 Общий рейтинг: {total_rating}"
    
    await message.reply(message_text, parse_mode='HTML')


@dp.message(Command("teams"))
async def cmd_teams(message: Message):
    """Сформировать равные команды"""
    global selected_players
    
    if len(selected_players) < 2:
        await message.reply("❌ Нужно минимум 2 игрока! Используйте /players для выбора")
        return
    
    if len(selected_players) % 2 != 0:
        await message.reply(
            f"⚠️ Нечетное количество игроков ({len(selected_players)}). "
            f"Выберите четное количество, чтобы сформировать составы."
        )
        return
    
    team1, team2, difference = balance_teams(selected_players)
    teams_message = format_team_message(team1, team2, difference)
    
    await message.reply(teams_message, parse_mode='HTML')


@dp.message(Command("clear"))
async def cmd_clear(message: Message):
    """Очистить список игроков"""
    global selected_players
    
    count = len(selected_players)
    selected_players.clear()
    await message.reply(f"🗑️ Список очищен! Удалено игроков: {count}")


@dp.message(Command("help"))
async def cmd_help(message: Message):
    """Показать справку"""
    help_text = """
⚽️ <b>БОТ ДЛЯ ФОРМИРОВАНИЯ РАВНЫХ СОСТАВОВ</b> ⚽️

<b>Команды:</b>
/start или /players - Открыть список игроков с кнопками
/status - Показать статус всех игроков
/list - Показать отмеченных игроков
/teams - Сформировать равные команды
/clear - Очистить список игроков
/signup_list - Список записавшихся на игру (в чате пишите + или -)
/join - Добавить себя в общий список участников (в любое время; потом запись по +)
/help - Показать эту справку

<b>Общий список участников:</b>
Напишите в чат <b>/join</b> — попасть в список. Потом админ запускает create_players_from_signups — и запись по «+» на игру будет работать.

<b>Запись на игру в чате:</b>
Запись открыта с понедельника 12:00 до среды 12:00 по Москве.
Напишите в чат <b>+</b> — записаться, <b>-</b> — отменить запись.

<b>Как использовать:</b>
1. Нажмите /players
2. Отмечайте игроков кнопками
3. Нажмите "⚽️ Составы" для формирования команд
4. Нажмите "📊 Статус всех" для просмотра статистики

<b>Алгоритм:</b>
Бот автоматически распределяет игроков по рейтингу для максимально равных команд.
"""
    await message.reply(help_text, parse_mode='HTML')


@dp.message(Command("join"))
async def cmd_join(message: Message):
    """
    В групповом чате: добавить себя в общий список участников (в любое время).
    Потом запись на игру по «+» будет работать. Данные попадают в signups_next.json,
    затем админ запускает: python manage.py create_players_from_signups
    """
    if not CHAT_ID or str(message.chat.id) != str(CHAT_ID).strip():
        return
    uid = str(message.from_user.id) if message.from_user else None
    if not uid:
        await message.reply("❌ Не удалось определить пользователя.")
        return
    first_name = (message.from_user.first_name or "").strip()
    last_name = (message.from_user.last_name or "").strip()
    username = (message.from_user.username or "")
    if username:
        username = "@" + username
    display = first_name + (" " + last_name if last_name else "")

    game_date = _signup_game_date()
    data = load_signups()
    if data.get("game_date") != game_date:
        data = {"game_date": game_date, "signups": []}
    signups = data["signups"]
    for s in signups:
        if str(s.get("telegram_id")) == uid:
            await message.reply(
                f"✅ Вы уже в списке участников. Всего в списке: {len(signups)}. "
                "На игру записывайтесь, написав + в чате (пн 12:00 — ср 12:00 МСК)."
            )
            return
    signups.append({
        "telegram_id": uid,
        "first_name": first_name,
        "last_name": last_name,
        "username": username,
    })
    try:
        save_signups(data)
    except Exception:
        await message.reply("❌ Не удалось сохранить список участников. Попробуйте позже.")
        return
    await message.reply(
        f"✅ {display or uid} добавлен в список участников ({len(signups)}). "
        "На игру записывайтесь, написав + в чате (пн 12:00 — ср 12:00 МСК)."
    )


@dp.message(F.text.in_(["+", "-"]))
async def handle_plus_minus(message: Message):
    """
    В групповом чате: + — записаться на игру, - — отменить запись.
    Запись открыта с понедельника 12:00 до среды 12:00 по Москве.
    """
    if not CHAT_ID or str(message.chat.id) != str(CHAT_ID).strip():
        return
    text = (message.text or "").strip()

    if not is_signup_open():
        await message.reply(
            "⏳ Запись закрыта. Открывается в понедельник в 12:00 по Москве "
            "и закрывается в среду в 12:00."
        )
        return

    game_date = _signup_game_date()
    data = load_signups()
    if data.get("game_date") != game_date:
        data = {"game_date": game_date, "signups": []}
    signups = data["signups"]
    uid = str(message.from_user.id) if message.from_user else None
    if not uid:
        await message.reply("❌ Не удалось определить пользователя.")
        return

    first_name = (message.from_user.first_name or "").strip()
    last_name = (message.from_user.last_name or "").strip()
    username = (message.from_user.username or "")
    if username:
        username = "@" + username
    display = first_name + (" " + last_name if last_name else "")

    if text == "+":
        for s in signups:
            if str(s.get("telegram_id")) == uid:
                await message.reply(f"✅ Вы уже в списке на игру {game_date}. Всего записано: {len(signups)}")
                return
        signups.append({
            "telegram_id": uid,
            "first_name": first_name,
            "last_name": last_name,
            "username": username,
        })
        try:
            save_signups(data)
        except Exception:
            await message.reply("❌ Не удалось сохранить запись. Попробуйте позже.")
            return
        await message.reply(
            f"✅ {display or uid} записан на игру {game_date}. Всего записано: {len(signups)}"
        )
        return

    if text == "-":
        new_signups = [s for s in signups if str(s.get("telegram_id")) != uid]
        if len(new_signups) == len(signups):
            await message.reply("ℹ️ Вас не было в списке.")
            return
        data["signups"] = new_signups
        try:
            save_signups(data)
        except Exception:
            await message.reply("❌ Не удалось отменить запись. Попробуйте позже.")
            return
        await message.reply(f"✅ Запись отменена. Осталось записано: {len(new_signups)}")


@dp.message(Command("signup_list"))
async def cmd_signup_list(message: Message):
    """Показать список записавшихся на ближайшую игру и статус записи."""
    game_date = _signup_game_date()
    data = load_signups()
    if data.get("game_date") != game_date:
        data = {"game_date": game_date, "signups": []}
    signups = data["signups"]
    open_status = "открыта" if is_signup_open() else "закрыта"
    lines = [
        f"📋 <b>Запись на игру {game_date}</b>",
        f"Статус записи: <b>{open_status}</b>",
        f"Запись: понедельник 12:00 — среда 12:00 (МСК).",
        "",
        f"Записано: <b>{len(signups)}</b>",
    ]
    for i, s in enumerate(signups, 1):
        name = (s.get("first_name") or "").strip()
        last = (s.get("last_name") or "").strip()
        if last:
            name += " " + last
        un = s.get("username") or ""
        if un and not un.startswith("@"):
            un = "@" + un
        uid = s.get("telegram_id") or "?"
        lines.append(f"{i}. {name or uid} {un}")
    text = "\n".join(lines)
    await message.reply(text, parse_mode='HTML')


async def main():
    """Главная функция для запуска бота"""
    logger.info('Запуск бота для формирования составов...')
    
    # Загружаем базу данных
    load_db()
    
    # Проверяем наличие необходимых переменных
    if not BOT_TOKEN:
        logger.error('BOT_TOKEN не установлен! Проверьте файл .env')
        return
    
    if not CHAT_ID:
        logger.error('CHAT_ID не установлен! Проверьте файл .env')
        return
    
    try:
        # Проверяем доступность чата (не блокируем запуск при ошибке)
        chat_id_clean = str(CHAT_ID).strip()
        try:
            chat_info = await bot.get_chat(chat_id=chat_id_clean)
            logger.info(f'Чат найден: {chat_info.title if hasattr(chat_info, "title") else "личный чат"}')
        except Exception as e:
            logger.warning(f'Чат {chat_id_clean} недоступен: {e}')
            logger.warning('Тегирование в группе не будет работать. Проверьте CHAT_ID и добавьте бота в чат.')
        
        logger.info('Бот готов к работе!')
        logger.info(f'В базе данных: {len(PLAYERS_DB)} игроков')
        
        # Запускаем polling
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f'Ошибка при запуске бота: {e}')
        raise
    finally:
        await bot.session.close()


if __name__ == '__main__':
    import sys
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info('Бот остановлен (Ctrl+C)')
        sys.exit(0)
    except Exception as e:
        logger.exception('Критическая ошибка: %s', e)
        sys.exit(1)
