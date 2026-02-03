# -*- coding: utf-8 -*-
"""Балансировка команд: распределение игроков по рейтингу."""

FIELD_PLAYERS_PER_TEAM = 7
GOALKEEPERS_PER_TEAM = 1
MAX_PLAYERS_PER_TEAM = FIELD_PLAYERS_PER_TEAM + GOALKEEPERS_PER_TEAM  # 8


def balance_teams(players):
    """
    Балансировка команд: по 7 полевых и до 1 вратаря в каждой команде.
    Сначала распределяются полевые по рейтингу, затем вратари (по одному в команду).
    """
    if len(players) < 2:
        return players, [], 0

    goalkeepers = sorted(
        [p for p in players if getattr(p, 'goalkeeper', False)],
        key=lambda p: p.rating,
        reverse=True,
    )
    field_players = sorted(
        [p for p in players if not getattr(p, 'goalkeeper', False)],
        key=lambda p: p.rating,
        reverse=True,
    )
    field_players = field_players[: FIELD_PLAYERS_PER_TEAM * 2]

    team1_field = []
    team2_field = []
    team1_rating = 0
    team2_rating = 0

    for player in field_players:
        if len(team1_field) >= FIELD_PLAYERS_PER_TEAM:
            team2_field.append(player)
            team2_rating += player.rating
        elif len(team2_field) >= FIELD_PLAYERS_PER_TEAM:
            team1_field.append(player)
            team1_rating += player.rating
        elif team1_rating <= team2_rating:
            team1_field.append(player)
            team1_rating += player.rating
        else:
            team2_field.append(player)
            team2_rating += player.rating

    team1 = list(team1_field)
    team2 = list(team2_field)
    if len(goalkeepers) >= 2:
        team1.append(goalkeepers[0])
        team2.append(goalkeepers[1])
        team1_rating += goalkeepers[0].rating
        team2_rating += goalkeepers[1].rating
    elif len(goalkeepers) == 1:
        if team1_rating <= team2_rating:
            team1.append(goalkeepers[0])
            team1_rating += goalkeepers[0].rating
        else:
            team2.append(goalkeepers[0])
            team2_rating += goalkeepers[0].rating

    difference = abs(team1_rating - team2_rating)
    return team1, team2, difference
