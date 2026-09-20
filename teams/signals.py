# -*- coding: utf-8 -*-
"""Сигналы для автоматического пересчёта счёта игры и голов игрока из матчей."""
import logging

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from teams.domain.scoring import recalculate_game_scores, sync_player_goals_from_matches

from .models import GamePlayerStats, Player

logger = logging.getLogger(__name__)


@receiver([post_save, post_delete], sender=GamePlayerStats)
def on_game_player_stats_changed(sender, instance, **kwargs):
    """При изменении статистики — пересчёт счёта, голов и навыков игрока."""
    recalculate_game_scores(instance.game)
    sync_player_goals_from_matches(instance.player)
    try:
        from teams.services.skill_assessment import SkillAssessmentService
        SkillAssessmentService.update_player_skills(instance.player, blend=True)
    except Exception as e:
        logger.warning('Оценка навыков не выполнена: %s', e)
