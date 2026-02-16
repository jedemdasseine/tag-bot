# -*- coding: utf-8 -*-
"""Представления, связанные с игроками."""
from django.shortcuts import render, get_object_or_404
from django.db.models import Sum, Avg

from teams.models import Player, GamePlayerStats


def player_detail(request, player_id):
    """Детальная страница игрока. player_id — encoded_id (DES) или числовой pk."""
    if player_id.isdigit():
        player = get_object_or_404(Player, pk=int(player_id))
    else:
        player = get_object_or_404(Player, encoded_id=player_id)
    stats = {
        'technique': player.technique,
        'speed': player.speed,
        'shot': player.shot,
        'stamina': player.stamina,
        'passing': player.passing,
        'defense': player.defense,
    }
    avg_rating = sum(stats.values()) / len(stats) if stats else 5

    match_stats = GamePlayerStats.objects.filter(player=player, played=True)
    agg = match_stats.aggregate(
        total_goals=Sum('goals'),
        total_assists=Sum('assists'),
        avg_match_rating=Avg('match_rating'),
    )
    matches_played = match_stats.count()
    total_goals = agg['total_goals'] or 0
    total_assists = agg['total_assists'] or 0
    avg_match_rating = round(agg['avg_match_rating'] or 0, 1)

    form_games = list(match_stats.order_by('-game__date')[:10])
    form_ratings = [g.match_rating for g in form_games]

    context = {
        'player': player,
        'stats': stats,
        'avg_rating': round(avg_rating, 1),
        'matches_played': matches_played,
        'total_goals': total_goals,
        'total_assists': total_assists,
        'avg_match_rating': avg_match_rating,
        'form_games': form_games,
        'form_ratings': form_ratings,
    }
    return render(request, 'teams/players/player_detail.html', context)
