# -*- coding: utf-8 -*-
"""Формирование команд из выбранных игроков."""
from django.shortcuts import render
from teams.models import Player
from teams.services import balance_teams, effective_team_rating, SelectionService


def make_teams(request):
    """Формирование команд."""
    selected_ids = SelectionService.get_selected_ids(request.session)
    if len(selected_ids) < 2:
        return render(request, 'teams/pages/error.html', {
            'message': 'Нужно минимум 2 игрока для формирования команд!',
        })

    selected_players = Player.objects.filter(id__in=selected_ids)
    team1, team2, difference = balance_teams(list(selected_players))
    context = {
        'team1': team1,
        'team2': team2,
        'team1_rating': effective_team_rating(team1),
        'team2_rating': effective_team_rating(team2),
        'difference': difference,
    }
    return render(request, 'teams/team_picker/teams.html', context)
