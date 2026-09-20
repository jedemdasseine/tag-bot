# -*- coding: utf-8 -*-
"""Сервис игр — тонкая обёртка над моделью Game (обратная совместимость импортов)."""
from datetime import date
from typing import Any, Dict, List

from teams.models import Game, GamePlayerStats, GameSignup, Player


class GameService:
    """Операции с играми и записями на игру."""

    @staticmethod
    def _next_date_id(game_date: date) -> str:
        return Game.objects.next_date_id(game_date)

    @staticmethod
    def create_game_with_stats(
        team1: List[Player],
        team2: List[Player],
        post_data: Dict[str, Any],
    ) -> Game:
        return Game.objects.create_with_teams_post(team1, team2, post_data)

    @staticmethod
    def _recalculate_scores_from_stats(game: Game) -> None:
        game.recalculate_scores_from_stats()

    @staticmethod
    def update_game_and_stats(
        game: Game,
        team1_stats: List[GamePlayerStats],
        team2_stats: List[GamePlayerStats],
        post_data: Dict[str, Any],
    ) -> None:
        game.apply_update_from_post(team1_stats, team2_stats, post_data)

    @staticmethod
    def create_lineup_from_signups(game: Game) -> int:
        return game.create_lineup_from_signups()

    @staticmethod
    def add_signup(game: Game, player: Player) -> bool:
        _, created = GameSignup.objects.get_or_create(game=game, player=player)
        return created

    @staticmethod
    def remove_signup(game: Game, player_id: int) -> bool:
        deleted, _ = GameSignup.objects.filter(game=game, player_id=player_id).delete()
        return deleted

    @staticmethod
    def remove_signups_bulk(signup_ids: List[int]) -> int:
        deleted, _ = GameSignup.objects.filter(id__in=signup_ids).delete()
        return deleted
