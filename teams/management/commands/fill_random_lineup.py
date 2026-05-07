# -*- coding: utf-8 -*-
"""
Случайный набор игроков для равных составов на указанную дату.
Минимум 18 игроков (16 полевых + 2 вратаря). Создаёт игру, записи и составы.
"""
import random
from datetime import date
from django.core.management.base import BaseCommand
from teams.models import Game, GamePlayerStats, GameSignup, Player
from teams.services import balance_teams, GameService


class Command(BaseCommand):
    help = 'Случайный набор игроков для равных составов. Пример: python manage.py fill_random_lineup 2026-02-16'

    def add_arguments(self, parser):
        parser.add_argument(
            'game_date',
            type=str,
            help='Дата игры YYYY-MM-DD',
        )

    def handle(self, *args, **options):
        try:
            game_date = date.fromisoformat(options['game_date'])
        except ValueError:
            self.stdout.write(self.style.ERROR('Неверный формат даты. Используйте YYYY-MM-DD.'))
            return

        all_players = list(Player.objects.all())
        if len(all_players) < 2:
            self.stdout.write(self.style.ERROR('В базе меньше 2 игроков.'))
            return

        goalkeepers = [p for p in all_players if getattr(p, 'goalkeeper', False)]
        field_players = [p for p in all_players if not getattr(p, 'goalkeeper', False)]

        need_gk = min(2, len(goalkeepers))
        need_field = min(16, len(field_players))
        if need_field < 2:
            need_field = len(field_players)

        selected_gk = random.sample(goalkeepers, need_gk) if goalkeepers else []
        selected_field = random.sample(field_players, need_field) if len(field_players) >= need_field else field_players
        selected = selected_field + selected_gk
        random.shuffle(selected)

        if len(selected) < 2:
            self.stdout.write(self.style.ERROR('Недостаточно игроков для составов.'))
            return

        game = Game.objects.filter(date=game_date).first()
        if not game:
            game = Game.objects.create(
                date_id=GameService._next_date_id(game_date),
                date=game_date,
                team1_name='Белые',
                team2_name='Черные',
            )

        for player in selected:
            GameSignup.objects.get_or_create(game=game, player=player)

        team1, team2, difference = balance_teams(selected)
        GamePlayerStats.objects.filter(game=game).delete()
        for p in team1:
            GamePlayerStats.objects.create(
                game=game, player=p, team_number=1,
                goals=0, assists=0, match_rating=5, played=True,
            )
        for p in team2:
            GamePlayerStats.objects.create(
                game=game, player=p, team_number=2,
                goals=0, assists=0, match_rating=5, played=True,
            )

        self.stdout.write(
            self.style.SUCCESS(
                f'Игра {game_date}: случайно выбрано {len(selected)} игроков.\n'
                f'Белые ({len(team1)}): {", ".join(p.name for p in team1)}\n'
                f'Черные ({len(team2)}): {", ".join(p.name for p in team2)}\n'
                f'Разница рейтинга: {difference}'
            )
        )
