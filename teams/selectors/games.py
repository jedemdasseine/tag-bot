# -*- coding: utf-8 -*-
"""Селекторы для страниц игр."""
from datetime import date
from typing import Any, Dict, List

from teams.models import Game, Player
from teams.services import TOTAL_GOALKEEPERS, TOTAL_NON_GOALKEEPERS, TOTAL_PLAYERS


def get_game_detail_context(game: Game, request) -> Dict[str, Any]:
    """Данные для шаблона game_detail."""
    team1_stats = list(game.player_stats.filter(team_number=1).select_related('player'))
    team2_stats = list(game.player_stats.filter(team_number=2).select_related('player'))

    # Материализуем один раз, чтобы избежать повторных SQL-запросов
    # при подсчётах и рендере.
    signups = list(game.signups.select_related('player').order_by('created_at'))
    signup_by_player_id = {s.player_id: s for s in signups}
    for stat in team1_stats + team2_stats:
        stat.signup = signup_by_player_id.get(stat.player_id)
    signed_up_ids = [s.player_id for s in signups]
    total_signups = len(signed_up_ids)
    gk_signups = sum(1 for s in signups if s.player.goalkeeper)
    non_gk_signups = total_signups - gk_signups
    slots_left_total = max(0, TOTAL_PLAYERS - total_signups)
    slots_left_gk = max(0, TOTAL_GOALKEEPERS - gk_signups)
    slots_left_non_gk = max(0, TOTAL_NON_GOALKEEPERS - non_gk_signups)

    players_for_signup = Player.objects.exclude(id__in=signed_up_ids)
    if slots_left_total == 0:
        players_for_signup = players_for_signup.none()
    elif slots_left_gk == 0:
        players_for_signup = players_for_signup.filter(goalkeeper=False)
    elif slots_left_non_gk == 0:
        players_for_signup = players_for_signup.filter(goalkeeper=True)
    players_for_signup = players_for_signup.order_by('name')
    is_upcoming = game.date >= date.today()

    current_player = None
    show_one_tap = False
    telegram_player_id = request.session.get('telegram_player_id')
    if telegram_player_id:
        try:
            current_player = Player.objects.get(id=telegram_player_id)
            if current_player and current_player.id not in signed_up_ids and is_upcoming:
                show_one_tap = True
        except Player.DoesNotExist:
            pass

    return {
        'game': game,
        'team1_stats': team1_stats,
        'team2_stats': team2_stats,
        'signups': signups,
        'players_for_signup': players_for_signup,
        'is_upcoming': is_upcoming,
        'current_player': current_player,
        'show_one_tap': show_one_tap,
        'slots_left_total': slots_left_total,
        'slots_left_gk': slots_left_gk,
        'slots_left_non_gk': slots_left_non_gk,
        'paid_count': sum(1 for s in signups if s.is_paid),
    }


def games_for_lineup_history(today: date, limit: int = 50) -> List[Dict[str, Any]]:
    """Список прошедших игр с составами для lineup_history."""
    past_games = list(Game.objects.past_for_lineup_history(today, limit=limit))
    games_with_lineups = []
    for game in past_games:
        # Используем уже prefetched player_stats__player без дополнительных SQL.
        stats = list(game.player_stats.all())
        team1 = [s for s in stats if s.team_number == 1]
        team2 = [s for s in stats if s.team_number == 2]
        games_with_lineups.append({
            'game': game,
            'team1_players': [s.player for s in team1],
            'team2_players': [s.player for s in team2],
        })
    return games_with_lineups
