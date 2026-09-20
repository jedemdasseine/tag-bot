# -*- coding: utf-8 -*-
"""Пересчёт счёта игры и синхронизация голов игрока из матчей — единая точка для сигналов и сервисов."""

SQLITE_MAX_INT = 9223372036854775807
MAX_GAME_SCORE = 99


def _clamp_int(value: int, *, min_value: int = 0, max_value: int = SQLITE_MAX_INT) -> int:
    return max(min_value, min(max_value, int(value)))


def set_game_scores_from_player_stats(game) -> None:
    """Выставляет team1_score / team2_score из суммы голов по командам (без save)."""
    t1 = sum(int(s.goals or 0) for s in game.player_stats.filter(team_number=1).only('goals'))
    t2 = sum(int(s.goals or 0) for s in game.player_stats.filter(team_number=2).only('goals'))
    game.team1_score = _clamp_int(t1, min_value=0, max_value=MAX_GAME_SCORE)
    game.team2_score = _clamp_int(t2, min_value=0, max_value=MAX_GAME_SCORE)


def recalculate_game_scores(game) -> None:
    """Пересчитывает счёт и сохраняет только эти поля (для сигналов и быстрых правок)."""
    set_game_scores_from_player_stats(game)
    game.save(update_fields=['team1_score', 'team2_score'])


def sync_player_goals_from_matches(player) -> None:
    """Синхронизирует Player.goals с суммой голов из GamePlayerStats (игры, played=True)."""
    from teams.models import GamePlayerStats

    total = sum(
        int(s.goals or 0)
        for s in GamePlayerStats.objects.filter(player=player, played=True).only('goals')
    )
    total = _clamp_int(total, min_value=0)
    if player.goals != total:
        player.goals = total
        # update_fields: не трогаем rating/encoded_id без необходимости
        player.save(update_fields=['goals'])
