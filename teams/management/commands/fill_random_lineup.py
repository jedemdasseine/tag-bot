# -*- coding: utf-8 -*-
"""
Случайный набор игроков для равных составов на указанную дату.
Ровно 18 игроков (16 полевых/запасных + 2 вратаря). Создаёт игру, записи и составы.
"""
import random
from datetime import date
from django.core.management.base import BaseCommand
from teams.models import Game, GameSignup, Player, replace_game_lineups_from_balanced_teams
from teams.services import balance_teams, TOTAL_GOALKEEPERS, TOTAL_NON_GOALKEEPERS, TOTAL_PLAYERS


class Command(BaseCommand):
    help = (
        'Случайные составы строго из 18 игроков '
        f'({TOTAL_NON_GOALKEEPERS} полевых/запасных + {TOTAL_GOALKEEPERS} вратаря). '
        'Пример: python manage.py fill_random_lineup 2026-02-16'
    )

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
        goalkeepers = [p for p in all_players if getattr(p, 'goalkeeper', False)]
        field_players = [p for p in all_players if not getattr(p, 'goalkeeper', False)]
        if len(goalkeepers) < TOTAL_GOALKEEPERS or len(field_players) < TOTAL_NON_GOALKEEPERS:
            self.stdout.write(
                self.style.ERROR(
                    f'Недостаточно игроков для строгого формата {TOTAL_PLAYERS}: '
                    f'нужно минимум {TOTAL_NON_GOALKEEPERS} полевых/запасных и {TOTAL_GOALKEEPERS} вратаря, '
                    f'сейчас полевых={len(field_players)}, вратарей={len(goalkeepers)}.'
                )
            )
            return

        selected_gk = random.sample(goalkeepers, TOTAL_GOALKEEPERS)
        selected_field = random.sample(field_players, TOTAL_NON_GOALKEEPERS)
        selected = selected_field + selected_gk
        random.shuffle(selected)

        game = Game.objects.filter(date=game_date).first()
        if not game:
            game = Game.objects.create(
                date_id=Game.objects.next_date_id(game_date),
                date=game_date,
                team1_name='Белые',
                team2_name='Черные',
            )

        for player in selected:
            GameSignup.objects.get_or_create(game=game, player=player)

        team1, team2, difference = balance_teams(selected)
        replace_game_lineups_from_balanced_teams(game, team1, team2)

        self.stdout.write(
            self.style.SUCCESS(
                f'Игра {game_date}: случайно выбрано {len(selected)} игроков.\n'
                f'Белые ({len(team1)}): {", ".join(p.name for p in team1)}\n'
                f'Черные ({len(team2)}): {", ".join(p.name for p in team2)}\n'
                f'Разница рейтинга: {difference}'
            )
        )
