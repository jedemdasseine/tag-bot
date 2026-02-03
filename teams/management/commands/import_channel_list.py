"""
Импорт списка участников канала в формате:
  1. @username 🥀
  2. Имя 🥀
  или просто строки с @username или именами.

Создаёт игроков в БД с привязкой по telegram_username (без @).
Запись «+» в чате потом будет находить их по username.
"""
import re
import sys
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from teams.models import Player

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def parse_line(line: str) -> tuple[str | None, str | None]:
    '''
    Возвращает (telegram_username без @, имя для БД).
    "1. @ruzalabd 🥀" -> (ruzalabd, ruzalabd)
    "5. Art 🥀" -> (None, Art)
    "11. @rosesforyourmom — Володька 🥀" -> (rosesforyourmom, Володька)
    '''
    line = line.strip()
    # Убрать нумерацию в начале: "1. " или "10. "
    line = re.sub(r'^\d+\.\s*', '', line).strip()
    # Убрать эмодзи и лишние пробелы
    line = re.sub(r'🥀\s*$', '', line).strip()
    if not line:
        return None, None
    # Формат "@username — Имя" (ник в телеге и имя человека)
    if '—' in line or ' - ' in line:
        sep = '—' if '—' in line else ' - '
        left, _, right = line.partition(sep)
        left, right = left.strip(), right.strip()
        if left.startswith('@'):
            username = left[1:].strip()
            name = right or username
            return username, name
        if right.startswith('@'):
            username = right[1:].strip()
            name = left or username
            return username, name
    if line.startswith('@'):
        username = line[1:].strip()
        if username:
            return username, username
        return None, None
    return None, line


class Command(BaseCommand):
    help = (
        'Импорт списка участников канала: строки вида "1. @username 🥀" или "5. Имя 🥀". '
        'Создаёт игроков с привязкой по @username для записи на футбол по «+».'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            'file',
            nargs='?',
            type=str,
            default=None,
            help='Файл со списком. Без аргумента — из stdin.',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Только показать, кого создадим/обновим',
        )

    def handle(self, *args, **options):
        file_path = options.get('file')
        dry_run = options.get('dry_run', False)
        if file_path:
            path = Path(file_path)
            if not path.is_absolute():
                path = PROJECT_ROOT / path
            if not path.exists():
                self.stdout.write(self.style.ERROR(f'Файл не найден: {path}'))
                return
            lines = path.read_text(encoding='utf-8').splitlines()
        else:
            self.stdout.write('Вставьте список (строки "N. @username 🥀" или "N. Имя 🥀"), пустая строка — конец.')
            lines = []
            for line in sys.stdin:
                if not line.strip():
                    break
                lines.append(line.rstrip('\n'))

        created = 0
        updated = 0
        skipped = 0

        with transaction.atomic():
            for line in lines:
                username_raw, name = parse_line(line)
                if not name:
                    skipped += 1
                    continue
                player = None
                if username_raw:
                    player = Player.objects.filter(telegram_username__iexact=username_raw).first()
                if not player:
                    player = Player.objects.filter(name__iexact=name).first()
                if player:
                    changed = False
                    if username_raw and (player.telegram_username or '').lower() != username_raw.lower():
                        if not dry_run:
                            player.telegram_username = username_raw
                            player.save(update_fields=['telegram_username'])
                        changed = True
                    if player.name != name:
                        if not dry_run:
                            player.name = name
                            player.save(update_fields=['name'])
                        changed = True
                    if changed:
                        updated += 1
                        self.stdout.write(f'  Обновлён: {name} (@{username_raw or "—"})')
                    else:
                        skipped += 1
                    continue
                if not dry_run:
                    Player.objects.create(
                        name=name,
                        telegram_username=username_raw or None,
                    )
                created += 1
                self.stdout.write(self.style.SUCCESS(f'  Создан: {name} (@{username_raw or "—"})'))

        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(f'Готово: создано {created}, обновлено {updated}, пропущено {skipped}.')
        )
