# -*- coding: utf-8 -*-
"""Представления, связанные с игроками."""
from django.shortcuts import render, get_object_or_404
from teams.models import Player


def player_detail(request, player_id):
    """Детальная страница игрока."""
    player = get_object_or_404(Player, id=player_id)
    stats = {
        'technique': player.technique,
        'speed': player.speed,
        'shot': player.shot,
        'stamina': player.stamina,
        'passing': player.passing,
        'defense': player.defense,
    }
    avg_rating = sum(stats.values()) / len(stats) if stats else 5
    context = {
        'player': player,
        'stats': stats,
        'avg_rating': round(avg_rating, 1),
    }
    return render(request, 'teams/players/player_detail.html', context)
