# -*- coding: utf-8 -*-
"""Интеллектуальная оценка навыков футболистов по статистике матчей."""
from typing import Dict, Optional

from teams.models import Player, GamePlayerStats


class SkillAssessmentService:
    """Оценка и пересчёт навыков на основе реальной статистики игр."""

    # Коэффициент влияния матчей (0.0–1.0). 0.3 = 30% от матчей, 70% от текущих навыков.
    BLEND_WEIGHT = 0.35

    @staticmethod
    def _clamp(value: float, lo: int = 1, hi: int = 10) -> int:
        return max(lo, min(hi, round(value)))

    @classmethod
    def assess_from_matches(cls, player: Player) -> Optional[Dict[str, int]]:
        """
        Вычисляет предлагаемые навыки по статистике матчей.
        Возвращает dict или None, если матчей недостаточно.
        """
        stats = list(
            GamePlayerStats.objects
            .filter(player=player, played=True)
            .values_list('goals', 'assists', 'match_rating')
        )
        if len(stats) < 2:
            return None

        n = len(stats)
        total_goals = sum(s[0] or 0 for s in stats)
        total_assists = sum(s[1] or 0 for s in stats)
        avg_rating = sum((s[2] if s[2] is not None else 5) for s in stats) / n
        goals_per_game = total_goals / n
        assists_per_game = total_assists / n

        # Голы → удар (shot). 0.5+ голов/игру → 8–9, 0.2 → 7, 0.05 → 6
        if goals_per_game >= 0.5:
            shot = 9
        elif goals_per_game >= 0.3:
            shot = 8
        elif goals_per_game >= 0.15:
            shot = 7
        elif goals_per_game >= 0.05:
            shot = 6
        else:
            shot = 5

        # Ассисты → пас (passing)
        if assists_per_game >= 0.4:
            passing = 9
        elif assists_per_game >= 0.25:
            passing = 8
        elif assists_per_game >= 0.1:
            passing = 7
        elif assists_per_game >= 0.03:
            passing = 6
        else:
            passing = 5

        # Средняя оценка за матч → техника (technique). 8+ → 8, 7 → 7
        technique = cls._clamp(4 + avg_rating * 0.5)
        technique = max(5, min(9, technique))

        # Постоянство (низкая дисперсия оценок) → выносливость (stamina)
        r_list = [(s[2] if s[2] is not None else 5) for s in stats]
        variance = sum((r - avg_rating) ** 2 for r in r_list) / n if n > 1 else 0
        stamina = 7 if variance < 1.5 else (6 if variance < 2.5 else 5)

        # Вовлечённость (голы+ассисты) → скорость (speed) — участие в атаке
        involvement = goals_per_game + assists_per_game
        speed = 7 if involvement >= 0.4 else (6 if involvement >= 0.15 else 5)

        # Для защиты — используем avg_rating как прокси (стабильный игрок)
        defense = technique - 1 if technique > 5 else 5

        return {
            'technique': cls._clamp(technique),
            'speed': cls._clamp(speed),
            'shot': cls._clamp(shot),
            'stamina': cls._clamp(stamina),
            'passing': cls._clamp(passing),
            'defense': cls._clamp(defense),
        }

    @classmethod
    def update_player_skills(cls, player: Player, blend: bool = True) -> bool:
        """
        Обновляет навыки игрока на основе матчей.
        blend=True: смешивает текущие навыки с оценкой из матчей.
        Возвращает True, если обновление выполнено.
        """
        suggested = cls.assess_from_matches(player)
        if not suggested:
            return False

        skills = ['technique', 'speed', 'shot', 'stamina', 'passing', 'defense']
        updated = False
        for sk in skills:
            current = getattr(player, sk, 5)
            sugg = suggested[sk]
            if blend:
                new_val = current * (1 - cls.BLEND_WEIGHT) + sugg * cls.BLEND_WEIGHT
                new_val = cls._clamp(new_val)
            else:
                new_val = sugg
            if new_val != current:
                setattr(player, sk, new_val)
                updated = True
        if updated:
            Player.objects.filter(pk=player.pk).update(**{k: getattr(player, k) for k in skills})
        return updated
