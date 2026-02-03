"""
Заполнение telegram_username по telegram_id для всех игроков.

Использование:
  python manage.py fill_telegram_usernames --dry-run  # показать, что будет заполнено
  python manage.py fill_telegram_usernames             # заполнить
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
    help = 'Заполняет telegram_username по telegram_id для всех игроков из доступных источников'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Только показать, какие username будут заполнены, без сохранения',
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

    def get_username_from_signups(self, telegram_id):
        """Ищет username в signups_next.json по telegram_id."""
        data = self.load_signups_data()
        signups = data.get('signups', [])
        for s in signups:
            if str(s.get('telegram_id', '')) == str(telegram_id):
                username = (s.get('username') or '').strip().lstrip('@')
                if username:
                    return username
        return None

    async def get_username_from_telegram_api(self, telegram_id, chat_id):
        """Пытается получить username через Telegram Bot API из группы."""
        if not AIOGRAM_AVAILABLE:
            return None
        
        bot_token = os.getenv('BOT_TOKEN')
        if not bot_token:
            return None
        
        try:
            bot = Bot(token=bot_token)
            member = await bot.get_chat_member(chat_id=chat_id, user_id=int(telegram_id))
            if member.user.username:
                return member.user.username
        except (TelegramBadRequest, TelegramAPIError, ValueError) as e:
            # Пользователь не найден в группе или другая ошибка
            pass
        except Exception as e:
            self.stdout.write(self.style.WARNING(f'Ошибка при запросе к Telegram API для ID {telegram_id}: {e}'))
        finally:
            if 'bot' in locals():
                await bot.session.close()
        
        return None

    def handle(self, *args, **options):
        dry_run = options.get('dry_run', False)
        
        # Получаем всех игроков с telegram_id, но без telegram_username
        players = Player.objects.filter(
            telegram_id__isnull=False
        ).exclude(
            telegram_id=''
        ).filter(
            telegram_username__isnull=True
        ) | Player.objects.filter(
            telegram_id__isnull=False
        ).exclude(
            telegram_id=''
        ).filter(
            telegram_username=''
        )
        
        players = players.distinct()
        count = players.count()
        
        if count == 0:
            self.stdout.write(self.style.SUCCESS('Нет игроков с telegram_id, у которых отсутствует telegram_username.'))
            return
        
        self.stdout.write(f'\nНайдено игроков с telegram_id без telegram_username: {count}\n')
        
        updated = 0
        not_found = 0
        chat_id = os.getenv('CHAT_ID')
        
        for player in players:
            telegram_id = str(player.telegram_id).strip()
            username = self.get_username_from_signups(telegram_id)
            
            # Если не нашли в signups, пробуем через Telegram API
            if not username and chat_id and AIOGRAM_AVAILABLE:
                try:
                    username = asyncio.run(self.get_username_from_telegram_api(telegram_id, chat_id))
                except Exception as e:
                    self.stdout.write(self.style.WARNING(f'Ошибка при получении username через API для {player.name}: {e}'))
            
            if username:
                if dry_run:
                    self.stdout.write(f'  [DRY-RUN] {player.name} (ID: {telegram_id}) → @{username}')
                else:
                    player.telegram_username = username
                    player.save(update_fields=['telegram_username'])
                    self.stdout.write(f'  ✅ {player.name} (ID: {telegram_id}) → @{username}')
                updated += 1
            else:
                self.stdout.write(f'  ⚠️  {player.name} (ID: {telegram_id}) → username не найден')
                not_found += 1
        
        self.stdout.write(f'\n{"[DRY-RUN] " if dry_run else ""}Обновлено: {updated}')
        if not_found > 0:
            self.stdout.write(self.style.WARNING(f'Не найдено username для {not_found} игроков. Они должны написать "+" в чате, чтобы их username появился в signups_next.json.'))
        
        if dry_run:
            self.stdout.write(self.style.WARNING(f'\n[DRY-RUN] Изменения НЕ сохранены. Запустите без --dry-run для сохранения.'))
