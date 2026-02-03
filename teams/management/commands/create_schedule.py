"""
Создаёт расписание игр по пятницам в 20:30 до конца года.
Игры добавляются как записи Game с датой и заметкой о времени.
"""
from datetime import date, timedelta
from django.core.management.base import BaseCommand
from teams.models import Game


def next_friday(from_date: date) -> date:
    """Возвращает ближайшую пятницу (включая сегодня, если сегодня пятница)."""
    # weekday(): понедельник=0, пятница=4
    days_until_friday = (4 - from_date.weekday()) % 7
    return from_date + timedelta(days=days_until_friday)


def fridays_until_end_of_year(from_date: date, year: int) -> list[date]:
    """Генерирует все пятницы от from_date до конца года."""
    current = next_friday(from_date)
    result = []
    while current.year <= year:
        result.append(current)
        current += timedelta(days=7)
    return result


class Command(BaseCommand):
    help = 'Создаёт расписание игр по пятницам в 20:30 до конца года'

    def add_arguments(self, parser):
        parser.add_argument(
            '--year',
            type=int,
            default=None,
            help='Год до которого строить расписание (по умолчанию — текущий)',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Только показать даты, не создавать игры',
        )

    def handle(self, *args, **options):
        today = date.today()
        year = options['year'] or today.year
        dry_run = options.get('dry_run', False)

        fridays = fridays_until_end_of_year(today, year)
        if not fridays:
            self.stdout.write(self.style.WARNING('Нет пятниц до конца года от текущей даты.'))
            return

        self.stdout.write(f'Пятницы до конца {year} года (время: 20:30): {len(fridays)} игр.\n')

        created = 0
        skipped = 0
        for d in fridays:
            if dry_run:
                self.stdout.write(f'  {d.strftime("%d.%m.%Y")} (пятница) 20:30')
                continue
            if Game.objects.filter(date=d).exists():
                self.stdout.write(self.style.WARNING(f'  Пропуск {d.strftime("%d.%m.%Y")} — игра уже есть'))
                skipped += 1
                continue
            Game.objects.create(
                date=d,
                team1_name='Белые',
                team2_name='Черные',
                notes='Запланировано на 20:30',
            )
            created += 1
            self.stdout.write(self.style.SUCCESS(f'  Создана игра: {d.strftime("%d.%m.%Y")} 20:30'))

        if not dry_run:
            self.stdout.write(self.style.SUCCESS(f'\nСоздано игр: {created}, пропущено (уже есть): {skipped}'))
