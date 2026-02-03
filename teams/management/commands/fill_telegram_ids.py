"""
Заполнение telegram_id по telegram_username для всех игроков.

Использование:
  python manage.py fill_telegram_ids --dry-run  # показать, что будет заполнено
  python manage.py fill_telegram_ids             # заполнить
"""
import os
import json
import asyncio
from pathlib import Path
from django.core.management.base import BaseCommand
from teams.models import Player

try:
    from aiogram import Bot
    from aiogram.exceptions import TelegramBadRequest, TelegramAPIError
    AIOGRAM_AVAILABLE = True
except ImportError:
    AIOGRAM_AVAILABLE = False

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
SIGNUPS_FILE = PROJECT_ROOT / "signups_next.json"
TELEGRAM_PLAYERS_FILE = PROJECT_ROOT / "telegram_players.json"


class Command(BaseCommand):
    help = 'Заполняет telegram_id по telegram_username для всех игроков из доступных источников'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Только показать, какие ID будут заполнены, без сохранения',
        )

    def load_signups_data(self):
        """Загружает данные из signups_next.json."""
        if not SIGNUPS_FILE.exists():
            return {}
        try:
            with open(SIGNUPS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'Ошибка чтения signups_next.json: {e}'))
            return {}

    def load_telegram_players(self):
        """Загружает данные из telegram_players.json."""
        if not TELEGRAM_PLAYERS_FILE.exists():
            return {}
        try:
            with open(TELEGRAM_PLAYERS_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'Ошибка чтения telegram_players.json: {e}'))
            return {}

    def get_id_from_signups(self, telegram_username):
        """Ищет telegram_id в signups_next.json по telegram_username."""
        data = self.load_signups_data()
        signups = data.get('signups', [])
        username_clean = str(telegram_username).strip().lstrip('@').lower()
        
        for s in signups:
            signup_username = (s.get('username') or '').strip().lstrip('@').lower()
            if signup_username == username_clean:
                telegram_id = str(s.get('telegram_id', '')).strip()
                if telegram_id:
                    return telegram_id
        return None

    async def get_id_from_telegram_api(self, telegram_username, chat_id):
        """Пытается получить telegram_id через Telegram Bot API из группы."""
        if not AIOGRAM_AVAILABLE:
            return None
        
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return None
        
        try:
            bot = Bot(token=bot_token)
            # Пытаемся получить информацию о пользователе через get_chat
            # Это работает только если пользователь в группе или написал боту
            username_clean = str(telegram_username).strip().lstrip('@')
            chat = await bot.get_chat(f'@{username_clean}')
            if chat.id:
                return str(chat.id)
        except (TelegramBadRequest, TelegramAPIError) as e:
            # Пользователь не найден или не доступен
            pass
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'Ошибка при запросе к Telegram API для @{telegram_username}: {e}'))
        finally:
            if 'bot' in locals():
                await bot.session.close()
        
        return None

    async def get_id_from_chat_members(self, telegram_username, chat_id):
        """Пытается найти telegram_id среди участников группы."""
        if not AIOGRAM_AVAILABLE:
            return None
        
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token or not chat_id:
            return None
        
        try:
            bot = Bot(token=bot_token)
            username_clean = str(telegram_username).strip().lstrip('@').lower()
            
            # Получаем список администраторов группы (это может помочь)
            # Но для получения всех участников нужны специальные права
            admins = await bot.get_chat_administrators(chat_id=chat_id)
            for admin in admins:
                if admin.user.username and admin.user.username.lower() == username_clean:
                    return str(admin.user.id)
        except Exception as e:
            # Ошибка при получении участников
            pass
        finally:
            if 'bot' in locals():
                await bot.session.close()
        
        return None

    def handle(self, *args, **options):
        dry_run = options.get('dry_run', False)
        
        # Получаем всех игроков с telegram_username, но без telegram_id
        players = Player.objects.filter(
            telegram_username__isnull=False
        ).exclude(
            telegram_username=''
        ).filter(
            telegram_id__isnull=True
        ) | Player.objects.filter(
            telegram_username__isnull=False
        ).exclude(
            telegram_username=''
        ).filter(
            telegram_id=''
        )
        
        players = players.distinct()
        count = players.count()
        
        if count == 0:
            self.stdout.write(self.style.SUCCESS('Нет игроков с telegram_username, у которых отсутствует telegram_id.'))
            return
        
        self.stdout.write(f'\nНайдено игроков с telegram_username без telegram_id: {count}\n')
        
        updated = 0
        not_found = 0
        chat_id = os.getenv('CHAT_ID')
        
        for player in players:
            telegram_username = str(player.telegram_username).strip().lstrip('@')
            telegram_id = self.get_id_from_signups(telegram_username)
            
            # Если не нашли в signups, пробуем через Telegram API
            if not telegram_id and chat_id and AIOGRAM_AVAILABLE:
                try:
                    # Сначала пробуем через get_chat
                    telegram_id = asyncio.run(self.get_id_from_telegram_api(telegram_username, chat_id))
                    # Если не получилось, пробуем через участников группы
                    if not telegram_id:
                        telegram_id = asyncio.run(self.get_id_from_chat_members(telegram_username, chat_id))
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f'Ошибка при получении ID через API для @{telegram_username}: {e}'))
            
            if telegram_id:
                if dry_run:
                    self.stdout.write(f'  [DRY-RUN] {player.name} (@{telegram_username}) -> ID: {telegram_id}')
                else:
                    player.telegram_id = telegram_id
                    player.save(update_fields=['telegram_id'])
                    self.stdout.write(f'  OK {player.name} (@{telegram_username}) -> ID: {telegram_id}')
                updated += 1
            else:
                self.stdout.write(f'  WARN {player.name} (@{telegram_username}) -> ID не найден')
                not_found += 1
        
        self.stdout.write(f'\n{"[DRY-RUN] " if dry_run else ""}Обновлено: {updated}')
        if not_found > 0:
            self.stdout.write(self.style.WARNING(
                f'Не найдено telegram_id для {not_found} игроков. '
                'Они должны написать "+" в чате, чтобы их ID появился в signups_next.json, '
                'или бот должен иметь доступ к информации о них в группе.'
            ))
        
        if dry_run:
            self.stdout.write(self.style.WARNING(f'\n[DRY-RUN] Изменения НЕ сохранены. Запустите без --dry-run для сохранения.'))
