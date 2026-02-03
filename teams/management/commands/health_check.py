"""
Проверка доступности приложения и БД (для cron, мониторинга, Docker HEALTHCHECK).

Использование:
  python manage.py health_check
  python manage.py health_check --quiet   # только код выхода, без вывода
"""
from django.core.management.base import BaseCommand, CommandError

from teams.services import HealthService


class Command(BaseCommand):
    help = 'Проверка БД и приложения; выход 0 — ок, 1 — ошибка'

    def add_arguments(self, parser):
        parser.add_argument(
            '--quiet',
            action='store_true',
            help='Только код выхода, без вывода в stdout',
        )

    def handle(self, *args, **options):
        quiet = options['quiet']
        if HealthService.check_db():
            if not quiet:
                self.stdout.write(self.style.SUCCESS('OK'))
            return
        if not quiet:
            raise CommandError('Health check failed')
        raise SystemExit(1)
