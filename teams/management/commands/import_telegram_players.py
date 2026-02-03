"""
Записать в БД список игроков и привязать их к Telegram для записи на футбол.

Формат файла или ввода: одна строка на человека
  Telegram ID — ник для базы
  или
  Telegram ID — Ник для базы

Пример:
  123456789 — Коля
  987654321 — Петя

Игрок с таким ником создаётся (если нет) или обновляется; в поле telegram_id
записывается ID — тогда запись «+» в чате будет привязываться к этому игроку.
"""
import re
import sys
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from teams.models import Player

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def parse_line(line: str) -> tuple[str | None, str | None]:
    """Возвращает (telegram_id, nickname) или (None, None) если строка не подходит."""
    line = line.strip()
    if not line or line.startswith('#'):
        return None, None
    # Разделитель: " — " или " - " или " | " или табуляция
    for sep in (' — ', ' - ', ' | ', '\t'):
        if sep in line:
            a, _, b = line.partition(sep)
            tid = a.strip()
            name = b.strip()
            if tid.isdigit() and name:
                return tid, name
            break
    # Иначе "число что-то": первое слово — ID, остальное — ник
    parts = line.split(None, 1)
    if len(parts) == 2 and parts[0].isdigit() and parts[1].strip():
        return parts[0], parts[1].strip()
    return None, None


class Command(BaseCommand):
    help = (
        'Импорт списка "Telegram ID — ник": создаёт/обновляет игроков и привязывает telegram_id. '
        'Файл: по одной строке "ID — ник". Без аргумента читает stdin.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            'file',
            nargs='?',
            type=str,
            default=None,
            help='Файл со списком (Telegram ID — ник). Без аргумента — из stdin.',
        )

    def handle(self, *args, **options):
        file_path = options.get('file')
        if file_path:
            path = Path(file_path)
            if not path.is_absolute():
                path = PROJECT_ROOT / path
            if not path.exists():
                self.stdout.write(self.style.ERROR(f'Файл не найден: {path}'))
                return
            lines = path.read_text(encoding='utf-8').splitlines()
        else:
            self.stdout.write('Вставьте список (Telegram ID — ник), по одной строке. Пустая строка — конец.')
            lines = []
            for line in sys.stdin:
                line = line.strip()
                if not line:
                    break
                lines.append(line)

        created = 0
        updated = 0
        skipped = 0

        with transaction.atomic():
            for line in lines:
                tid, name = parse_line(line)
                if not tid or not name:
                    skipped += 1
                    continue
                player = Player.objects.filter(name=name).first()
                if not player:
                    player = Player.objects.create(name=name)
                    created += 1
                    self.stdout.write(self.style.SUCCESS(f'  Создан: {name} (Telegram ID: {tid})'))
                else:
                    if player.telegram_id != tid:
                        player.telegram_id = tid
                        player.save(update_fields=['telegram_id'])
                        updated += 1
                        self.stdout.write(f'  Обновлён: {name} (Telegram ID: {tid})')
                    else:
                        skipped += 1

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS(f'Готово: создано {created}, обновлено {updated}, пропущено {skipped}.'))
