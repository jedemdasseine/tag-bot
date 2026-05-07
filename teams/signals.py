# -*- coding: utf-8 -*-
"""Сигналы для автоматического пересчёта счёта игры и голов игрока из матчей."""
import logging

from django.db.models import Sum
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver

from .models import GamePlayerStats, Player

logger = logging.getLogger(__name__)


def _recalculate_game_scores(game):
    """Пересчитывает team1_score и team2_score из статистики игроков."""
    t1 = game.player_stats.filter(team_number=1).aggregate(s=Sum('goals'))['s'] or 0
    t2 = game.player_stats.filter(team_number=2).aggregate(s=Sum('goals'))['s'] or 0
    game.team1_score = int(t1)
    game.team2_score = int(t2)
    game.save(update_fields=['team1_score', 'team2_score'])


def _sync_player_goals_from_matches(player):
    """Синхронизирует Player.goals с суммой голов из GamePlayerStats (матчи)."""
    total = (
        GamePlayerStats.objects.filter(player=player, played=True)
        .aggregate(s=Sum('goals'))['s'] or 0
    )
    total = int(total)
    if player.goals != total:
        player.goals = total
        player.save()


@receiver([post_save, post_delete], sender=GamePlayerStats)
def on_game_player_stats_changed(sender, instance, **kwargs):
    """При изменении статистики — пересчёт счёта, голов и навыков игрока."""
    _recalculate_game_scores(instance.game)
    _sync_player_goals_from_matches(instance.player)
    try:
        from teams.services.skill_assessment import SkillAssessmentService
        SkillAssessmentService.update_player_skills(instance.player, blend=True)
    except Exception as e:
        logger.warning('Оценка навыков не выполнена: %s', e)
