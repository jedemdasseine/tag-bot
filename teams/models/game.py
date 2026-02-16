# -*- coding: utf-8 -*-
"""Модели игры, статистики игрока в игре и записи на игру."""
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

from .player import Player


class Game(models.Model):
    """Игра (дата, команды, счёт). Идентификатор date_id формируется из даты."""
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
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Записался")

    class Meta:
        verbose_name = "Запись на игру"
        verbose_name_plural = "Записи на игры"
        unique_together = ['game', 'player']
        ordering = ['game', 'created_at']

    def __str__(self):
        return f"{self.player.name} → {self.game.date}"
