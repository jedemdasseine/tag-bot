# -*- coding: utf-8 -*-
"""Страница статистики: общая по играм, топ бомбардиров и ассистентов."""
from django.shortcuts import render
from django.views.decorators.cache import cache_page
from django.db.models import Sum
from teams.models import Game, GamePlayerStats, Player


def stats_page(request):
    """Общая статистика по играм + топ по голам и ассистам в отдельных вкладках."""
    # Общая статистика по всем играм
    games = Game.objects.all().order_by('-date')[:100]
    total_games = Game.objects.count()
    total_goals = (
        GamePlayerStats.objects.filter(played=True)
        .aggregate(s=Sum('goals'))['s'] or 0
    )
    total_assists = (
        GamePlayerStats.objects.filter(played=True)
        .aggregate(s=Sum('assists'))['s'] or 0
    )

    # Топ бомбардиров и ассистентов
    top_scorers = (
        GamePlayerStats.objects.filter(played=True)
        .values('player')
        .annotate(total_goals=Sum('goals'))
        .filter(total_goals__gt=0)
        .order_by('-total_goals')[:20]
    )
    top_assisters = (
        GamePlayerStats.objects.filter(played=True)
        .values('player')
        .annotate(total_assists=Sum('assists'))
        .filter(total_assists__gt=0)
        .order_by('-total_assists')[:20]
    )

    player_ids_scorers = [s['player'] for s in top_scorers]
    player_ids_assisters = [a['player'] for a in top_assisters]
    players_map = {p.id: p for p in Player.objects.filter(id__in=set(player_ids_scorers + player_ids_assisters))}

    top_scorers_list = []
    for s in top_scorers:
        p = players_map.get(s['player'])
        if p:
            top_scorers_list.append({'player': p, 'goals': s['total_goals']})

    top_assisters_list = []
    for a in top_assisters:
        p = players_map.get(a['player'])
        if p:
            top_assisters_list.append({'player': p, 'assists': a['total_assists']})

    context = {
        'games': games,
        'total_games': total_games,
        'total_goals': total_goals,
        'total_assists': total_assists,
        'top_scorers': top_scorers_list,
        'top_assisters': top_assisters_list,
    }
    return render(request, 'teams/pages/stats.html', context)
