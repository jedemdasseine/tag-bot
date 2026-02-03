import json
from django.core.management.base import BaseCommand
from teams.models import Player
from pathlib import Path


class Command(BaseCommand):
    help = 'Загружает игроков из players_db.json в базу данных'

    def handle(self, *args, **options):
        json_path = Path(__file__).parent.parent.parent.parent / 'players_db.json'
        
        if not json_path.exists():
            self.stdout.write(self.style.ERROR(f'Файл {json_path} не найден!'))
            return
        
        with open(json_path, 'r', encoding='utf-8') as f:
            players_data = json.load(f)
        
        count = 0
        for name, data in players_data.items():
            player, created = Player.objects.update_or_create(
                name=name,
                defaults={
                    'trophies': data.get('trophies', 0),
                    'goals': data.get('goals', 0),
                    'goalkeeper': data.get('goalkeeper', False),
                }
            )
            if created:
                count += 1
                self.stdout.write(self.style.SUCCESS(f'Создан игрок: {name}'))
            else:
                self.stdout.write(f'Обновлен игрок: {name}')
        
        self.stdout.write(self.style.SUCCESS(f'\nЗагружено игроков: {len(players_data)} (новых: {count})'))
