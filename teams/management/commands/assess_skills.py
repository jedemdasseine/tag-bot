# -*- coding: utf-8 -*-
"""Пересчёт навыков игроков по статистике матчей."""
from django.core.management.base import BaseCommand

from teams.models import Player
from teams.services.skill_assessment import SkillAssessmentService


class Command(BaseCommand):
    help = 'Обновляет навыки игроков на основе статистики матчей (смешивание с текущими значениями)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--force',
            action='store_true',
            help='Полная замена навыков без смешивания',
        )

    def handle(self, *args, **options):
        blend = not options.get('force')
        updated = 0
        for player in Player.objects.all():
            if SkillAssessmentService.update_player_skills(player, blend=blend):
                updated += 1
                self.stdout.write(
                    self.style.WARNING(f'  {player.name}: навыки обновлены')
                )
        self.stdout.write(
            self.style.SUCCESS(f'Готово. Обновлено игроков: {updated}')
        )
