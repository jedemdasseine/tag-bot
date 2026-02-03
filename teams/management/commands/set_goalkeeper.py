"""
Пометить игрока как вратаря или полевого по имени.

Использование:
  python manage.py set_goalkeeper "SergoTeplo"
  python manage.py set_goalkeeper SergoTeplo Иван --off   # вернуть в полевые
"""
from django.core.management.base import BaseCommand
from teams.models import Player


class Command(BaseCommand):
    help = 'Пометить игрока вратарём (или полевиком с --off) по имени'

    def add_arguments(self, parser):
        parser.add_argument(
            'names',
            nargs='+',
            type=str,
            help='Имя или имена игроков (поиск по имени, без учёта регистра)',
        )
        parser.add_argument(
            '--off',
            action='store_true',
            help='Сделать полевых (снять отметку вратаря)',
        )

    def handle(self, *args, **options):
        names = [n.strip() for n in options['names'] if n.strip()]
        set_gk = not options['off']

        if not names:
            self.stdout.write(self.style.WARNING('Укажите имя игрока, например: python manage.py set_goalkeeper SergoTeplo'))
            return

        updated = 0
        not_found = []

        for name in names:
            player = Player.objects.filter(name__iexact=name).first()
            if not player:
                player = Player.objects.filter(name__icontains=name).first()
            if not player:
                not_found.append(name)
                continue
            if player.goalkeeper != set_gk:
                player.goalkeeper = set_gk
                player.save(update_fields=['goalkeeper'])
                updated += 1
                role = 'Вратарь' if set_gk else 'Полевой'
                self.stdout.write(self.style.SUCCESS(f'  {player.name} → {role}'))

        if not_found:
            self.stdout.write(self.style.WARNING(f'Не найдено: {", ".join(not_found)}'))
        if updated:
            self.stdout.write(self.style.SUCCESS(f'Готово: обновлено {updated}.'))
        elif not not_found:
            self.stdout.write('Роль уже установлена, изменений нет.')
