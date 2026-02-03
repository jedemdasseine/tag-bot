"""
Удаление игроков без telegram_username И telegram_id из базы данных.

Использование:
  python manage.py remove_players_without_telegram --dry-run  # показать, кого удалят
  python manage.py remove_players_without_telegram            # удалить
"""
from django.core.management.base import BaseCommand
from teams.models import Player


class Command(BaseCommand):
    help = 'Удаляет игроков, у которых нет telegram_username И telegram_id (оба поля отсутствуют)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Только показать, какие игроки будут удалены, без удаления',
        )
        parser.add_argument(
            '--yes',
            action='store_true',
            help='Автоматически подтвердить удаление без запроса подтверждения',
        )

    def handle(self, *args, **options):
        dry_run = options.get('dry_run', False)

        # Игроки без ОБОИХ полей (telegram_username И telegram_id)
        players_to_delete = (
            Player.objects.filter(telegram_username__isnull=True, telegram_id__isnull=True) |
            Player.objects.filter(telegram_username='', telegram_id__isnull=True) |
            Player.objects.filter(telegram_username__isnull=True, telegram_id='') |
            Player.objects.filter(telegram_username='', telegram_id='')
        ).distinct()

        count = players_to_delete.count()

        if count == 0:
            self.stdout.write(self.style.SUCCESS('Нет игроков для удаления.'))
            return

        self.stdout.write(f'\nНайдено игроков без telegram_username И telegram_id: {count}\n')

        for player in players_to_delete:
            self.stdout.write(f'  - {player.name} (ID: {player.id}, рейтинг: {player.rating})')

        if dry_run:
            self.stdout.write(self.style.WARNING(f'\n[DRY-RUN] Игроки НЕ удалены. Запустите без --dry-run для удаления.'))
            return

        # Подтверждение
        auto_confirm = options.get('yes', False)
        if not auto_confirm:
            self.stdout.write(self.style.WARNING(f'\nБудет удалено {count} игроков. Продолжить? (yes/no): '), ending='')
            confirm = input().strip().lower()
            if confirm not in ('yes', 'y', 'да', 'д'):
                self.stdout.write(self.style.ERROR('Отменено.'))
                return

        deleted_count, _ = players_to_delete.delete()
        self.stdout.write(self.style.SUCCESS(f'\nУдалено игроков: {deleted_count}'))
