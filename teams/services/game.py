# -*- coding: utf-8 -*-
"""Сервис игр: создание, обновление, запись/снятие с игры."""
from datetime import date
from typing import Any, Dict, List, Optional

from teams.models import Game, GamePlayerStats, GameSignup, Player


class GameService:
    """Операции с играми и записями на игру."""

    @staticmethod
    def _next_date_id(game_date: date) -> str:
        """Генерирует date_id из даты: YYYYMMDD, при коллизии — YYYYMMDD-2, YYYYMMDD-3."""
        base = game_date.strftime('%Y%m%d')
        if not Game.objects.filter(date_id=base).exists():
            return base
        for i in range(2, 100):
            candidate = f'{base}-{i}'
            if not Game.objects.filter(date_id=candidate).exists():
                return candidate
        return f'{base}-{hash(game_date) % 1000}'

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
        from datetime import datetime

        date_str = post_data.get('date', str(date.today()))
        game_date = datetime.strptime(date_str, '%Y-%m-%d').date() if isinstance(date_str, str) else date_str
        date_id = GameService._next_date_id(game_date)
        game = Game.objects.create(
            date_id=date_id,
            date=game_date,
            team1_name=post_data.get('team1_name', 'Белые'),
            team2_name=post_data.get('team2_name', 'Черные'),
            team1_score=max(0, GameService._safe_int(post_data.get('team1_score'), 0)),
            team2_score=max(0, GameService._safe_int(post_data.get('team2_score'), 0)),
            notes=post_data.get('notes', '') or '',
        )
        for player in team1:
            GameService._create_stat(game, player, 1, post_data)
        for player in team2:
            GameService._create_stat(game, player, 2, post_data)
        return game

    @staticmethod
    def _create_stat(game: Game, player: Player, team_number: int, post_data: Dict[str, Any]) -> None:
        prefix = f'player_{player.id}_'
        goals = max(0, GameService._safe_int(post_data.get(prefix + 'goals'), 0))
        assists = max(0, GameService._safe_int(post_data.get(prefix + 'assists'), 0))
        rating = max(1, min(10, GameService._safe_int(post_data.get(prefix + 'rating'), 5)))
        GamePlayerStats.objects.create(
            game=game,
            player=player,
            team_number=team_number,
            goals=goals,
            assists=assists,
            match_rating=rating,
            played=post_data.get(prefix + 'played', 'on') == 'on',
        )

    @staticmethod
    def _recalculate_scores_from_stats(game: Game) -> None:
        """Пересчитывает счёт игры из суммы голов игроков."""
        from django.db.models import Sum
        t1 = game.player_stats.filter(team_number=1).aggregate(s=Sum('goals'))['s'] or 0
        t2 = game.player_stats.filter(team_number=2).aggregate(s=Sum('goals'))['s'] or 0
        game.team1_score = int(t1)
        game.team2_score = int(t2)

    @staticmethod
    def update_game_and_stats(
        game: Game,
        team1_stats: List[GamePlayerStats],
        team2_stats: List[GamePlayerStats],
        post_data: Dict[str, Any],
    ) -> None:
        """Обновляет игру и статистику в одной транзакции. Счёт пересчитывается из голов."""
        from datetime import datetime
        from django.db import transaction

        with transaction.atomic():
            date_val = post_data.get('date')
            if date_val:
                try:
                    game.date = datetime.strptime(str(date_val), '%Y-%m-%d').date()
                except (ValueError, TypeError):
                    pass
            game.team1_name = post_data.get('team1_name', game.team1_name) or game.team1_name
            game.team2_name = post_data.get('team2_name', game.team2_name) or game.team2_name
            game.notes = post_data.get('notes', game.notes) or ''
            for stat in team1_stats:
                GameService._update_stat(stat, post_data)
            for stat in team2_stats:
                GameService._update_stat(stat, post_data)
            GameService._recalculate_scores_from_stats(game)
            game.save()

    @staticmethod
    def _safe_int(val: Any, default: int = 0) -> int:
        """Безопасное преобразование в int (пустые/некорректные → default)."""
        if val is None or val == '':
            return default
        try:
            return int(val)
        except (ValueError, TypeError):
            return default

    @staticmethod
    def _update_stat(stat: GamePlayerStats, post_data: Dict[str, Any]) -> None:
        prefix = f'player_{stat.player.id}_'
        stat.goals = max(0, GameService._safe_int(post_data.get(prefix + 'goals'), stat.goals))
        stat.assists = max(0, GameService._safe_int(post_data.get(prefix + 'assists'), stat.assists))
        raw_rating = GameService._safe_int(post_data.get(prefix + 'rating'), stat.match_rating)
        stat.match_rating = max(1, min(10, raw_rating))
        stat.played = post_data.get(prefix + 'played', 'off') == 'on'
        stat.save()

    @staticmethod
    def create_lineup_from_signups(game: Game) -> int:
        """Создаёт составы и статистику из записей на игру. Возвращает число созданных."""
        from teams.services import balance_teams

        signups = list(game.signups.select_related('player').all())
        players = [s.player for s in signups]
        if len(players) < 2:
            return 0
        team1, team2, _ = balance_teams(players)
        from django.db import transaction
        with transaction.atomic():
            for player in team1:
                GamePlayerStats.objects.create(
                    game=game, player=player,
                    team_number=1, goals=0, assists=0, match_rating=5, played=True
                )
            for player in team2:
                GamePlayerStats.objects.create(
                    game=game, player=player,
                    team_number=2, goals=0, assists=0, match_rating=5, played=True
                )
        return len(team1) + len(team2)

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
