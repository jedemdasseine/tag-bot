# -*- coding: utf-8 -*-
"""Формирование команд из выбранных игроков."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from django.shortcuts import render
from teams.models import Player
from teams.services import (
    balance_teams,
    effective_team_rating,
    SelectionService,
    TOTAL_GOALKEEPERS,
    TOTAL_NON_GOALKEEPERS,
    TOTAL_PLAYERS,
    validate_match_requirements,
)

MOSCOW = ZoneInfo('Europe/Moscow')


def _next_friday_kickoff_moscow() -> datetime:
    now = datetime.now(MOSCOW)
    today = now.date()
    days = (4 - today.weekday()) % 7
    game_date = today + timedelta(days=days)
    return datetime(
        year=game_date.year,
        month=game_date.month,
        day=game_date.day,
        hour=20,
        minute=30,
        tzinfo=MOSCOW,
    )


def make_teams(request):
    """Формирование команд."""
    selected_ids = SelectionService.get_selected_ids(request.session)
    if len(selected_ids) < 2:
        return render(request, 'teams/pages/error.html', {
            'message': 'Нужно минимум 2 игрока для формирования команд!',
        })

    selected_players = Player.objects.filter(id__in=selected_ids)
    selected_players_list = list(selected_players)
    err = validate_match_requirements(selected_players_list, exact_total=True)
    if err:
        return render(request, 'teams/pages/error.html', {
            'message': (
                f'Формат матча: {TOTAL_PLAYERS} игроков '
                f'({TOTAL_GOALKEEPERS} вратаря и {TOTAL_NON_GOALKEEPERS} полевых/запасных). {err}'
            ),
        })
    team1, team2, difference = balance_teams(selected_players_list)
    kickoff_dt = _next_friday_kickoff_moscow()

    context = {
        'team1': team1,
        'team2': team2,
        'team1_rating': effective_team_rating(team1),
        'team2_rating': effective_team_rating(team2),
        'difference': difference,
        'kickoff_dt': kickoff_dt,
    }
    return render(request, 'teams/team_picker/teams.html', context)
