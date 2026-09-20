# -*- coding: utf-8 -*-
"""
Фоновый APScheduler:
- понедельник 12:00 МСК — sync_signups
- среда 20:00 МСК — generate_teams

Запуск отдельно от веб-процесса (рекомендуется в production):
  python manage.py run_scheduler

Для локальной разработки можно оставить автозапуск в teams.apps (см. README).
"""
import logging

from django.core.management import call_command
from django.core.management.base import BaseCommand

logger = logging.getLogger(__name__)

try:
    from apscheduler.schedulers.blocking import BlockingScheduler
    from apscheduler.triggers.cron import CronTrigger

    APSCHEDULER_AVAILABLE = True
except ImportError:
    APSCHEDULER_AVAILABLE = False


class Command(BaseCommand):
    help = 'Блокирующий планировщик: пн 12:00 sync_signups, ср 20:00 generate_teams'

    def handle(self, *args, **options):
        if not APSCHEDULER_AVAILABLE:
            self.stderr.write(self.style.ERROR('Установите: pip install APScheduler==3.10.4'))
            return
        scheduler = BlockingScheduler(timezone='Europe/Moscow')

        def job():
            try:
                self.stdout.write('Запуск generate_teams...')
                call_command('generate_teams')
                self.stdout.write(self.style.SUCCESS('generate_teams завершён'))
            except Exception:
                logger.exception('Ошибка generate_teams')

        def sync_job():
            try:
                self.stdout.write('Запуск sync_signups...')
                call_command('sync_signups')
                self.stdout.write(self.style.SUCCESS('sync_signups завершён'))
            except Exception:
                logger.exception('Ошибка sync_signups')

        scheduler.add_job(
            sync_job,
            trigger=CronTrigger(day_of_week='mon', hour=12, minute=0, timezone='Europe/Moscow'),
            id='sync_signups_monday',
            name='Синхронизация записей (понедельник 12:00)',
            replace_existing=True,
        )

        scheduler.add_job(
            job,
            trigger=CronTrigger(day_of_week='wed', hour=20, minute=0, timezone='Europe/Moscow'),
            id='generate_teams_wednesday',
            name='Генерация составов (среда 20:00)',
            replace_existing=True,
        )
        self.stdout.write(self.style.SUCCESS('Планировщик запущен (Ctrl+C — остановка).'))
        scheduler.start()
