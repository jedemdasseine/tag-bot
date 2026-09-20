# -*- coding: utf-8 -*-
"""Модели игры, статистики игрока в игре и записи на игру."""
from datetime import date as date_cls
from typing import Any, Dict, List

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction

from .player import Player


class GameQuerySet(models.QuerySet):
    """Запросы к играм."""

    def upcoming_for_schedule(self, today: date_cls):
        return self.filter(date__gte=today).order_by('date').prefetch_related('signups')

    def past_for_lineup_history(self, today: date_cls, limit: int = 50):
        return (
            self.filter(date__lt=today)
            .prefetch_related('player_stats__player')
            .order_by('-date')[:limit]
        )


class GameManager(models.Manager.from_queryset(GameQuerySet)):
    """Создание игр и вспомогательные операции (слой модели для MVT)."""
    SQLITE_MAX_INT = 9223372036854775807
    SQLITE_MIN_INT = -9223372036854775808
    MAX_GAME_SCORE = 99
    MAX_PLAYER_EVENT_COUNT = 99

    def next_date_id(self, game_date: date_cls) -> str:
        base = game_date.strftime('%Y%m%d')
        return base

    @staticmethod
    def _safe_int(
        val: Any,
        default: int = 0,
        min_value: int | None = None,
        max_value: int | None = None,
    ) -> int:
        if val is None or val == '':
            return default
        try:
            parsed = int(val)
        except (ValueError, TypeError):
            return default
        # SQLite INTEGER ограничен signed 64-bit; зажимаем, чтобы не ловить OverflowError.
        parsed = max(GameManager.SQLITE_MIN_INT, min(GameManager.SQLITE_MAX_INT, parsed))
        if min_value is not None:
            parsed = max(min_value, parsed)
        if max_value is not None:
            parsed = min(max_value, parsed)
        return parsed

    def create_with_teams_post(self, team1: List[Player], team2: List[Player], post_data: Dict[str, Any]):
        from datetime import datetime

        date_str = post_data.get('date', str(date_cls.today()))
        game_date = (
            datetime.strptime(date_str, '%Y-%m-%d').date()
            if isinstance(date_str, str)
            else date_str
        )
        if self.filter(date=game_date).exists():
            raise ValidationError('На эту дату игра уже существует. Разрешена только одна игра в день.')
        date_id = self.next_date_id(game_date)
        game = self.create(
            date_id=date_id,
            date=game_date,
            team1_name=post_data.get('team1_name', 'Белые'),
            team2_name=post_data.get('team2_name', 'Черные'),
            team1_score=self._safe_int(
                post_data.get('team1_score'),
                0,
                min_value=0,
                max_value=self.MAX_GAME_SCORE,
            ),
            team2_score=self._safe_int(
                post_data.get('team2_score'),
                0,
                min_value=0,
                max_value=self.MAX_GAME_SCORE,
            ),
            notes=post_data.get('notes', '') or '',
        )
        for player in team1:
            self._create_stat(game, player, 1, post_data)
            self._create_signup(game, player, post_data)
        for player in team2:
            self._create_stat(game, player, 2, post_data)
            self._create_signup(game, player, post_data)
        return game

    def _create_stat(self, game, player: Player, team_number: int, post_data: Dict[str, Any]) -> None:
        prefix = f'player_{player.id}_'
        goals = self._safe_int(
            post_data.get(prefix + 'goals'),
            0,
            min_value=0,
            max_value=self.MAX_PLAYER_EVENT_COUNT,
        )
        assists = self._safe_int(
            post_data.get(prefix + 'assists'),
            0,
            min_value=0,
            max_value=self.MAX_PLAYER_EVENT_COUNT,
        )
        rating = self._safe_int(post_data.get(prefix + 'rating'), 5, min_value=1, max_value=5)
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
    def _create_signup(game, player: Player, post_data: Dict[str, Any]) -> None:
        prefix = f'player_{player.id}_'
        GameSignup.objects.create(
            game=game,
            player=player,
            is_paid=post_data.get(prefix + 'is_paid', 'off') == 'on',
        )


class Game(models.Model):
    """Игра (дата, команды, счёт). Идентификатор date_id формируется из даты."""

    objects = GameManager()

    date_id = models.CharField(
        max_length=20,
        unique=True,
        editable=False,
        verbose_name="ID (из даты)",
        help_text="YYYYMMDD или YYYYMMDD-2 при нескольких играх в день",
    )
    date = models.DateField(verbose_name="Дата игры")
    team1_name = models.CharField(max_length=100, default="Белые", verbose_name="Название команды 1")
    team2_name = models.CharField(max_length=100, default="Черные", verbose_name="Название команды 2")
    team1_score = models.IntegerField(default=0, verbose_name="Счет команды 1")
    team2_score = models.IntegerField(default=0, verbose_name="Счет команды 2")
    notes = models.TextField(blank=True, verbose_name="Заметки о игре")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Создано")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Обновлено")

    class Meta:
        verbose_name = "Игра"
        verbose_name_plural = "Игры"
        ordering = ['date', 'created_at']

    def __str__(self):
        return f"Игра от {self.date} ({self.team1_name} vs {self.team2_name})"

    def recalculate_scores_from_stats(self) -> None:
        """Пересчитывает счёт из статистики игроков (делегирует в domain)."""
        from teams.domain.scoring import recalculate_game_scores

        recalculate_game_scores(self)

    def apply_update_from_post(
        self,
        team1_stats: List['GamePlayerStats'],
        team2_stats: List['GamePlayerStats'],
        post_data: Dict[str, Any],
    ) -> None:
        """Обновляет поля игры и статистику из POST-подобного словаря."""
        from datetime import datetime

        with transaction.atomic():
            date_val = post_data.get('date')
            if date_val:
                try:
                    self.date = datetime.strptime(str(date_val), '%Y-%m-%d').date()
                except (ValueError, TypeError):
                    pass
            if Game.objects.filter(date=self.date).exclude(pk=self.pk).exists():
                raise ValidationError('На эту дату уже есть игра. Разрешена только одна игра в день.')
            self.team1_name = post_data.get('team1_name', self.team1_name) or self.team1_name
            self.team2_name = post_data.get('team2_name', self.team2_name) or self.team2_name
            self.notes = post_data.get('notes', self.notes) or ''
            for stat in team1_stats:
                _apply_stat_from_post(stat, post_data)
            for stat in team2_stats:
                _apply_stat_from_post(stat, post_data)
            from teams.domain.scoring import set_game_scores_from_player_stats

            set_game_scores_from_player_stats(self)
            self.save()

    def create_lineup_from_signups(self) -> int:
        """Создаёт составы и статистику из записей на игру. Возвращает число созданных записей статистики."""
        from teams.services import (
            balance_teams,
            select_match_players_from_signups,
            validate_match_requirements,
        )

        signups = list(self.signups.select_related('player').all())
        players = select_match_players_from_signups(signups)
        if validate_match_requirements(players):
            return 0
        team1, team2, _ = balance_teams(players)
        replace_game_lineups_from_balanced_teams(self, team1, team2)
        return len(team1) + len(team2)


def _apply_stat_from_post(stat: 'GamePlayerStats', post_data: Dict[str, Any]) -> None:
    prefix = f'player_{stat.player.id}_'
    stat.goals = GameManager._safe_int(
        post_data.get(prefix + 'goals'),
        stat.goals,
        min_value=0,
        max_value=GameManager.MAX_PLAYER_EVENT_COUNT,
    )
    stat.assists = GameManager._safe_int(
        post_data.get(prefix + 'assists'),
        stat.assists,
        min_value=0,
        max_value=GameManager.MAX_PLAYER_EVENT_COUNT,
    )
    stat.match_rating = GameManager._safe_int(
        post_data.get(prefix + 'rating'),
        stat.match_rating,
        min_value=1,
        max_value=5,
    )
    stat.played = post_data.get(prefix + 'played', 'off') == 'on'
    stat.save()


class GamePlayerStats(models.Model):
    """Статистика игрока в конкретной игре."""
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='player_stats', verbose_name="Игра")
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='game_stats', verbose_name="Игрок")
    team_number = models.IntegerField(choices=[(1, 'Белые'), (2, 'Черные')], verbose_name="Команда")

    goals = models.IntegerField(default=0, verbose_name="Голы")
    assists = models.IntegerField(default=0, verbose_name="Ассисты")
    match_rating = models.IntegerField(
        default=5, verbose_name="Оценка за матч",
        validators=[MinValueValidator(1), MaxValueValidator(10)],
    )
    played = models.BooleanField(default=True, verbose_name="Играл")

    class Meta:
        verbose_name = "Статистика игрока в игре"
        verbose_name_plural = "Статистика игроков в играх"
        unique_together = ['game', 'player']

    def __str__(self):
        return f"{self.player.name} в игре {self.game.date}"


class GameSignup(models.Model):
    """Запись игрока на игру (присутствие)."""
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='signups', verbose_name="Игра")
    player = models.ForeignKey(Player, on_delete=models.CASCADE, related_name='game_signups', verbose_name="Игрок")
    is_paid = models.BooleanField(default=False, verbose_name="Оплатил")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Записался")

    class Meta:
        verbose_name = "Запись на игру"
        verbose_name_plural = "Записи на игры"
        unique_together = ['game', 'player']
        ordering = ['game', 'created_at']

    def __str__(self):
        return f"{self.player.name} → {self.game.date}"


def replace_game_lineups_from_balanced_teams(
    game: Game,
    team1: List[Player],
    team2: List[Player],
) -> None:
    """
    Удаляет статистику игры и создаёт записи GamePlayerStats по двум командам
    (тот же формат, что при генерации из записей / management).
    """
    with transaction.atomic():
        GamePlayerStats.objects.filter(game=game).delete()
        for player in team1:
            GamePlayerStats.objects.create(
                game=game,
                player=player,
                team_number=1,
                goals=0,
                assists=0,
                match_rating=5,
                played=True,
            )
        for player in team2:
            GamePlayerStats.objects.create(
                game=game,
                player=player,
                team_number=2,
                goals=0,
                assists=0,
                match_rating=5,
                played=True,
            )
