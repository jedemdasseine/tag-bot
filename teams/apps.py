import logging
import sys
from django.apps import AppConfig
from django.core.management import call_command

logger = logging.getLogger(__name__)

# Опциональный импорт планировщика
try:
    from apscheduler.schedulers.background import BackgroundScheduler
    from apscheduler.triggers.cron import CronTrigger
    APSCHEDULER_AVAILABLE = True
except ImportError:
    APSCHEDULER_AVAILABLE = False
    logger.warning('APScheduler не установлен. Установите: pip install APScheduler==3.10.4')


class TeamsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'teams'

    def ready(self):
        import teams.signals  # noqa: F401 — подключаем пересчёт счёта при изменении статистики

        """Запуск планировщика при старте Django (только для runserver/wsgi, не для команд)."""
        if not APSCHEDULER_AVAILABLE:
            logger.info('Планировщик не запущен: установите APScheduler для автоматической генерации составов')
            return

        # Не запускаем планировщик при выполнении команд (migrate, test, shell и т.д.)
        if len(sys.argv) > 1 and sys.argv[1] not in ('runserver', 'runserver_plus', 'gunicorn', 'uwsgi'):
            return

        try:
            scheduler = BackgroundScheduler(timezone='Europe/Moscow')
            # Каждую среду в 12:00 МСК — генерация составов
            scheduler.add_job(
                self._generate_teams_job,
                trigger=CronTrigger(day_of_week='wed', hour=12, minute=0, timezone='Europe/Moscow'),
                id='generate_teams_wednesday',
                name='Генерация составов (среда 12:00)',
                replace_existing=True,
            )
            scheduler.start()
            logger.info('✅ Планировщик запущен: генерация составов каждую среду в 12:00 МСК')
        except Exception as e:
            logger.warning('Не удалось запустить планировщик (возможно, уже запущен): %s', e)

    @staticmethod
    def _generate_teams_job():
        """Задача: генерация составов для ближайшей пятничной игры."""
        try:
            logger.info('🔄 Запуск автоматической генерации составов...')
            call_command('generate_teams')
            logger.info('✅ Генерация составов завершена')
        except Exception as e:
            logger.exception('❌ Ошибка при генерации составов: %s', e)
