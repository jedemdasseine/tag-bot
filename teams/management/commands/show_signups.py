"""
Показывает список записавшихся из signups_next.json с Telegram ID.
Нужно для привязки аккаунтов: скопируйте ID и укажите в админке у игрока (Player → Telegram ID).
"""
import json
from pathlib import Path
from django.core.management.base import BaseCommand

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SIGNUPS_FILE = PROJECT_ROOT / "signups_next.json"


class Command(BaseCommand):
    help = 'Показать записавшихся из чата (Telegram ID + имя) для привязки к игрокам в БД'

    def handle(self, *args, **options):
        if not SIGNUPS_FILE.exists():
            self.stdout.write(self.style.WARNING('Файл signups_next.json не найден. Записи в чате ещё не было.'))
            return
        try:
            with open(SIGNUPS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка чтения: {e}'))
            return
        game_date = data.get('game_date', '?')
        signups = data.get('signups') or []
        self.stdout.write(f'Игра: {game_date}. Записано: {len(signups)}\n')
        self.stdout.write('Укажите Telegram ID в админке: Игроки → выберите игрока → поле «Telegram ID».')
        self.stdout.write('')
        for s in signups:
            tid = s.get('telegram_id', '')
            if not tid:
                continue
            first = (s.get('first_name') or '').strip()
            last = (s.get('last_name') or '').strip()
            name = (first + ' ' + last).strip() or first or '—'
            username = s.get('username') or ''
            if username and not username.startswith('@'):
                username = '@' + username
            self.stdout.write(f"  Telegram ID: {tid}  |  {name}  {username}")
