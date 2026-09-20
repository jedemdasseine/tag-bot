# -*- coding: utf-8 -*-
"""
Синхронизация записей из signups_next.json в Django-игру ближайшей пятницы.
Используется для этапа "понедельник: формируется список игроков".
"""
from datetime import date

from django.core.management.base import BaseCommand

from teams.management.commands.generate_teams import (
    load_signups_from_file,
    moscow_today,
    next_friday,
    sync_signups_to_django,
)
from teams.models import Game


class Command(BaseCommand):
    help = 'Синхронизирует записи из Telegram в игру недели (без генерации составов)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--date',
            type=str,
            default=None,
            help='Дата игры в формате YYYY-MM-DD (по умолчанию — ближайшая пятница)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Только показать, сколько записей будет синхронизировано',
        )

    def handle(self, *args, **options):
        dry_run = options.get('dry_run', False)
        if options.get('date'):
            try:
                game_date = date.fromisoformat(options['date'])
            except ValueError:
                self.stdout.write(self.style.ERROR('Неверный формат даты. Используйте YYYY-MM-DD.'))
                return
        else:
            game_date = next_friday(moscow_today())

        game = Game.objects.filter(date=game_date).first()
        if not game and not dry_run:
            game = Game.objects.create(
                date_id=Game.objects.next_date_id(game_date),
                date=game_date,
                team1_name='Белые',
                team2_name='Черные',
            )
            self.stdout.write(self.style.SUCCESS(f'Создана игра на {game_date}: {game.date_id}'))

        data = load_signups_from_file()
        if not data:
            self.stdout.write(self.style.WARNING('Файл signups_next.json не найден или пуст.'))
            return

        added = sync_signups_to_django(game_date, data, dry_run)
        if dry_run:
            self.stdout.write(self.style.SUCCESS(f'[DRY-RUN] Будет добавлено записей: {added}'))
        else:
            self.stdout.write(self.style.SUCCESS(f'Синхронизировано записей: {added}'))
