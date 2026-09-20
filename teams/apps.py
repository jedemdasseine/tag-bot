import logging
import os
import sys

from django.apps import AppConfig
from django.core.management import call_command

logger = logging.getLogger(__name__)

try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger

    APSCHEDULER_AVAILABLE = True
except ImportError:
    APSCHEDULER_AVAILABLE = False
    BackgroundScheduler = None  # type: ignore
    CronTrigger = None  # type: ignore
    logger.warning('APScheduler не установлен. Установите: pip install APScheduler==3.10.4')


class TeamsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'teams'

    def ready(self):
        import teams.signals  # noqa: F401 — подключаем пересчёт счёта при изменении статистики

        if os.environ.get('TEAMS_NO_EMBEDDED_SCHEDULER', '').strip().lower() in ('1', 'true', 'yes'):
            return
        if not APSCHEDULER_AVAILABLE:
            logger.info('Встроенный планировщик отключён (нет APScheduler). Отдельно: python manage.py run_scheduler')
            return
        if len(sys.argv) > 1 and sys.argv[1] not in ('runserver', 'runserver_plus', 'gunicorn', 'uwsgi'):
            return
        try:
            scheduler = BackgroundScheduler(timezone='Europe/Moscow')
            scheduler.add_job(
                self._sync_signups_job,
                trigger=CronTrigger(day_of_week='mon', hour=12, minute=0, timezone='Europe/Moscow'),
                id='sync_signups_monday',
                name='Синхронизация записей (понедельник 12:00)',
                replace_existing=True,
            )
            scheduler.add_job(
                self._generate_teams_job,
                trigger=CronTrigger(day_of_week='wed', hour=20, minute=0, timezone='Europe/Moscow'),
                id='generate_teams_wednesday',
                name='Генерация составов (среда 20:00)',
                replace_existing=True,
            )
            scheduler.start()
            logger.info(
                'Планировщик в процессе веб-сервера: понедельник 12:00 синхронизация, '
                'среда 20:00 генерация (МСК). '
                'Отключить: TEAMS_NO_EMBEDDED_SCHEDULER=1. Отдельный процесс: python manage.py run_scheduler'
            )
        except Exception as e:
            logger.warning('Не удалось запустить планировщик: %s', e)

    @staticmethod
    def _generate_teams_job():
        try:
            logger.info('Запуск автоматической генерации составов...')
            call_command('generate_teams')
            logger.info('Генерация составов завершена')
        except Exception:
            logger.exception('Ошибка при генерации составов')

    @staticmethod
    def _sync_signups_job():
        try:
            logger.info('Запуск синхронизации записей из Telegram...')
            call_command('sync_signups')
            logger.info('Синхронизация записей завершена')
        except Exception:
            logger.exception('Ошибка при синхронизации записей')
