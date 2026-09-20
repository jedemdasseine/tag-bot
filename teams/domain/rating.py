# -*- coding: utf-8 -*-
"""Расчёт рейтингов для разных контекстов (бот/веб)."""


def calculate_player_rating(trophies: int, goals: int) -> int:
    """Legacy-формула для бота: 1 + трофеи*2 + голы, максимум 5."""
    return min(1 + (int(trophies) * 2) + int(goals), 5)


def calculate_skill_based_rating(
    technique: int,
    speed: int,
    shot: int,
    stamina: int,
    passing: int,
    defense: int,
) -> int:
    """
    Рейтинг из навыков (1..5).
    Используется в Django-модели Player.
    """
    avg = (
        int(technique) + int(speed) + int(shot) +
        int(stamina) + int(passing) + int(defense)
    ) / 6
    return max(1, min(5, int(avg / 2 + 0.5)))
