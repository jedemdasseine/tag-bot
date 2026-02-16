# -*- coding: utf-8 -*-
"""
Импорт участников из participants.json (экспорт из Telegram Desktop).

- Исключает ботов (bot: true).
- Обновляет существующих игроков по telegram_username или telegram_id (проставляет id/username).
- Создаёт новых игроков для участников без записи в БД.
- Имя берётся из first_name + last_name; если пусто — из username или "User {id}".

Использование:
  python manage.py import_participants_json "C:/Users/.../Telegram Desktop/participants.json"
  python manage.py import_participants_json participants.json
  python manage.py import_participants_json participants.json --dry-run
"""
import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from teams.models import Player

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent


def normalize_username(value):
    if value is None:
        return None
    s = str(value).strip().lstrip('@')
    return s if s else None


def build_display_name(participant):
    first = (participant.get('first_name') or '').strip()
    last = (participant.get('last_name') or '').strip()
    name = f'{first} {last}'.strip() if (first or last) else None
    if name:
        return name
    username = participant.get('username')
    if username:
        return username
    return f"User {participant.get('id', '')}"


class Command(BaseCommand):
    help = (
        'Импорт участников из participants.json (Telegram Desktop): '
        'обновить игроков, добавить новых, ботов исключить.'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            'file',
            nargs='?',
            type=str,
            default=None,
            help='Путь к participants.json (например из Downloads\\Telegram Desktop).',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Только показать, кого создадим/обновим, без записи в БД.',
        )

    def handle(self, *args, **options):
        file_path = options.get('file')
        dry_run = options.get('dry_run', False)

        if not file_path:
            self.stdout.write(self.style.ERROR('Укажите путь к файлу participants.json'))
            return

        path = Path(file_path)
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        if not path.exists():
            self.stdout.write(self.style.ERROR(f'Файл не найден: {path}'))
            return

        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка чтения JSON: {e}'))
            return

        if not isinstance(data, list):
            self.stdout.write(self.style.ERROR('Ожидается массив объектов в JSON'))
            return

        # Исключаем ботов
        participants = [p for p in data if not p.get('bot')]
        self.stdout.write(f'Участников (без ботов): {len(participants)} из {len(data)}')

        created = 0
        updated = 0
        skipped = 0

        with transaction.atomic():
            for p in participants:
                tid = str(p.get('id', '')).strip()
                if not tid:
                    skipped += 1
                    continue

                username = normalize_username(p.get('username'))
                name = build_display_name(p)

                # Ищем игрока по username или по telegram_id
                player = None
                if username:
                    player = Player.objects.filter(telegram_username__iexact=username).first()
                if not player:
                    player = Player.objects.filter(telegram_id=tid).first()
                if not player and username:
                    # по имени только если совпадает с отображаемым (редко)
                    player = Player.objects.filter(name__iexact=name).first()

                if player:
                    changed = False
                    if player.telegram_id != tid:
                        if not dry_run:
                            player.telegram_id = tid
                        changed = True
                    if username and (player.telegram_username or '').lower() != username.lower():
                        if not dry_run:
                            player.telegram_username = username
                        changed = True
                    if player.name != name:
                        if not dry_run:
                            player.name = name
                        changed = True
                    if changed:
                        if not dry_run:
                            player.save(update_fields=['telegram_id', 'telegram_username', 'name'])
                        updated += 1
                        self.stdout.write(f'  Обновлён: {name} (@{username or "—"}) id={tid}')
                    else:
                        skipped += 1
                    continue

                # Новый игрок — создаём только если есть username (для записи по «+» нужен ник)
                if not username:
                    self.stdout.write(self.style.WARNING(f'  Пропущен (нет @username): {name} id={tid}'))
                    skipped += 1
                    continue

                if not dry_run:
                    Player.objects.create(
                        name=name,
                        telegram_id=tid,
                        telegram_username=username,
                    )
                created += 1
                self.stdout.write(self.style.SUCCESS(f'  Создан: {name} (@{username}) id={tid}'))

        self.stdout.write('')
        self.stdout.write(
            self.style.SUCCESS(
                f'{"[DRY-RUN] " if dry_run else ""}Готово: создано {created}, обновлено {updated}, пропущено {skipped}.'
            )
        )
        if dry_run:
            self.stdout.write(self.style.WARNING('Запустите без --dry-run для записи в БД.'))
