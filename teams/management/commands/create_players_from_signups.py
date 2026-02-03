"""
Собрать общий список участников канала из тех, кто уже написал «+» в чате.

Читает signups_next.json и для каждого человека создаёт или обновляет игрока в БД
(имя из профиля Telegram, telegram_id для привязки). После этого они смогут
записываться на футбол по сообщению «+» в чате по вашему алгоритму.

Использование:
  1. В канал/чат: «Кто хочет играть в футбол — напишите + чтобы попасть в список участников.»
  2. Люди пишут «+».
  3. Запустите: python manage.py create_players_from_signups
  4. Все, кто написал «+», появятся в БД с привязкой к Telegram — дальше запись «+» на игру будет работать.
"""
import json
from pathlib import Path

from django.core.management.base import BaseCommand
from django.db import transaction

from teams.models import Player

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SIGNUPS_FILE = PROJECT_ROOT / "signups_next.json"


class Command(BaseCommand):
    help = (
        'Создать/обновить игроков в БД из списка тех, кто написал «+» в чате (signups_next.json). '
        'Так собирается общий список участников для записи на футбол по «+».'
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Только показать, кого добавим/обновим, без изменений в БД',
        )

    def handle(self, *args, **options):
        if not SIGNUPS_FILE.exists():
            self.stdout.write(
                self.style.WARNING(
                    'Файл signups_next.json не найден. '
                    'Пусть в чате напишут «+» (когда бот запущен и запись открыта), затем повторите команду.'
                )
            )
            return

        try:
            with open(SIGNUPS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'Ошибка чтения: {e}'))
            return

        signups = data.get('signups') or []
        if not signups:
            self.stdout.write(self.style.WARNING('В signups_next.json пока никого нет. Пусть в чате напишут «+».'))
            return

        dry_run = options.get('dry_run', False)
        created = 0
        updated = 0
        skipped = 0

        with transaction.atomic():
            for s in signups:
                tid = str(s.get('telegram_id') or '').strip()
                if not tid or not tid.isdigit():
                    skipped += 1
                    continue

                first = (s.get('first_name') or '').strip()
                last = (s.get('last_name') or '').strip()
                name = (first + ' ' + last).strip() or first or f'Участник {tid}'
                username_raw = (s.get('username') or '').strip().lstrip('@')

                player = Player.objects.filter(telegram_id=tid).first()
                if not player and username_raw:
                    player = Player.objects.filter(telegram_username__iexact=username_raw).first()
                if player:
                    changed = False
                    if player.name != name:
                        if not dry_run:
                            player.name = name
                            player.save(update_fields=['name'])
                        changed = True
                    if tid and player.telegram_id != tid and not dry_run:
                        player.telegram_id = tid
                        changed = True
                    if username_raw and (player.telegram_username or '').lower() != username_raw.lower() and not dry_run:
                        player.telegram_username = username_raw
                        changed = True
                    if changed and not dry_run:
                        player.save()
                    if changed:
                        updated += 1
                        self.stdout.write(f'  Обновлён: {name} (ID: {tid}, @{username_raw or "—"})')
                    else:
                        skipped += 1
                    continue

                player = Player.objects.filter(name=name).first()
                if not player and username_raw:
                    player = Player.objects.filter(telegram_username__iexact=username_raw).first()
                if player:
                    if not dry_run:
                        player.telegram_id = tid
                        if username_raw:
                            player.telegram_username = username_raw
                        player.save()
                    updated += 1
                    self.stdout.write(f'  Привязан: {name} (ID: {tid}, @{username_raw or "—"})')
                    continue

                if not dry_run:
                    Player.objects.create(name=name, telegram_id=tid or None, telegram_username=username_raw or None)
                created += 1
                self.stdout.write(self.style.SUCCESS(f'  Создан: {name} (Telegram ID: {tid})'))

        self.stdout.write('')
        if dry_run:
            self.stdout.write(self.style.WARNING(f'Dry-run: создано бы {created}, обновлено бы {updated}, пропущено {skipped}.'))
        else:
            self.stdout.write(
                self.style.SUCCESS(
                    f'Готово. Создано {created}, обновлено {updated}, пропущено {skipped}. '
                    'Участники в БД — запись «+» на игру будет работать.'
                )
            )
