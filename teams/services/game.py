# -*- coding: utf-8 -*-
"""Сервис игр: создание, обновление, запись/снятие с игры."""
from datetime import date
from typing import Any, Dict, List, Optional

from teams.models import Game, GamePlayerStats, GameSignup, Player


class GameService:
    """Операции с играми и записями на игру."""

    @staticmethod
    def create_game_with_stats(
        team1: List[Player],
        team2: List[Player],
        post_data: Dict[str, Any],
    ) -> Game:
        """
        Создаёт игру и статистику для обеих команд из POST-данных.
        Ожидает ключи: date, team1_name, team2_name, team1_score, team2_score, notes,
        и для каждого игрока: player_{id}_goals, player_{id}_assists, player_{id}_rating, player_{id}_played.
        """
        game = Game.objects.create(
            date=post_data.get('date', str(date.today())),
            team1_name=post_data.get('team1_name', 'Белые'),
            team2_name=post_data.get('team2_name', 'Черные'),
            team1_score=int(post_data.get('team1_score', 0)),
            team2_score=int(post_data.get('team2_score', 0)),
            notes=post_data.get('notes', ''),
        )
        for player in team1:
            GameService._create_stat(game, player, 1, post_data)
        for player in team2:
            GameService._create_stat(game, player, 2, post_data)
        return game

    @staticmethod
    def _create_stat(game: Game, player: Player, team_number: int, post_data: Dict[str, Any]) -> None:
        prefix = f'player_{player.id}_'
        GamePlayerStats.objects.create(
            game=game,
            player=player,
            team_number=team_number,
            goals=int(post_data.get(prefix + 'goals', 0)),
            assists=int(post_data.get(prefix + 'assists', 0)),
            match_rating=int(post_data.get(prefix + 'rating', 5)),
            played=post_data.get(prefix + 'played', 'on') == 'on',
        )

    @staticmethod
    def update_game_and_stats(
        game: Game,
        team1_stats: List[GamePlayerStats],
        team2_stats: List[GamePlayerStats],
        post_data: Dict[str, Any],
    ) -> None:
        """Обновляет игру и статистику игроков из POST-данных."""
        game.date = post_data.get('date', game.date)
        game.team1_name = post_data.get('team1_name', game.team1_name)
        game.team2_name = post_data.get('team2_name', game.team2_name)
        game.team1_score = int(post_data.get('team1_score', game.team1_score))
        game.team2_score = int(post_data.get('team2_score', game.team2_score))
        game.notes = post_data.get('notes', game.notes)
        game.save()
        for stat in team1_stats:
            GameService._update_stat(stat, post_data)
        for stat in team2_stats:
            GameService._update_stat(stat, post_data)

    @staticmethod
    def _update_stat(stat: GamePlayerStats, post_data: Dict[str, Any]) -> None:
        prefix = f'player_{stat.player.id}_'
        stat.goals = int(post_data.get(prefix + 'goals', stat.goals))
        stat.assists = int(post_data.get(prefix + 'assists', stat.assists))
        stat.match_rating = int(post_data.get(prefix + 'rating', stat.match_rating))
        stat.played = post_data.get(prefix + 'played', 'off') == 'on'
        stat.save()

    @staticmethod
    def add_signup(game: Game, player: Player) -> bool:
        """
        Записывает игрока на игру. Возвращает True, если запись создана, False если уже был записан.
        """
        _, created = GameSignup.objects.get_or_create(game=game, player=player)
        return created

    @staticmethod
    def remove_signup(game: Game, player_id: int) -> bool:
        """Снимает запись игрока с игры. Возвращает True, если запись удалена."""
        deleted, _ = GameSignup.objects.filter(game=game, player_id=player_id).delete()
        return deleted

    @staticmethod
    def remove_signups_bulk(signup_ids: List[int]) -> int:
        """Массовое удаление записей на игры. Возвращает количество удаленных записей."""
        deleted, _ = GameSignup.objects.filter(id__in=signup_ids).delete()
        return deleted
